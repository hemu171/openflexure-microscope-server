"""Module contains the required functions and methods to carry out accuracy, repeatability and drift tests on the OFM stage."""

import json
import os
import time
from typing import Mapping, Optional

import numpy as np
import numpy.typing as npt
from PIL import Image

import labthings_fastapi as lt
from camera_stage_mapping import fft_image_tracking

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper
from .stage import BaseStage
from .stage_creep_test import _gather_scope_data, file_manager


class DriftTracker:
    """Class for tracking data collection."""

    def __init__(
        self,
        initial_stage_pos: Mapping[str, int],
        time_period: int | float,
        interval: int | float,
        image_interval: int | float,
        timestamps: Optional[list[float]] = None,
        new_stage_pos: Mapping[str, int] | None = None,
        correlations: Optional[list[list[float]]] = None,
    ) -> None:
        """Initialise necessary variables for tracking."""
        self.initial_stage_pos = initial_stage_pos
        self.new_stage_pos = new_stage_pos
        self.time_period = time_period
        self.interval = interval
        self.image_interval = image_interval
        self.timestamps = timestamps if timestamps is not None else []
        self.correlations = correlations if correlations is not None else []


def save_data(data: DriftTracker, path: str) -> dict:
    """Organise data into a dictionary and save as a json file."""
    dataset = {
        "initial_stage_pos": data.initial_stage_pos,
        "new_stage_pos": data.new_stage_pos,
        "time_period": data.time_period,
        "interval": data.interval,
        "timestamps": data.timestamps,
        "correlations": data.correlations,
        "image_interval": data.image_interval,
    }

    with open(path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=4)

    return dataset


class DriftThing(lt.Thing):
    """A class for measuring the drift of the OpenFlexure Microscope Stage."""

    _autofocus: AutofocusThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()
    _csm: CameraStageMapper = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise drift thing."""
        super().__init__(thing_server_interface)

    def _capture_image(
        self, image_path: Optional[str] = None, save: bool = False
    ) -> npt.ArrayLike:
        """Capture an image using the microscope.

        :param cam: A raw_thing_client depeendency for the camera.
        :param image_path: Location where image is saved to.
        :param save: If true, image is saved to disk at image_path location.
        :return: A numpy array of the captured image.
        """
        test_jpeg = self._cam.grab_jpeg()
        if save:
            test_jpeg.save(f"{image_path}.jpeg")
        return np.array(Image.open(test_jpeg.open()))  # pyright: ignore[reportArgumentType]

    def measure(
        self,
        data: DriftTracker,
        interval: float,
        starting_image: npt.ArrayLike,
        path: str,
    ) -> DriftTracker:
        """Capture an image, save the image and wait a given interval.

        :param interval: Time between images being captured.
        :param data: A dataclass used to track the data.
        :return: Dataclass with everything needed for analysis.
        """
        time.sleep(interval)
        image2 = self._capture_image()

        offset = fft_image_tracking.displacement_between_images(
            image_0=starting_image,
            image_1=image2,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )

        data.timestamps.append(time.time())

        data.correlations.append([float(offset[0]), float(offset[1])])

        save_data(data=data, path=f"{path}/drift_data.json")

        return data

    @lt.action
    def drift_dir(
        self,
        initial_move: list[int],
        period: float,
        interval: float,
        track_capture: bool,
        note: str,
        image_interval: int = 5,
    ) -> None:
        """Measure drift of the stage over a given time period with a chosen initial move.

        :param initial_move: X and Y step sizes in a list.
        :param period: Time(minutes) that the drift measurement runs for.
        :param interval: Time(seconds) between images being captured.
        :param track_capture: If true images are saved at given interval.
        :param image_interval: Frequency at which images are saved. Number of correlations between saved.
        """
        data = DriftTracker(
            initial_stage_pos=self._stage.position,
            time_period=period,
            interval=interval,
            image_interval=image_interval,
        )

        self.logger.info(
            f"Making initial move: (x:{initial_move[0]}, y:{initial_move[1]})"
        )
        self._stage.move_relative(x=initial_move[0], y=initial_move[1])
        self._autofocus.looping_autofocus(dz=800)
        data.new_stage_pos = self._stage.position

        drift_path = "/var/openflexure/drift_test"

        path = file_manager(path=drift_path, test_name="driftTest")

        if not os.path.exists(f"{path}/tracked_images"):
            os.makedirs(f"{path}/tracked_images")

        self.logger.info("Gathering microscope information.")
        _gather_scope_data(note=note, filepath=path)

        t_end = time.time() + (60 * period)

        starting_image = self._capture_image(save=True, image_path=f"{path}/img_start")

        capture_count = 1

        while time.time() < t_end:
            self.measure(
                data=data,
                interval=interval,
                starting_image=starting_image,
                path=path,
            )
            if track_capture and capture_count % image_interval == 0:
                self._cam.capture_and_save(
                    jpeg_path=f"{path}/tracked_images/img_cor{str(capture_count)}.jpeg"
                )
            capture_count += 1
            self.logger.info("Measurement complete.")

        self._cam.capture_and_save(jpeg_path=f"{path}/img_end.jpeg")

        self.logger.info("Drift test complete!")
