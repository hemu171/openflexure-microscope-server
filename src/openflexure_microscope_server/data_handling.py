"""Functionality to manage file system operations for acquisition directories."""

import json
import logging
import os
import re
import shutil
import threading
import zipfile
from datetime import datetime, timedelta
from typing import Any, Optional, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    field_serializer,
    field_validator,
    model_validator,
)

import labthings_fastapi as lt
from labthings_fastapi.exceptions import InvocationError

from openflexure_microscope_server.utilities import (
    make_name_safe,
    requires_lock,
    save_invocation_logs,
)

LOGGER = logging.getLogger(__name__)

ZERO_PAD_DIGITS = 4

ACQUISITION_DATA_FILENAME = "acquisition_data.json"
ACQUISITION_SCHEMA_VERSION = 1


class NotEnoughFreeSpaceError(InvocationError):
    """Raised if there is not enough free disk space to continue."""


class AcquisitionInfo(BaseModel):
    """Summary information for UI display of an acquisition."""

    name: str
    created: float
    modified: float
    duration: Optional[float]


class BaseAcquisitionData(BaseModel):
    """Base model for acquisition metadata.

    In future, subclass this for:
    - TimelapseAcquisitionData
    - VideoAcquisitionData
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = ACQUISITION_SCHEMA_VERSION
    name: str
    start_time: datetime
    duration: Optional[timedelta] = None

    @model_validator(mode="after")
    def validate_schema_version(self) -> Self:
        """Validate the schema version matches the current version.

        :return: Self if schema version is valid.
        :raises ValueError: If schema version does not match.
        """
        if self.schema_version != ACQUISITION_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema version {self.schema_version}, "
                f"expected {ACQUISITION_SCHEMA_VERSION}"
            )
        return self

    @field_validator("start_time", mode="before")
    @classmethod
    def parse_timestamp(cls, value: str | datetime) -> datetime:
        """Validate a timestamp that may be a string in Year-Month-Day_Hrs:Min:Sec format.

        :param value: Timestamp as datetime or formatted string.
        :return: Parsed datetime object.
        """
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d_%H:%M:%S")
        return value

    @field_serializer("start_time")
    def serialize_timestamp(self, value: datetime) -> str:
        """Serialise timestamp to Year-Month-Day_Hrs:Min:Sec format.

        :param value: Datetime to serialise.
        :return: Formatted timestamp string.
        """
        return value.strftime("%Y-%m-%d_%H:%M:%S")

    @field_validator("duration", mode="before")
    @classmethod
    def parse_timedelta(cls, value: Optional[str | timedelta]) -> Optional[timedelta]:
        """Validate a timedelta that may be a string in Hrs:Min:Sec format or "Unknown".

        :param value: Duration as timedelta or formatted string.
        :return: Parsed timedelta or None.
        """
        if isinstance(value, str):
            if value == "Unknown":
                return None
            hrs, mins, secs = map(int, value.split(":"))
            return timedelta(hours=hrs, minutes=mins, seconds=secs)
        return value

    @field_serializer("duration")
    def serialize_timedelta(self, value: Optional[timedelta]) -> str:
        """Serialise timedelta to Hrs:Min:Sec format.

        :param value: Timedelta to serialise.
        :return: Formatted string or "Unknown" if None.
        """
        if value is None:
            return "Unknown"
        total_secs = int(value.total_seconds())
        hrs = total_secs // 3600
        mins = (total_secs % 3600) // 60
        secs = total_secs % 60
        return f"{hrs}:{mins:02}:{secs:02}"


class AcquisitionDirectoryManager:
    """A class for managing interactions with data acquisition directories."""

    DEFAULT_FOLDER_NAME = "acquisition"

    def __init__(self, base_dir: str) -> None:
        """Initialise the directory manager.

        :param base_dir: Path where acquisition directories are stored.
        """
        self._base_dir = base_dir
        os.makedirs(self._base_dir, exist_ok=True)
        self._lock = threading.RLock()

    @property
    def base_dir(self) -> str:
        """The base directory that the data is saved to."""
        return self._base_dir

    def path_for(self, name: str) -> str:
        """Return the path for a given piece of data.

        :param name: Acquisition directory name.
        :return: Absolute path, even if it doesn't exist.
        """
        return os.path.join(self._base_dir, name)

    def exists(self, name: str) -> bool:
        """Check if acquisition directory exists.

        :param name: Acquisition directory name.
        :return: True if exists, False otherwise.
        """
        return os.path.isdir(self.path_for(name))

    @property
    @requires_lock
    def all_acquisitions(self) -> list[str]:
        """Return list of all acquisition directory names.

        :return: List of directory names.
        """
        return [f.name for f in os.scandir(self._base_dir) if f.is_dir()]

    @requires_lock
    def _unique_name(self, base_name: Optional[str]) -> str:
        """Generate a unique acquisition directory name.

        :param base_name: Desired base name.
        :return: Unique zero-padded name.
        """
        base_name = make_name_safe(base_name or self.DEFAULT_FOLDER_NAME)
        regex = re.compile("^" + base_name + "_([0-9]{" + str(ZERO_PAD_DIGITS) + "})$")
        matches = [d for d in self.all_acquisitions if regex.match(d)]

        if not matches:
            number = 1
        else:
            last = sorted(matches)[-1]
            match = regex.match(last)
            number = int(match[1]) + 1  # type: ignore

        max_no = 10**ZERO_PAD_DIGITS - 1
        if number > max_no:
            raise FileExistsError("All acquisition names in use.")

        return f"{base_name}_{number:0{ZERO_PAD_DIGITS}d}"

    @requires_lock
    def new_acquisition_dir(self, name: Optional[str]) -> "AcquisitionDirectory":
        """Create a new acquisition directory.

        :param name: Desired base name.
        :return: AcquisitionDirectory instance.
        """
        full_name = self._unique_name(name)
        os.makedirs(self.path_for(full_name))
        return AcquisitionDirectory(full_name, self.base_dir)

    @requires_lock
    def delete(self, name: str) -> None:
        """Delete an acquisition directory.

        :param name: Acquisition directory name.
        """
        shutil.rmtree(self.path_for(name))

    @requires_lock
    def check_free_disk_space(self, min_space: int = 500_000_000) -> None:
        """Ensure sufficient free disk space.

        :param min_space: Minimum free space in bytes.
        :raises NotEnoughFreeSpaceError: If insufficient space.
        """
        usage = shutil.disk_usage(self._base_dir)
        if usage.free < min_space:
            raise NotEnoughFreeSpaceError(
                f"Not enough disk space. Required: {min_space >> 20}MB. "
                f"Free: {usage.free >> 20}MB."
            )

    @requires_lock
    def all_acquisitions_info(self, ongoing: Optional[str] = None) -> list[AcquisitionInfo]:
        """Return a list of AcquisitionInfo objects for all of the given acquisitions."""
        acquisitions: list[AcquisitionInfo] = []
        for acqusition_name in self.all_acquisitions:
            # If the acqusition is ongoing send flag to skip reading the json data
            skip_json = acqusition_name == ongoing
            acquisition_dir = AcquisitionDirectory(acqusition_name, self.base_dir)
            info = acquisition_dir.acquisition_info(skip_json=skip_json)
            if info is not None:
                acquisitions.append(info)
        return acquisitions

    @requires_lock
    def zip_files(self, scan_name: str, final_version: bool = False) -> str:
        """Zip files for an acquisition.

        :param scan_name: Name of acquisition.
        :param final_version: Whether to include all files.
        :return: Path to zip file.
        """
        return AcquisitionDirectory(scan_name, self.base_dir).zip_files(final_version)


class AcquisitionDirectory:
    """Represent a single acquisition directory."""

    METADATA_FILENAME = "acquisition_data.json"
    METADATA_MODEL = BaseAcquisitionData

    def __init__(self, name: str, base_dir: str) -> None:
        """Initialise acquisition directory wrapper.

        :param name: Acquisition directory name.
        :param base_dir: Base directory path.
        :raises FileNotFoundError: If directory does not exist.
        """
        self._name = name
        self._base_dir = base_dir
        self._log_saved_at = 0.0

        if not os.path.isdir(self.dir_path):
            raise FileNotFoundError(self.dir_path)

    @property
    def metadata_path(self) -> Optional[str]:
        """Return path to metadata JSON file.

        :return: Full path to metadata file or None.
        """
        return os.path.join(self.dir_path, self.METADATA_FILENAME)

    def list_dir_path_files(self) -> list[str]:
        """List files directly inside directory."""
        return os.listdir(self.dir_path)

    @property
    def name(self) -> str:
        """Return acquisition name."""
        return self._name

    @property
    def dir_path(self) -> str:
        """Return full directory path."""
        return os.path.join(self._base_dir, self._name)

    @property
    def created_time(self) -> float:
        """Return creation time."""
        return os.path.getctime(self.dir_path)

    def modified_time(self) -> float:
        """Return most recent modification time."""
        return max(os.stat(root).st_mtime for root, _, _ in os.walk(self.dir_path))

    def all_files(self, skip_dirs: Optional[list[str]] = None) -> list[str]:
        """Return list of all files relative to directory.

        :param skip_dirs: Directory names to skip.
        :return: List of relative file paths.
        """
        if skip_dirs is None:
            skip_dirs = []
        files = []
        for file_root, dirs, filenames in os.walk(self.dir_path, topdown=True):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for filename in filenames:
                full_path = os.path.join(file_root, filename)
                files.append(os.path.relpath(full_path, self.dir_path))
        return files

    def save_metadata(self, data: BaseAcquisitionData) -> None:
        """Save metadata JSON file.

        :param data: Metadata model instance.
        """
        if self.metadata_path is None:
            raise FileNotFoundError("No data directory present.")
        with open(self.metadata_path, "w", encoding="utf-8") as f:
            f.write(data.model_dump_json(indent=4))

    def load_metadata(self) -> Optional[BaseAcquisitionData]:
        """Load metadata from JSON.

        :return: Parsed BaseAcquisitionData or None if invalid.
        """
        if self.metadata_path is None:
            raise FileNotFoundError("No data directory present.")
        try:
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                data_dict = json.load(f)
            return BaseAcquisitionData(**data_dict)
        except (ValidationError, json.JSONDecodeError, IOError):
            LOGGER.warning(f"Could not load metadata for {self.name}")
            return None

    def save_log(self, thing: lt.Thing) -> None:
        """Save invocation logs to file.

        :param thing: Thing whose logs should be saved.
        """
        self._log_saved_at = save_invocation_logs(
            filename=os.path.join(self.dir_path, "log.txt"),
            thing=thing,
            last_saved=self._log_saved_at,
            append=True,
        )

    def zip_files(self, final_version: bool = False, skip_ext: Optional[tuple[str, ...]] = None,) -> str:
        """Zip files in acquisition directory.

        :param final_version: If True include all files.
        :return: Path to zip file.
        """
        zip_fname = os.path.join(self.dir_path, "images.zip")

        # Use noqa as converting this into a 1 liner is not more readable.
        if os.path.isfile(zip_fname):  # noqa: SIM108
            # get a list of files in the existing zip
            zip_files = get_files_in_zip(zip_fname)
        else:
            zip_files = []

        with zipfile.ZipFile(zip_fname, mode="a") as scan_zip:
            for file in self.all_files():
                # Don't zip zipfiles or files already in the zip
                if file.endswith(".zip") or file in zip_files:
                    continue
                if file.endswith(skip_ext):
                    continue
                if not final_version:
                    continue
                scan_zip.write(os.path.join(self.dir_path, file), arcname=file)
        return zip_fname

    def _get_scan_data_dict(self) -> Optional[dict[str, Any]]:
        """Return the scan data from the json file as a dictionary.

        This is safer than get_scan_data for older scans before a defined model was
        used.

        :return: The data as a dictionary or None if it couldn't be loaded.
        """
        if self.metadata_path is None:
            return None
        try:
            with open(self.metadata_path, "r", encoding="utf-8") as data_file:
                return json.load(data_file)
        except (json.decoder.JSONDecodeError, IOError):
            return None

    def get_data(self) -> Optional[BaseAcquisitionData]:
        """Return the scan data from the json file as a BaseAcquisitionData model.

        :return: The data as a BaseAcquisitionData model or None if it couldn't be loaded or
            valdiated.
        """
        data_dict = self._get_scan_data_dict()
        if data_dict is None:
            LOGGER.warning(f"Could not load scan data for {self.name}.")
            return None
        try:
            return BaseAcquisitionData(**data_dict)
        except ValidationError:
            LOGGER.warning(f"Could not validate scan data for {self.name}.")
            return None

    def acquisition_info(self, skip_json: bool = False) -> Optional[AcquisitionInfo]:
        """Return information about the acquisition if present."""
        acquisition_data = None if skip_json else self.get_data()
        duration = (
            None
            if acquisition_data is None or acquisition_data.duration is None
            else acquisition_data.duration.total_seconds()
        )
        return AcquisitionInfo(
            name=self.name,
            created=self.created_time,
            modified=self.modified_time(),
            duration=duration,
        )


def get_files_in_zip(zip_path: str) -> list[str]:
    """Return list of files inside a zip archive.

    :param zip_path: Path to zip file.
    :return: List of file paths inside archive.
    """
    scan_zip = zipfile.ZipFile(zip_path)
    return [os.path.normpath(i) for i in scan_zip.namelist()]


class TimelapseInfo(AcquisitionInfo):
    pass


class TimelapseDirectoryManager(AcquisitionDirectoryManager):
    DEFAULT_FOLDER_NAME = "timelapse"


class TimelapseDirectory(AcquisitionDirectory):
    def acquisition_info(self) -> Optional[TimelapseInfo]:
        metadata = self.load_metadata()

        return TimelapseInfo(
            name=self.name,
            created=self.created_time,
            modified=self.modified_time(),
            duration=(
                metadata.duration.total_seconds()
                if metadata and metadata.duration
                else None
            ),
        )
