"""Functionality to manage file system operations for scan directories."""

import json
import logging
import os
import re
import threading
import zipfile
from typing import Any, Mapping, Optional, Self

from pydantic import (
    ConfigDict,
    ValidationError,
    field_serializer,
    field_validator,
    model_validator,
)

import labthings_fastapi as lt

from openflexure_microscope_server.data_handling import (
    AcquisitionDirectory,
    AcquisitionDirectoryManager,
    AcquisitionInfo,
    BaseAcquisitionData,
    get_files_in_zip,
)
from openflexure_microscope_server.stitching import StitchingSettings
from openflexure_microscope_server.utilities import (
    requires_lock,
    save_invocation_logs,
)

LOGGER = logging.getLogger(__name__)

IMG_DIR_NAME = "images"
SCAN_ZERO_PAD_DIGITS = 4

STITCH_REGEX = re.compile(r"stitched\.jpe?g$")
IMAGE_REGEX = re.compile(r"-?[0-9]+_-?[0-9]+\.jpe?g$")

SCAN_DATA_FILENAME = "scan_data.json"
SCAN_DATA_SCHEMA_VERSION = 2


class ScanInfo(AcquisitionInfo):
    """Summary information for the UI about a scan folder."""

    number_of_images: int
    stitch_available: bool
    dzi: Optional[str]


class BaseScanData(BaseAcquisitionData):
    """Data about a scan not including workflow specific data.

    For including workflow specific data see also:

    * ActiveScanData which subclasses this including the BaseModel used by the
        ScanWorkflow
    * HistoricScanData which has the workflow specific data loaded as a dictionary.

    Separating historic and active data allows workflows to use any BaseModel for its
    settings, but for the data to be reloaded even if that model has updated or is not
    available. Historic scan data loaded from disk is used for stitching and for
    creating a ScanInfo object for  communicating with the UI. These uses are clearly
    typed by this model.

    This serialises into a human readable format where possible with

    timestamps in %Y-%m-%d_%H:%M:%S format
    timedeltas in %H:%M:%S format

    Properties that are not known until the end have ``None`` serialised as "Unknown"
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: int = SCAN_DATA_SCHEMA_VERSION

    starting_position: Mapping[str, int]
    """The starting position in dictionary format."""

    stitch_automatically: bool
    """Whether the scan is set to automatically stitch when complete."""

    save_resolution: tuple[int, int]
    """The resolution that scan images are saved at."""

    image_count: int = 0
    """The number of images taken."""

    scan_result: Optional[str] = None
    """The result of the scan.

    This should be set with ``set_final_data()`` to ensure duration is set.
    """

    stitching_settings: Optional[StitchingSettings]
    """The data needed to stitch a scan.

    Set to None for types of scan that cannot be stitched.
    """

    workflow: str
    """The class name of the workflow Thing."""

    @model_validator(mode="after")
    def validate_schema_version(self) -> Self:
        """Validate the schema version is as the current one."""
        if self.schema_version != SCAN_DATA_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported schema version {self.schema_version}, "
                f"expected {SCAN_DATA_SCHEMA_VERSION}"
            )
        return self

    @field_validator("scan_result", mode="before")
    @classmethod
    def parse_unknown_as_none(cls, value: Optional[str | int]) -> Optional[str | int]:
        """Validate the string "Unknown" as None."""
        return None if value == "Unknown" else value

    @field_serializer("scan_result")
    def serialize_none_as_unknown(self, value: Optional[str | int]) -> str | int:
        """Serialise None as "Unknown" for a more human readable result."""
        return "Unknown" if value is None else value


class HistoricScanData(BaseScanData):
    """A Model for the scan data that has been loaded from disk.

    Any workflow specific settings are loaded as an arbitrary dictionary. Other
    settings such as those which are needed for the UI or stitching are loaded and
    validated by the parent class ``BaseScanData``.
    """

    workflow_settings: dict
    """A dictionary of the settings for the workflow that was used workflow."""

    @model_validator(mode="before")
    @classmethod
    def coerce_legacy(cls, data: dict) -> dict:
        """Coerce any scan data from before version 2 into the version 2 format."""
        # For backwards compatibility: use "name" if only "scan_name" exists
        if "name" not in data and "scan_name" in data:
            data["name"] = data.pop("scan_name")

        # Before the current version no schema_version was set
        if "schema_version" in data:
            return data

        if "correlation_resize" in data and "overlap" in data:
            correlation_resize = data.pop("correlation_resize")
            # Note we don't pop overlap, as it is a setting for the legacy workflow as well
            # as a stitching setting.
            # This is done because in future workflows the stitching overlap may be a
            # directly set setting or something that is calculated from other settings.
            overlap = data["overlap"]
            data["stitching_settings"] = StitchingSettings(
                correlation_resize=correlation_resize,
                overlap=overlap,
            )
        else:
            data["stitching_settings"] = None

        # Add any legacy workflow settings that are found
        legacy_keys = [
            "overlap",
            "max_dist",
            "dx",
            "dy",
            "autofocus_dz",
            "autofocus_on",
            "skip_background",
        ]
        workflow_settings = {}
        for key in legacy_keys:
            if key in data:
                workflow_settings[key] = data.pop(key)

        data["workflow"] = "Legacy"
        data["workflow_settings"] = workflow_settings
        return data


class ScanDirectory(AcquisitionDirectory[BaseScanData, ScanInfo]):
    """A class for handling interactions with scan directories."""

    METADATA_FILENAME = "scan_data.json"
    METADATA_MODEL = BaseScanData
    INFO_CLASS = ScanInfo

    def __init__(self, name: str, base_dir: str) -> None:
        """Initialise the scan directory.

        :param name: the name of the scan (the scan directory basename).
        :param base_dir: Path of the directory that holds all scans.
        """
        self._log_saved_at = 0.0
        self._name = name
        self._base_dir = base_dir
        if not os.path.isdir(self.dir_path):
            raise FileNotFoundError(
                f"The scan directory {self.dir_path} cannot be found"
            )

    @property
    def name(self) -> str:
        """The name of the scan."""
        return self._name

    @property
    def dir_path(self) -> str:
        """The full path to the scan directory."""
        return os.path.join(self._base_dir, self._name)

    @property
    def images_dir(self) -> Optional[str]:
        """The path to the images directory.

        None is returned if no images directory was created.
        """
        im_path = os.path.join(self.dir_path, IMG_DIR_NAME)
        if os.path.isdir(im_path):
            return im_path
        return None

    @property
    def scan_data_path(self) -> Optional[str]:
        """The path to the scan data json file for this directory.

        Returns None if there is no images dir to write to.
        """
        if self.images_dir is not None:
            return os.path.join(self.images_dir, SCAN_DATA_FILENAME)
        return None

    @property
    def created_time(self) -> float:
        """The time the directory was created on disk."""
        return os.path.getctime(self.dir_path)

    def get_scan_files(self) -> list[str]:
        """Return a list of the files in the images dir."""
        if self.images_dir is None:
            return []
        return os.listdir(self.images_dir)

    def _extract_scan_images(self, file_list: list[str]) -> list[str]:
        """Extract files which match the naming convention for scan images.

        :param file_list: The list of files to search. Normally this would be
            ``self.get_scan_files()``

        :returns: The list of files that match the naming convention for scan images
        """
        return [i for i in file_list if IMAGE_REGEX.search(i)]

    def _extract_final_stitches(self, file_list: list[str]) -> list[str]:
        """Extract files which match the naming convention for final stitches.

        :param file_list: The list of files to search.

        :returns: The list of files that match the naming convention for final stitches
        """
        return [i for i in file_list if STITCH_REGEX.search(i)]

    def _extract_dzi_files(self, file_list: list[str]) -> list[str]:
        """Extract files which match the naming convention for dzi_files.

        :param file_list: The list of files to search.

        :returns: The list of files that match the naming convention for dzi_files
        """
        return [i for i in file_list if i.endswith("dzi")]

    def get_final_stitch_name(self) -> Optional[str]:
        """Return the filename for the final stitch (in the images dir).

        If no final stitch is found, return None
        """
        stitches = self._extract_final_stitches(self.get_scan_files())
        if not stitches:
            return None
        return stitches[0]

    def get_modified_time(self) -> float:
        """Return the modified time of the directory."""
        return max(os.stat(root).st_mtime for root, _, _ in os.walk(self.dir_path))

    def _get_scan_data_dict(self) -> Optional[dict[str, Any]]:
        """Return the scan data from the json file as a dictionary.

        This is safer than get_scan_data for older scans before a defined model was
        used.

        :return: The data as a dictionary or None if it couldn't be loaded.
        """
        if self.scan_data_path is None:
            return None
        try:
            with open(self.scan_data_path, "r", encoding="utf-8") as data_file:
                return json.load(data_file)
        except (json.decoder.JSONDecodeError, IOError):
            return None

    def get_scan_data(self) -> Optional[HistoricScanData]:
        """Return the scan data from the json file as a HistoricScanData model.

        :return: The data as a HistoricScanData model or None if it couldn't be loaded or
            valdiated.
        """
        data_dict = self._get_scan_data_dict()
        if data_dict is None:
            LOGGER.warning(f"Could not load scan data for {self.name}.")
            return None
        try:
            return HistoricScanData(**data_dict)
        except ValidationError:
            LOGGER.warning(f"Could not validate scan data for {self.name}.")
            return None

    def acquisition_info(self, skip_json: bool = False) -> ScanInfo:
        """Return the information to be used in the UI for the scan."""
        scan_files = self.get_scan_files()
        scan_images = self._extract_scan_images(scan_files)
        stitches = self._extract_final_stitches(scan_files)
        dzi_files = self._extract_dzi_files(scan_files)
        number_of_images = len(scan_images)
        stitch_available = len(stitches) > 0
        dzi = None if not dzi_files else str(dzi_files[0])

        scan_data = None if skip_json else self.get_scan_data()
        duration = (
            None
            if scan_data is None or scan_data.duration is None
            else scan_data.duration.total_seconds()
        )

        return ScanInfo(
            name=self.name,
            created=self.created_time,
            modified=self.get_modified_time(),
            duration=duration,
            number_of_images=number_of_images,
            stitch_available=stitch_available,
            dzi=dzi,
        )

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

    def save_scan_data(self, scan_data: BaseScanData) -> None:
        """Save the scan data for this scan to disk."""
        if self.scan_data_path is None:
            raise FileNotFoundError(
                "There is no images directory to save scan data into."
            )

        with open(self.scan_data_path, "w", encoding="utf-8") as f:
            f.write(scan_data.model_dump_json(indent=4))

    def save_scan_log(self, thing: lt.Thing) -> None:
        """Save the scan log to file.

        :param thing: The SmartScanThing. This is needed to exxtract the logs from the
            LabThings server.
        """
        self._log_saved_at = save_invocation_logs(
            filename=os.path.join(self.dir_path, "log.txt"),
            thing=thing,
            last_saved=self._log_saved_at,
            append=True,
        )

    def zip_files(self, final_version: bool = False) -> str:
        """Zips any images from the scan not yet zipped, return full path to zip.

        ``final_version`` Set true to stitch all files not just the scan images
        this should only be done at the end as it is not possible to update a file
        in a zip.
        """
        zip_fname = os.path.join(self.dir_path, "images.zip")

        # Use noqa as converting this into a 1 liner is not more readable.
        if os.path.isfile(zip_fname):  # noqa: SIM108
            # get a list of files in the existing zip
            zip_files = get_files_in_zip(zip_fname)
        else:
            zip_files = []

        # For each `filename.dzi` we need to skip the `filename_files` directory
        dzi_files = self._extract_dzi_files(self.get_scan_files())
        dzi_dirs = [dzi[:-4] + "_files" for dzi in dzi_files]

        with zipfile.ZipFile(zip_fname, mode="a") as scan_zip:
            for file in self.all_files(skip_dirs=dzi_dirs):
                # Don't zip zipfiles, dzi files, or files already in the zip
                if file.endswith((".zip", ".dzi")) or file in zip_files:
                    continue
                # If this is not the final version, then only zip image files.
                if not final_version and not IMAGE_REGEX.search(file):
                    continue

                scan_zip.write(os.path.join(self.dir_path, file), arcname=file)
        return zip_fname


class ScanDirectoryManager(AcquisitionDirectoryManager[ScanDirectory, ScanInfo]):
    """A class for managing interactions with scan directories."""

    DEFAULT_FOLDER_NAME = "scan"
    DIRECTORY_CLASS = ScanDirectory

    def __init__(self, base_dir: str) -> None:
        """Initialise the scan directory manager.

        :param base_dir: Path of the directory that holds all scans.
        """
        self._base_dir = base_dir
        if not os.path.exists(self._base_dir):
            os.makedirs(self._base_dir)
        self._lock = threading.RLock()

    def img_dir_for(self, scan_name: str) -> str:
        """Return the path for the image dir for a given scan name.

        Returns the path even if it doesn't exist
        """
        return os.path.join(self._base_dir, scan_name, IMG_DIR_NAME)

    @requires_lock
    def get_file_path_from(
        self, scan_name: str, filename: str, check_exists: bool = False
    ) -> Optional[str]:
        """Return the full file path for the file within a scan directory.

        If check_exists is True then None will be returned if the file does
        not exist.
        """
        file_path = os.path.join(self.path_for(scan_name), filename)
        if check_exists and not os.path.exists(file_path):
            return None
        return file_path

    @requires_lock
    def get_file_path_from_img_dir(
        self, scan_name: str, filename: str, check_exists: bool = False
    ) -> Optional[str]:
        """Return the full file path for the file within a scan directory.

        If check_exists is True, None is returned if the file does not exist. If False
        then the path is returned anyway
        """
        file_path = os.path.join(self.img_dir_for(scan_name), filename)
        if check_exists and not os.path.exists(file_path):
            return None
        return file_path

    def get_final_stitch_path(self, scan_name: str) -> Optional[str]:
        """Return the file full path for the final stitch.

        If no final stitch is found, return None
        """
        stitch_fname = self.DIRECTORY_CLASS(
            scan_name, self.base_dir
        ).get_final_stitch_name()
        if stitch_fname is None:
            return None
        return self.get_file_path_from_img_dir(scan_name, stitch_fname)

    @requires_lock
    def get_scan_data_path(self, scan_name: str) -> Optional[str]:
        """Return the file full path scan data JSON file.

        If no scan data JSON file is found, return None
        """
        scan_data_path = self.DIRECTORY_CLASS(scan_name, self.base_dir).scan_data_path
        if scan_data_path is None:
            return None
        if not os.path.isfile(scan_data_path):
            return None
        return scan_data_path

    def get_scan_data(self, scan_name: str) -> Optional[HistoricScanData]:
        """Return the scan data read from a JSON file as a dict."""
        return self.DIRECTORY_CLASS(scan_name, self.base_dir).get_scan_data()

    @requires_lock
    def new_acquisition_dir(self, name: Optional[str]) -> "ScanDirectory":
        """Create a new acquisition directory.

        :param name: Desired base name.
        :return: ScanDirectory instance.
        """
        full_name = self._unique_name(name)
        os.makedirs(self.path_for(full_name))
        os.makedirs(os.path.join(self.path_for(full_name), IMG_DIR_NAME))
        return self.DIRECTORY_CLASS(full_name, self.base_dir)

    @requires_lock
    def all_acquisitions_info(self, ongoing: Optional[str] = None) -> list[ScanInfo]:
        """Return a list of ScanInfo objects for all of the given acquisitions."""
        acquisitions: list[ScanInfo] = []
        for acquisition_name in self.all_acquisitions:
            # If the acquisition is ongoing send flag to skip reading the json data
            skip_json = acquisition_name == ongoing
            acquisition_dir = self.DIRECTORY_CLASS(acquisition_name, self.base_dir)
            info = acquisition_dir.acquisition_info(skip_json=skip_json)
            if info is not None:
                acquisitions.append(info)
        return acquisitions
