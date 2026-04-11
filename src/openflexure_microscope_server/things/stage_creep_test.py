"""Module contains the required functions and methods to characterise the creep motion of the OpenFlexure Microscope Translation Stage."""

import json
import os
import socket
import time
from datetime import datetime
from typing import Optional

import numpy as np
import numpy.typing as npt
from PIL import Image

import labthings_fastapi as lt
from camera_stage_mapping import fft_image_tracking

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper
from .stage import BaseStage


def file_manager(path: str, test_name: str) -> str:
    """Check if relevant filepaths exist and creates them if they don't.

    This creates directories in a sequential way. For example, if stageCreepTest2 is
    the last directory created, it will create a new directory called stageCreepTest3.

    :param path: Directory path
    :return: Filepath to save data to.
    """
    hostname = socket.gethostname()
    if not os.path.exists(path):
        os.makedirs(path)

    if len(os.listdir(path)) == 0:
        return_path = f"{path}/{test_name}_{hostname}_0"
        os.makedirs(return_path)
    else:
        folder_nums = []
        for folder_name in os.listdir(path):
            folder_nums.append(int(folder_name.split("_")[-1]))
        index = max(folder_nums) + 1
        return_path = f"{path}/{test_name}_{hostname}_{index}"
        os.makedirs(return_path)

    return return_path


def _gather_scope_data(note: str, filepath: str) -> None:
    """Collect and store microscope data in a JSON file.

    :param note: Description of the test being carried out.
    :param filepath: Directory where scope data should be stored.
    """
    scope_data = {
        "hostname": socket.gethostname(),
        "date": datetime.today().strftime("%Y-%m-%d"),
        "notes": note,
    }

    with open(f"{filepath}/scope_data.json", "w", encoding="utf-8") as f:
        json.dump(scope_data, f, ensure_ascii=False, indent=4)


class StageCreepThing(lt.Thing):
    """A class containing all necessary methods for running the stage creep test."""

    _autofocus: AutofocusThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()
    _csm: CameraStageMapper = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise stage creep test."""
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
        return np.array(Image.open(test_jpeg.open()))

    def creep_test_axis(
        self,
        step_size: dict[str, int],
        interval: int,
        axis_time: int,
        path: str,
        track_capture: bool,
        image_interval: int,
    ) -> tuple[list[float], list[float]]:
        """Measure the stage creep in a single axis.

        :param step_size: Number of steps taken before measuring stage creep.
        :param interval: Interval between images are captured (seconds).
        :param axis_time: Total time of measurement (minutes).
        :param path: Filepath where images are saved.
        :return: List of correlations and timestamps
        """
        t_end = time.time() + (60 * axis_time)
        self._stage.move_relative(x=step_size["x"], y=step_size["y"])
        self._autofocus.looping_autofocus()
        starting_image = self._capture_image(
            image_path=f"{path}/img_{time.time()}_start", save=True
        )
        if track_capture:
            os.makedirs(f"{path}/tracked_images/x_{step_size['x']}_y_{step_size['y']}")
        correlations = []
        timestamps = []
        capture_count = 1
        while time.time() < t_end:
            time.sleep(interval)
            image2 = self._capture_image()
            offset = fft_image_tracking.displacement_between_images(
                image_0=starting_image,
                image_1=image2,
                sigma=10,
                fractional_threshold=0.1,
                pad=True,
            )
            correlations.append(list(offset))
            timestamps.append(time.time())
            if track_capture and capture_count % image_interval == 0:
                self._cam.capture_and_save(
                    jpeg_path=f"{path}/tracked_images/x_{step_size['x']}_y_{step_size['y']}/img_cor{str(capture_count)}.jpeg"
                )
            capture_count += 1
        self._capture_image(image_path=f"{path}/img_{time.time()}_end", save=True)
        return correlations, timestamps

    @lt.action
    def perform_creep_test(
        self,
        interval: int,
        axis_time: int,
        step_size: int,
        note: str,
        image_interval: int = 5,
    ) -> None:
        """Measure creep of the microscope after a given step size in all 4 directions.

        :param step_size: Number of steps taken before measuring stage creep.
        :param interval: Interval between images are captured (seconds).
        :param axis_time: Total time of measurement (minutes).
        """
        self.logger.info("Beginning creep test.")

        start_pos = self._stage.get_xyz_position()

        stage_creep_path = "/var/openflexure/stageCreep_test"

        path = file_manager(path=stage_creep_path, test_name="stageCreepTest")

        if not os.path.exists(f"{path}/tracked_images"):
            os.makedirs(f"{path}/tracked_images")

        self.logger.info("Gathering microscope information.")
        _gather_scope_data(note=note, filepath=path)

        data_dict = {}

        for axis in ["x", "y"]:
            for direction in [1, -1]:
                movement = {"x": 0, "y": 0}
                dir_string = "positive" if direction == 1 else "negative"
                key = f"{axis}_{dir_string}"
                data_dict[key] = {}
                movement[axis] = step_size * direction
                self.logger.info(
                    f"Moving {movement[axis]} steps and waiting {axis_time} minutes."
                )
                cors, timestamps = self.creep_test_axis(
                    step_size=movement,
                    interval=interval,
                    axis_time=axis_time,
                    path=path,
                    track_capture=True,
                    image_interval=image_interval,
                )

                data_dict[key]["correlations"] = cors
                data_dict[key]["timestamps"] = timestamps
                self.logger.info("Returning to starting position.")
                self._stage.move_absolute(
                    x=start_pos[0], y=start_pos[1], z=start_pos[2]
                )

        data_dict["step_size"] = step_size
        data_dict["interval"] = interval
        data_dict["time"] = axis_time
        data_dict["image_interval"] = image_interval

        with open(f"{path}/stageCreepData.json", "w", encoding="utf-8") as f:
            json.dump(data_dict, f, ensure_ascii=False, indent=4)

        self.logger.info("Stage creep test complete.")
