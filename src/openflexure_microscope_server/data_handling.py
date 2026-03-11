"""Functionality to manage file system operations for data_run directories.

A data_run refers to any data collection method more complicated than a capture,
such as a timelapse or scan. It will include metadata to be saved with the data,
as well as frontend info for the gallery tab to display.
"""

import logging
import os
import re
import shutil
import threading
import zipfile
from datetime import datetime, timedelta
from typing import Generic, Literal, Optional, Self, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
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

DATA_RUN_SCHEMA_VERSION: Literal[1] = 1


class NotEnoughFreeSpaceError(InvocationError):
    """Raised if there is not enough free disk space to continue."""


class DataRunZipper:
    """A class for zipping data during a data run."""

    def __init__(self, dir_path: str, zip_name: str) -> None:
        """Initialise the class with the directory to zip and the name of the zip."""
        self.dir_path = dir_path
        self.zip_fname = os.path.join(self.dir_path, zip_name)
        # These are a fixed list of directories to skip.
        self.skip_dirs: list[str] = []
        self.skip_extensions = [".zip", ".dzi"]
        self.skip_dzi_dirs = True
        self.during_run_regex: Optional[re.Pattern] = None

    def zippable_files(self) -> list[str]:
        """Return list of all zippable files relative to directory.

        Any skipped directories or extensions are not included. If skip_dzi_dirs
        is True, any directories containing files for dzis are not included.

        :return: List of relative file paths.
        """
        files = []
        dzi_dirs = []
        for file_root, dirs, filenames in os.walk(self.dir_path, topdown=True):
            for filename in filenames:
                basename, ext = os.path.splitext(filename)

                if ext == ".dzi" and self.skip_dzi_dirs:
                    dzi_dirs.append(basename + "_files")

                if ext in self.skip_extensions:
                    continue

                full_path = os.path.join(file_root, filename)
                files.append(os.path.relpath(full_path, self.dir_path))
            dirs[:] = [d for d in dirs if d not in self.skip_dirs + dzi_dirs]
        return files

    def already_zipped_files(self) -> list[str]:
        """Return a list of files already zipped."""
        if not os.path.isfile(self.zip_fname):
            return []
        return get_files_in_zip(self.zip_fname)

    def included_in_ongoing(self, filename: str) -> bool:
        """Report if the file should be included in a zip during the data run."""
        if self.during_run_regex is None:
            return True
        return self.during_run_regex.search(filename) is not None

    def zip_files(self, final_version: bool) -> None:
        """Zip any files in the directory not already zipped."""
        already_zipped_files = self.already_zipped_files()
        with zipfile.ZipFile(self.zip_fname, mode="a") as scan_zip:
            for file in self.zippable_files():
                if file in already_zipped_files:
                    continue
                if not self.included_in_ongoing(file) and not final_version:
                    continue
                scan_zip.write(os.path.join(self.dir_path, file), arcname=file)


class DataRunUIInfo(BaseModel):
    """Summary information for UI display of a data_run.

    This is the information needed by the front end to display
    captured data.
    """

    name: str
    created: float
    modified: float
    duration: Optional[float]


class BaseDataRunMetadata(BaseModel):
    """Base model for data_run metadata.

    The metadata is anything describing the data_run,
    such as the name, duration, start time, and when subclassing
    any settings specific to the data run.

    In future, subclass this for:
    - TimelapseMetadata
    - VideoMetadata
    """

    model_config = ConfigDict(extra="forbid")

    base_schema_version: Literal[1] = DATA_RUN_SCHEMA_VERSION
    """The schema of the base metadata, ensuring backwards compatibility when this updates."""

    name: str
    """The name of the data run.

    This will either be set by the user, or automatically set based on the type of data run.
    """

    start_time: datetime
    """The start of the data run, as a datetime."""

    duration: Optional[timedelta] = None
    """The duration of the data run, as a time delta."""

    @model_validator(mode="after")
    def validate_schema_version(self) -> Self:
        """Validate the schema version matches the current version.

        :return: Self if schema version is valid.
        :raises ValueError: If schema version does not match.
        """
        if self.base_schema_version != DATA_RUN_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema version {self.base_schema_version}, "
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


DataT = TypeVar("DataT", bound=BaseDataRunMetadata)
InfoT = TypeVar("InfoT", bound=DataRunUIInfo)


class DataRunDirectory(Generic[InfoT]):
    """Represent a single data_run directory."""

    _metadata_filename = "data_run_data.json"
    _ui_info_class: type[InfoT]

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
    def metadata_path(self) -> str:
        """Return path to metadata JSON file.

        :return: Full path to metadata file or None.
        """
        return os.path.join(self.dir_path, self._metadata_filename)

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

    def save_metadata(self, data: BaseDataRunMetadata) -> None:
        """Save metadata JSON file.

        :param data: Metadata model instance.
        """
        with open(self.metadata_path, "w", encoding="utf-8") as f:
            f.write(data.model_dump_json(indent=4))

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

    _data_zipper: Optional[DataRunZipper] = None

    @property
    def data_zipper(self) -> DataRunZipper:
        """A DataRunZipper object for zipping data."""
        if self._data_zipper is None:
            self._data_zipper = DataRunZipper(self.dir_path, "images.zip")
        return self._data_zipper

    def zip_files(self, final_version: bool = False) -> str:
        """Zip files in data_run directory.

        :param final_version: Whether the zip is the final zip before download.
        :return: Path to the zip file.
        """
        self.data_zipper.zip_files(final_version=final_version)
        return self.data_zipper.zip_fname

    def get_metadata(self) -> Optional[BaseDataRunMetadata]:
        """Return the scan metadata from the json file as a BaseDataRunMetadata model.

        :return: The data as a BaseDataRunMetadata model or None if it couldn't be loaded or
            valdiated.
        """
        # Each class should define this class to handle loading metadata from file.
        raise NotImplementedError(
            "Each DataRunDirectory subclass should define get_metadata."
        )

    def data_run_info(self, skip_json: bool = False) -> Optional[InfoT]:
        """Return information about the data_run if present.

        :param skip_json: whether to skip reading the json file associated with
                the acquistition, and only return known data.
        """
        raise NotImplementedError(
            "Each DataRunDirectory subclass should define data_run_info."
        )

    def all_files(self, skip_dirs: Optional[list[str]] = None) -> list[str]:
        """Return a list of all files in the data dir relative to the dir.

        :param skip_dirs: Skip any file in a directory that is on this list. The list
            should be the basename of the directory. e.g. "scan_0001_files" not
            "images/scan_0001_files"
        """
        if skip_dirs is None:
            skip_dirs = []
        files = []
        for file_root, dirs, filenames in os.walk(self.dir_path, topdown=True):
            # Skip any skipped directories.
            # Note: we must use slice assignment to edit in place.
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for filename in filenames:
                full_path = os.path.join(file_root, filename)
                files.append(os.path.relpath(full_path, self.dir_path))
        return files


class DataRunDirectoryManager(Generic[InfoT]):
    """A class for managing interactions with data_run directories."""

    _default_dir_name = "data_run"
    _data_dir_class: type[DataRunDirectory[InfoT]]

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
        base_name = make_name_safe(base_name or self._default_dir_name)
        # Strip all trailing underscores from the base name
        base_name = base_name.strip("_")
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
    def new_data_run_dir(self, name: Optional[str]) -> DataRunDirectory:
        """Create a new data_run directory.

        :param name: Desired base name.
        :return: _data_dir_class instance.
        """
        full_name = self._unique_name(name)
        os.makedirs(self.path_for(full_name), exist_ok=False)
        return self._data_dir_class(full_name, self.base_dir)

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

    def get_metadata_from_data_run(self, name: str) -> Optional["BaseDataRunMetadata"]:
        """Return the scan data read from a JSON file as a dict."""
        return self._data_dir_class(name, self.base_dir).get_metadata()

    @requires_lock
    def all_data_runs_ui_info(self, ongoing: Optional[str] = None) -> list[InfoT]:
        """Return a list of DataRunUIInfo objects for all of the given data_runs."""
        data_runs: list[InfoT] = []
        for data_run_name in self.all_data_runs:
            # If the data_run is ongoing send flag to skip reading the json data
            skip_json = data_run_name == ongoing
            data_run_dir = self._data_dir_class(data_run_name, self.base_dir)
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
        data_run_dir = self._data_dir_class(scan_name, self.base_dir)

        # Delegate to the data_run directory, passing final_version
        return data_run_dir.zip_files(final_version=final_version)


def get_files_in_zip(zip_path: str) -> list[str]:
    """Return list of files inside a zip archive.

    :param zip_path: Path to zip file.
    :return: List of file paths inside archive.
    """
    with zipfile.ZipFile(zip_path) as z:
        return [os.path.normpath(i) for i in z.namelist()]
