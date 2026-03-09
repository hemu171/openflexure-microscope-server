"""Functionality to manage file system operations for data_run directories.

A data_run refers to any data collection method more complicated than a capture,
such as a timelapse or scan. It will include metadata to be saved with the data,
as well as frontend info for the gallery tab to display.
"""

import json
import logging
import os
import re
import shutil
import threading
import zipfile
from datetime import datetime, timedelta
from typing import Any, Generic, Optional, Self, Sequence, TypeVar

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

DATA_RUN_METADATA_FILENAME = "data_run_metadata.json"
DATA_RUN_SCHEMA_VERSION = 1


class NotEnoughFreeSpaceError(InvocationError):
    """Raised if there is not enough free disk space to continue."""


class DataRunUIInfo(BaseModel):
    """Summary information for UI display of an data_run."""

    name: str
    created: float
    modified: float
    duration: Optional[float]


class BaseDataRunMetadata(BaseModel):
    """Base model for data_run metadata.

    In future, subclass this for:
    - TimelapseMetadata
    - VideoData
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = DATA_RUN_SCHEMA_VERSION
    name: str
    start_time: datetime
    duration: Optional[timedelta] = None

    @model_validator(mode="after")
    def validate_schema_version(self) -> Self:
        """Validate the schema version matches the current version.

        :return: Self if schema version is valid.
        :raises ValueError: If schema version does not match.
        """
        if self.schema_version != DATA_RUN_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema version {self.schema_version}, "
                f"expected {DATA_RUN_SCHEMA_VERSION}"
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


DataT = TypeVar("DataT", bound=DATA_RUN_METADATA_FILENAME)
InfoT = TypeVar("InfoT", bound=DataRunUIInfo)


class DataRunDirectory(Generic[DataT, InfoT]):
    """Represent a single data_run directory."""

    METADATA_FILENAME = "data_run_data.json"
    METADATA_MODEL: type[DataT]
    INFO_CLASS: type[InfoT]

    def __init__(self, name: str, base_dir: str) -> None:
        """Initialise data_run directory wrapper.

        :param name: data_run directory name.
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
        """Return data_run name."""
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

    def save_metadata(self, data: DataT) -> None:
        """Save metadata JSON file.

        :param data: Metadata model instance.
        """
        if self.metadata_path is None:
            raise FileNotFoundError("No data directory present.")
        with open(self.metadata_path, "w", encoding="utf-8") as f:
            f.write(data.model_dump_json(indent=4))

    def load_metadata(self) -> Optional[DataT]:
        """Load metadata from JSON.

        :return: Parsed Basedata_runData or None if invalid.
        """
        if self.metadata_path is None:
            raise FileNotFoundError("No data directory present.")
        try:
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                data_dict = json.load(f)
            return self.METADATA_MODEL(**data_dict)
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

    def zip_files(self, final_version: bool = False) -> str:  # noqa: ARG002
        """Zip files in data_run directory.

        :param final_version: Whether the zip is the final zip before download.
        :return: Path to the zip file.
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
                scan_zip.write(os.path.join(self.dir_path, file), arcname=file)
        return zip_fname

    def _get_metadata_dict(self) -> Optional[dict[str, Any]]:
        """Return the metadata data from the json file as a dictionary.

        :return: The data as a dictionary or None if it couldn't be loaded.
        """
        if self.metadata_path is None:
            return None
        try:
            with open(self.metadata_path, "r", encoding="utf-8") as data_file:
                return json.load(data_file)
        except (json.decoder.JSONDecodeError, IOError):
            return None

    def get_metadata(self) -> Optional[DataT]:
        """Return the scan metadata from the json file as a BaseDataRunMetadata model.

        :return: The data as a BaseDataRunMetadata model or None if it couldn't be loaded or
            valdiated.
        """
        metadata_dict = self._get_metadata_dict()
        if metadata_dict is None:
            LOGGER.warning(f"Could not load metadata for {self.name}.")
            return None
        try:
            return self.METADATA_MODEL(**metadata_dict)
        except ValidationError:
            LOGGER.warning(f"Could not validate metadata for {self.name}.")
            return None

    def data_run_info(self, skip_json: bool = False) -> Optional[InfoT]:
        """Return information about the data_run if present.

        :param skip_json: whether to skip reading the json file associated with
                the acquistition, and only return known data.
        """
        metadata = None if skip_json else self.get_metadata()
        duration = (
            None
            if metadata is None or metadata.duration is None
            else metadata.duration.total_seconds()
        )
        return self.INFO_CLASS(
            name=self.name,
            created=self.created_time,
            modified=self.modified_time(),
            duration=duration,
        )


DirT = TypeVar("DirT", bound="DataRunDirectory[Any, Any]")


class DataRunDirectoryManager(Generic[DirT, InfoT]):
    """A class for managing interactions with data_run directories."""

    DEFAULT_FOLDER_NAME = "data_run"
    DIRECTORY_CLASS: type[DirT]

    def __init__(self, base_dir: str) -> None:
        """Initialise the directory manager.

        :param base_dir: Path where data_run directories are stored.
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

        :param name: data_run directory name.
        :return: Absolute path, even if it doesn't exist.
        """
        return os.path.join(self._base_dir, name)

    def exists(self, name: str) -> bool:
        """Check if data_run directory exists.

        :param name: data_run directory name.
        :return: True if exists, False otherwise.
        """
        return os.path.isdir(self.path_for(name))

    @property
    @requires_lock
    def all_data_runs(self) -> list[str]:
        """Return list of all data_run directory names.

        :return: List of directory names.
        """
        return [f.name for f in os.scandir(self._base_dir) if f.is_dir()]

    @requires_lock
    def _unique_name(self, base_name: Optional[str]) -> str:
        """Generate a unique data_run directory name.

        :param base_name: Desired base name.
        :return: Unique zero-padded name.
        """
        base_name = make_name_safe(base_name or self.DEFAULT_FOLDER_NAME)
        regex = re.compile("^" + base_name + "_([0-9]{" + str(ZERO_PAD_DIGITS) + "})$")
        matches = [d for d in self.all_data_runs if regex.match(d)]

        if not matches:
            number = 1
        else:
            last = sorted(matches)[-1]
            match = regex.match(last)
            number = int(match[1]) + 1  # type: ignore

        max_no = 10**ZERO_PAD_DIGITS - 1
        if number > max_no:
            raise FileExistsError("All data_run names in use.")

        return f"{base_name}_{number:0{ZERO_PAD_DIGITS}d}"

    @requires_lock
    def new_data_run_dir(self, name: Optional[str]) -> DirT:
        """Create a new data_run directory.

        :param name: Desired base name.
        :return: DIRECTORY_CLASS instance.
        """
        full_name = self._unique_name(name)
        os.makedirs(self.path_for(full_name))
        return self.DIRECTORY_CLASS(full_name, self.base_dir)

    @requires_lock
    def delete(self, name: str) -> None:
        """Delete an data_run directory.

        :param name: data_run directory name.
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

    def get_metadata_from_data_run(self, name: str) -> BaseDataRunMetadata:
        """Return the scan data read from a JSON file as a dict."""
        return self.DIRECTORY_CLASS(name, self.base_dir).get_metadata()

    @requires_lock
    def all_data_runs_metadata(self, ongoing: Optional[str] = None) -> Sequence[InfoT]:
        """Return a list of data_runInfo objects for all of the given data_runs."""
        data_runs: list[InfoT] = []
        for data_run_name in self.all_data_runs:
            # If the data_run is ongoing send flag to skip reading the json data
            skip_json = data_run_name == ongoing
            data_run_dir = self.DIRECTORY_CLASS(data_run_name, self.base_dir)
            info = data_run_dir.data_run_info(skip_json=skip_json)
            if info is not None:
                data_runs.append(info)
        return data_runs

    def zip_files(self, scan_name: str, final_version: bool = False) -> str:
        """Zip files for an data_run.

        :param scan_name: Name of data_run.
        :param final_version: Whether to include all files for final download.
        :return: Path to zip file.
        """
        # Create the directory instance
        data_run_dir = self.DIRECTORY_CLASS(scan_name, self.base_dir)

        # Delegate to the data_run directory, passing final_version
        return data_run_dir.zip_files(final_version=final_version)


def get_files_in_zip(zip_path: str) -> list[str]:
    """Return list of files inside a zip archive.

    :param zip_path: Path to zip file.
    :return: List of file paths inside archive.
    """
    scan_zip = zipfile.ZipFile(zip_path)
    return [os.path.normpath(i) for i in scan_zip.namelist()]
