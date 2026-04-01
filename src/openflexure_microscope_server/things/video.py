"""Time-lapse imaging behaviour.

This module defines a TimeLapseThing which performs repeated image acquisition
at fixed time intervals for a specified total duration.
"""

from __future__ import annotations

import math
import os
import threading
import time
from datetime import datetime
from typing import List, Optional, Sequence

import cv2
from fastapi import HTTPException
from pydantic import BaseModel

import labthings_fastapi as lt

from openflexure_microscope_server.things import OFMThing
from openflexure_microscope_server.things.autofocus import AutofocusThing
from openflexure_microscope_server.things.camera import BaseCamera
from openflexure_microscope_server.things.stage import BaseStage
from openflexure_microscope_server.ui import PropertyControl, property_control_for

from ..data_handling import (
    AcquisitionDirectory,
    AcquisitionDirectoryManager,
    AcquisitionInfo,
    BaseAcquisitionData,
)


class VideoListInfo(BaseModel):
    """The information to be sent to the Scan List tab."""

    videos: Sequence[VideoInfo]
    """The list of scans as ScanInfo objects"""

    ongoing: Optional[str] = None
    """The name of the ongoing scan or None"""


class ZipBlob(lt.blob.Blob):
    """A class representing a Zip file as a LabThings FastAPI Blob."""

    media_type: str = "application/zip"


class VideoSettingsModel(BaseAcquisitionData):
    """Settings used for a single time-lapse acquisition.

    These settings are serialisable and stored alongside captured images.
    """

    duration: float
    resolution: tuple[int, int]


class VideoInfo(AcquisitionInfo):
    """Additional info specific to Timelapses to show in the UI."""

    duration: float
    thumbnail: Optional[str] = None


class VideoDirectory(AcquisitionDirectory[VideoSettingsModel, VideoInfo]):
    """A class for managing interactions with timelapse directories."""

    METADATA_FILENAME = "video.json"
    METADATA_MODEL = VideoSettingsModel
    INFO_CLASS = VideoInfo

    def acquisition_info(self, skip_json: bool = False) -> Optional[VideoInfo]:
        """Return information about the Video if present.

        :param skip_json: whether to skip reading the json file associated with
                the Video, and only return known data.
        """
        acquisition_data = None if skip_json else self.get_data()
        thumb_path = os.path.join(self.dir_path, "thumbnail.jpeg")
        thumb_exists = os.path.exists(thumb_path)

        mod_time = self.modified_time()
        create_time = self.created_time
        duration = math.ceil(mod_time - create_time)

        return self.INFO_CLASS(
            name=self.name,
            created=create_time,
            modified=mod_time,
            duration=duration,
            thumbnail="thumbnail.jpeg" if thumb_exists else None,
        )


class VideoDirectoryManager(
    AcquisitionDirectoryManager[VideoDirectory, VideoInfo]
):
    """A class for managing interactions with Video directories."""

    DEFAULT_FOLDER_NAME = "video"
    DIRECTORY_CLASS = VideoDirectory


class VideoThing(OFMThing):
    """A Thing that performs time-lapse imaging.

    Captures images at fixed intervals (`dt`) for a total duration.
    Autofocus is optionally performed before each capture.
    """

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialize the TimeLapseThing.

        :param thing_server_interface: Interface to the LabThings server.
        """
        super().__init__(thing_server_interface)
        self._run_lock = threading.Lock()
        self.ongoing_video: Optional[str] = None

    def __enter__(self) -> VideoThing:
        """Set up the VideoThing when entering a context manager.

        :returns: Self reference for the context manager.
        """
        super().__enter__()
        self._dir_manager = VideoDirectoryManager(self.data_dir)
        return self

    # Properties
    display_name: str = lt.property(default="Video Imaging", readonly=True)
    """Display name used in the UI."""

    ui_blurb: str = lt.property(
        default=(
            "Capture a video"
        ),
        readonly=True,
    )
    """Short description displayed in the UI."""

    # Required Things
    _cam: BaseCamera = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()
    _autofocus: AutofocusThing = lt.thing_slot()

    # User settings
    duration: float = lt.setting(default=10.0, ge=0.1)
    """Time interval between captures in seconds."""

    resolution: tuple[int, int] = lt.setting(default=(1640, 1232))

    @lt.property
    def ready(self) -> bool:
        """Check whether the VideoThing is ready to start.

        :returns: True if both camera and autofocus are set, False otherwise.
        """
        return self._cam is not None

    def build_settings(
        self, video_dir: VideoDirectory
    ) -> VideoSettingsModel:
        """Build a serialisable settings object for this run.

        :param images_dir: Path to the directory where images will be saved.
        :returns: Model containing all current run parameters.
        """
        if self.duration <= 0:
            raise ValueError("Total duration must be greater than 0 seconds.")
        
        return VideoSettingsModel(
            duration=self.duration,
            resolution=self.resolution,
            name=video_dir.name,
            start_time=datetime.now(),
        )

    @lt.property
    def videos(self) -> VideoListInfo:
        """Return a list of all timelapses on the microscope in a JSON-serializable format."""
        ongoing_name = self.ongoing_video if self.ongoing_video else None
        video_infos = self._dir_manager.all_acquisitions_info()
        return VideoListInfo(videos=video_infos, ongoing=ongoing_name)

    @lt.action
    def run_video(self, experiment_name: str = "") -> None:
        """Start a time-lapse acquisition.

        Acquires a run lock, creates a timelapse directory, stores it in
        ongoing_timelapse, executes the acquisition loop, handles
        cancellations, and ensures cleanup.

        :param experiment_name: Name of the experiment (used for data directory).
        :raises lt.exceptions.InvocationCancelledError: If the run is cancelled by the user.
        """
        with self._run_lock:
            video_dir = self._dir_manager.new_acquisition_dir(experiment_name)
            self.ongoing_video = video_dir.name
            self.logger.info("Video started")

            try:
                self._latest_name = self.ongoing_video
                self._execute_video(video_dir)
            except lt.exceptions.InvocationCancelledError:
                self.logger.info("Stopping video because it was cancelled.")
            finally:
                self.ongoing_video = None

    def _execute_video(self, video_dir: VideoDirectory) -> None:
        """Run the internal loop for capturing images.

        :param timelapse_dir: TimelapseDirectory object where images and settings are stored.
        """
        # Save the settings using the metadata file
        settings = self.build_settings(video_dir)
        video_dir.save_metadata(settings)

        thumb_path = os.path.join(video_dir.dir_path, "thumbnail.jpeg")
        self._cam.capture_and_save(
            jpeg_path=thumb_path,
            save_resolution=self.resolution,
        )

        # Just call the camera's own method
        self._cam.record_video(filename=os.path.join(video_dir.dir_path,settings.name), duration=settings.duration)

        video_dir.save_log(self)

    @lt.action
    def extract_frames(self, video_name):
        video_dir = os.path.join(self.data_dir, video_name)
        filename = os.path.join(video_dir, video_name+'.h264')
        self.logger.info(filename)
        cap = cv2.VideoCapture(filename)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_number = 0

        frames_path = os.path.join(video_dir, 'frames')
        os.makedirs(frames_path, exist_ok=True)

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            timestamp = frame_number / fps
            cv2.imwrite(os.path.join(frames_path, f"frame_{frame_number:04d}.jpeg"), frame)
            frame_number += 1

        cap.release()

    _latest_name: Optional[str] = None

    @lt.property
    def latest_name(self) -> Optional[str]:
        """The name of the last timelapse to be started."""
        return self._latest_name

    @lt.endpoint(
        "delete",
        "videos/{name}",
        responses={
            200: {"description": "Successfully deleted timelapse"},
            400: {"description": "An error occurred while trying to delete timelapse"},
        },
    )
    def delete_video(self, name: str) -> None:
        """Delete the folder for the specified timelapse.

        This endpoint allows timelapse to be deleted from disk.

        :param name: The name of the timelapse to delete
        """
        if not self._dir_manager.exists(name):
            self.logger.warning(f"Cannot find a timelapse of name {name}")
            raise HTTPException(400, "Timelapse not found")
        deleted_scan_success = self._delete_video(name)
        if not deleted_scan_success:
            raise HTTPException(400, "Couldn't delete timelapse, check log for details")

    def _delete_video(self, name: str) -> bool:
        """Delete a timelapse.

        This is a wrapper around timelapse manager's delete_timelapse that logs to the
        things logger if there is a problem.
        """
        if self.ongoing_video is not None and name == self.ongoing_video:
            self.logger.error("Attempted to delete ongoing timelapse.")
            return False
        try:
            self._dir_manager.delete(name)
            return True
        except Exception as e:
            self.logger.warning(
                "Attempted to delete timelapse " + name + ", which failed."
                " Server sent response" + str(e)
            )
            return False

    @lt.endpoint(
        "delete",
        "videos",
    )
    def delete_all_videos(self) -> None:
        """Delete all the timelapses on the microscope.

        **This will irreversibly remove all timelapse data from the
        microscope!**
        Use with extreme caution.
        """
        for name in self._dir_manager.all_acquisitions:
            self._delete_video(name)

    @lt.property
    def settings_ui(self) -> List[PropertyControl]:
        """Return a list of UI controls for time-lapse settings.

        :returns: Controls for dt, total_duration, and autofocus_dz.
        """
        return [
            property_control_for(
                self, "duration", label="Duration"
            ),
        ]
