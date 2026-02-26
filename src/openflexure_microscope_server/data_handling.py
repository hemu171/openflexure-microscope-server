"""Functionality to manage file system operations for acquisition directories."""

import json
import logging
import os
import re
import shutil
import threading
import zipfile
from datetime import datetime, timedelta
from typing import Optional, Self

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

    Subclass this for:
    - ScanAcquisitionData
    In future,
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
        """Validate the schema version is as the current one."""
        if self.schema_version != ACQUISITION_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema version {self.schema_version}, "
                f"expected {ACQUISITION_SCHEMA_VERSION}"
            )
        return self

    @field_validator("start_time", mode="before")
    @classmethod
    def parse_timestamp(cls, value: str | datetime) -> datetime:
        """Validate a timestamp that may be a string in Year-Month-Day_Hrs:Min:Sec format."""
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d_%H:%M:%S")
        return value

    @field_serializer("start_time")
    def serialize_timestamp(self, value: datetime) -> str:
        """Serialise timestamp to Year-Month-Day_Hrs:Min:Sec format."""
        return value.strftime("%Y-%m-%d_%H:%M:%S")

    @field_validator("duration", mode="before")
    @classmethod
    def parse_timedelta(cls, value: Optional[str | timedelta]) -> Optional[timedelta]:
        """Validate a timedelta that may be a string in Hrs:Min:Sec format or "Unknown"."""
        if isinstance(value, str):
            if value == "Unknown":
                return None
            hrs, mins, secs = map(int, value.split(":"))
            return timedelta(hours=hrs, minutes=mins, seconds=secs)
        return value

    @field_serializer("duration")
    def serialize_timedelta(self, value: Optional[timedelta]) -> str:
        """Serialise timedelta to Hrs:Min:Sec (or "Unknown" if None)."""
        if value is None:
            return "Unknown"
        # Calculate the string manually rather than use str(), as this may convert to
        # days for a very very long scan, and then it is much harder to parse.
        total_secs = value.total_seconds()
        hrs = int(total_secs // 3600)
        mins = int((total_secs % 3600) // 60)
        secs = int((total_secs % 60))
        return f"{hrs}:{mins:02}:{secs:02}"

        total_secs = int(value.total_seconds())
        hrs = total_secs // 3600
        mins = (total_secs % 3600) // 60
        secs = total_secs % 60
        return f"{hrs}:{mins:02}:{secs:02}"


class AcquisitionDirectoryManager:
    """A class for managing interactions with data acquisition directories."""

    DEFAULT_FOLDER_NAME = "acquisition"

    def __init__(self, base_dir: str) -> None:
        """Initialise the scan directory manager.

        :param base_dir: Path of the directory that holds the data.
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

        Returns the path even if it doesn't exist
        """
        return os.path.join(self._base_dir, name)

    def exists(self, name: str) -> bool:
        """Return True if data run of this name exists on disk."""
        return os.path.isdir(self.path_for(name))

    @property
    @requires_lock
    def all_acquisitions(self) -> list[str]:
        """Return a list of the names of data runs in the base directory."""
        return [f.name for f in os.scandir(self._base_dir) if f.is_dir()]

    @requires_lock
    def _unique_name(self, base_name: str) -> str:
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
    def new_acquisition_dir(self, name: str) -> "AcquisitionDirectory":
        full_name = self._unique_name(name)

        os.makedirs(self.path_for(full_name))

        return AcquisitionDirectory(full_name, self.base_dir)

    @requires_lock
    def delete(self, name: str) -> None:
        shutil.rmtree(self.path_for(name))

    @requires_lock
    def check_free_disk_space(self, min_space: int = 500_000_000) -> None:
        usage = shutil.disk_usage(self._base_dir)
        if usage.free < min_space:
            raise NotEnoughFreeSpaceError(
                f"Not enough disk space. Required: {min_space >> 20}MB. "
                f"Free: {usage.free >> 20}MB."
            )


class AcquisitionDirectory:
    """Represents a single acquisition directory."""

    SUBDIR_NAME: str = "data"
    METADATA_FILENAME: str = "acquisition_data.json"

    @property
    def subdir(self) -> Optional[str]:
        """Return path to the subdirectory (images, data, etc.) if it exists."""
        path = os.path.join(self.dir_path, self.SUBDIR_NAME)
        return path if os.path.isdir(path) else None

    @property
    def metadata_path(self) -> Optional[str]:
        """Return path to metadata JSON inside subdir."""
        if self.subdir is None:
            return None
        return os.path.join(self.subdir, self.METADATA_FILENAME)

    def list_subdir_files(self) -> list[str]:
        """Return all files inside subdir."""
        if self.subdir is None:
            return []
        return os.listdir(self.subdir)

    def __init__(self, name: str, base_dir: str) -> None:
        self._name = name
        self._base_dir = base_dir
        self._log_saved_at = 0.0

        if not os.path.isdir(self.dir_path):
            raise FileNotFoundError(self.dir_path)

    @property
    def name(self) -> str:
        return self._name

    @property
    def dir_path(self) -> str:
        return os.path.join(self._base_dir, self._name)

    @property
    def data_dir(self) -> Optional[str]:
        path = os.path.join(self.dir_path, "images")
        return path if os.path.isdir(path) else None

    @property
    def created_time(self) -> float:
        return os.path.getctime(self.dir_path)

    def modified_time(self) -> float:
        return max(os.stat(root).st_mtime for root, _, _ in os.walk(self.dir_path))

    def list_files(self) -> list[str]:
        if self.data_dir is None:
            return []
        return os.listdir(self.data_dir)

    def all_files(self, skip_dirs: Optional[list[str]] = None) -> list[str]:
        """Return a list of all files in the scan dir relative to the dir.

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

    def save_metadata(self, data: BaseAcquisitionData) -> None:
        if self.metadata_path is None:
            raise FileNotFoundError("No data directory present.")

        with open(self.metadata_path, "w", encoding="utf-8") as f:
            f.write(data.model_dump_json(indent=4))

    def load_metadata(self) -> Optional[BaseAcquisitionData]:
        if self.metadata_path is None:
            return None

        try:
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                data_dict = json.load(f)
            return BaseAcquisitionData(**data_dict)
        except (ValidationError, json.JSONDecodeError, IOError):
            LOGGER.warning(f"Could not load metadata for {self.name}")
            return None

    def save_log(self, thing: lt.Thing) -> None:
        self._log_saved_at = save_invocation_logs(
            filename=os.path.join(self.dir_path, "log.txt"),
            thing=thing,
            last_saved=self._log_saved_at,
            append=True,
        )

    def zip_all(self) -> str:
        zip_fname = os.path.join(self.dir_path, "acquisition.zip")

        with zipfile.ZipFile(zip_fname, mode="w") as archive:
            for root, _, files in os.walk(self.dir_path):
                for file in files:
                    if file.endswith(".zip"):
                        continue
                    full_path = os.path.join(root, file)
                    archive.write(
                        full_path,
                        arcname=os.path.relpath(full_path, self.dir_path),
                    )

        return zip_fname
