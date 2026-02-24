"""Time-lapse imaging behaviour.

This module defines a TimeLapseThing which performs repeated image acquisition
at fixed time intervals for a specified total duration.
"""

from __future__ import annotations

import threading
import time
from typing import List

from pydantic import BaseModel

import labthings_fastapi as lt

from openflexure_microscope_server import scan_directories
from openflexure_microscope_server.things import OFMThing
from openflexure_microscope_server.things.autofocus import AutofocusThing
from openflexure_microscope_server.things.camera import BaseCamera
from openflexure_microscope_server.things.stage import BaseStage
from openflexure_microscope_server.ui import PropertyControl, property_control_for


class TimeLapseSettingsModel(BaseModel):
    """Settings used for a single time-lapse acquisition.

    These settings are serialisable and stored alongside captured images.
    """

    dt: float
    total_duration: float
    autofocus_dz: int
    save_resolution: tuple[int, int]
    images_dir: str


class TimeLapseThing(OFMThing):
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
        self.ongoing_timelapse: scan_directories.ScanDirectory | None = None

    def __enter__(self) -> TimeLapseThing:
        """Set up the TimeLapseThing when entering a context manager.

        Creates a ScanDirectoryManager in the same style as SmartScan.

        :returns: Self reference for the context manager.
        """
        super().__enter__()
        self._dir_manager = scan_directories.ScanDirectoryManager(self.data_dir)
        return self

    # Properties
    display_name: str = lt.property(default="Time-Lapse Imaging", readonly=True)
    """Display name used in the UI."""

    ui_blurb: str = lt.property(
        default=(
            "Capture images at regular time intervals for a specified duration. "
            "Autofocus may be performed before each capture."
        ),
        readonly=True,
    )
    """Short description displayed in the UI."""

    # Required Things
    _cam: BaseCamera = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()
    _autofocus: AutofocusThing = lt.thing_slot()

    # User settings
    dt: float = lt.setting(default=10.0, ge=0.1)
    """Time interval between captures in seconds."""

    total_duration: float = lt.setting(default=600.0, ge=1.0)
    """Total duration of the time-lapse in seconds."""

    autofocus_dz: int = lt.setting(default=1000, le=3000)
    """Z range in steps over which autofocus is performed."""

    save_resolution: tuple[int, int] = lt.setting(default=(1640, 1232))
    """Image resolution for saved captures (width, height)."""

    @lt.property
    def ready(self) -> bool:
        """Check whether the TimeLapseThing is ready to start.

        :returns: True if both camera and autofocus are set, False otherwise.
        """
        return self._cam is not None and self._autofocus is not None

    def build_settings(self, images_dir: str) -> TimeLapseSettingsModel:
        """Build a serialisable settings object for this run.

        :param images_dir: Path to the directory where images will be saved.
        :returns: Model containing all current run parameters.
        """
        return TimeLapseSettingsModel(
            dt=self.dt,
            total_duration=self.total_duration,
            autofocus_dz=self.autofocus_dz,
            save_resolution=self.save_resolution,
            images_dir=images_dir,
        )

    @lt.action
    def run_timelapse(self, experiment_name: str) -> None:
        """Start a time-lapse acquisition.

        Acquires a run lock, creates a scan directory, stores it in
        `self.ongoing_timelapse`, executes the acquisition loop, handles
        cancellations, and ensures cleanup.

        :param experiment_name: Name of the experiment (used for scan directory).
        :raises lt.exceptions.InvocationCancelledError: If the run is cancelled by the user.
        """
        with self._run_lock:
            timelapse_dir = self._dir_manager.new_scan_dir(experiment_name)
            self.ongoing_timelapse = timelapse_dir
            self.logger.info("Timelapse started")

            try:
                self._execute_timelapse(timelapse_dir)
            except lt.exceptions.InvocationCancelledError:
                self.logger.info("Stopping timelapse because it was cancelled.")
            finally:
                self.ongoing_timelapse = None

    def _execute_timelapse(self, timelapse_dir: scan_directories.ScanDirectory) -> None:
        """Run the internal loop for capturing images.

        :param timelapse_dir: ScanDirectory object where images and settings are stored.
        """
        images_dir = timelapse_dir.images_dir
        settings = self.build_settings(images_dir)
        timelapse_dir.save_scan_data(settings)

        start_time = time.time()
        end_time = start_time + self.total_duration
        next_capture = start_time
        image_index = 0

        while time.time() < end_time:
            # Perform autofocus if requested
            if self.autofocus_dz > 200:
                self._autofocus.fast_autofocus(dz=self.autofocus_dz, start="centre")

            # Capture image
            filename = f"img_{image_index:05d}.jpeg"
            self._cam.capture_and_save(
                jpeg_path=f"{images_dir}/{filename}",
                save_resolution=self.save_resolution,
            )
            self.logger.info(f"Capture number {image_index + 1} completed.")

            image_index += 1

            # Wait until next scheduled capture
            next_capture += self.dt
            sleep_time = next_capture - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)
            else:
                self.logger.warning(
                    "Insufficient time between images to autofocus and capture. "
                    "Consider disabling autofocus or increasing delay between images"
                )

    @lt.property
    def settings_ui(self) -> List[PropertyControl]:
        """Return a list of UI controls for time-lapse settings.

        :returns: Controls for dt, total_duration, and autofocus_dz.
        """
        return [
            property_control_for(self, "dt", label="Time Between Captures (seconds)"),
            property_control_for(
                self, "total_duration", label="Total Duration (seconds)"
            ),
            property_control_for(self, "autofocus_dz", label="Autofocus Range (steps)"),
        ]
