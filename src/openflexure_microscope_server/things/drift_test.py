"""Module contains the required functions and methods to carry out accuracy, repeatability and drift tests on the OFM stage."""

import labthings_fastapi as lt
from labthings_fastapi import exceptions as lte
from PIL import Image
import numpy as np
import random
from typing import Optional
from camera_stage_mapping import fft_image_tracking
from labthings_fastapi.types.numpy import DenumpifyingDict
import numpy.typing as npt
import time
import json
import os

# Things
from .autofocus import AutofocusThing
from .camera import CameraDependency as CamDep
from .stage import StageDependency as StageDep
from .temperature_sensor import TemperatureSensors

AutofocusDep = lt.deps.direct_thing_client_dependency(AutofocusThing, "/autofocus/")
TemperatureDep = lt.deps.direct_thing_client_dependency(
    TemperatureSensors, "/temperature_sensor/"
)


class DriftTracker:
    """Class for tracking data collection."""

    def __init__(
        self,
        initial_stage_pos,
        time_period,
        interval,
        timestamps=None,
        new_stage_pos=None,
        correlations=None,
        temperature=None,
    ) -> None:
        """Initialise necessary variables for tracking."""
        self.initial_stage_pos = initial_stage_pos
        self.new_stage_pos = new_stage_pos
        self.time_period = time_period
        self.interval = interval
        self.timestamps = timestamps if timestamps is not None else []
        self.temperature = temperature if temperature is not None else []
        self.correlations = correlations if correlations is not None else []


def _generate_random_step_sizes(xrange: list[int], yrange: list[int]) -> dict[str, int]:
    """Generate a dictionary of step sizes within the FOV.

    :param xrange: A list where the first index is the lowest of the range and the second index is the highest of the range for the x axis step size.
    :param yrange: A list where the first index is the lowest of the range and the second index is the highest of the range for the y axis step size.
    :return: A dictionary with keys 'x' and 'y' of randomly generated step sizes.
    """
    x_step = random.randrange(xrange[0], xrange[1]) * random.choice([1, -1])
    y_step = random.randrange(yrange[0], yrange[1]) * random.choice([1, -1])
    return {"x": x_step, "y": y_step}


def save_data(data: DriftTracker, path: str) -> dict:
    """Organise data into a dictionary and save as a json file."""
    dataset = {
        "initial_stage_pos": data.initial_stage_pos,
        "new_stage_pos": data.new_stage_pos,
        "time_period": data.time_period,
        "interval": data.interval,
        "timestamps": data.timestamps,
        "correlations": data.correlations,
        "temperatures": data.temperature,
    }

    with open(path, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=4)

    return dataset


def file_manager(path: str) -> int:
    """Check if relevant filepaths exist and creates them if they don't.

    This creates directories in a sequential way. For example, if driftTest2 is
    the last directory created, it will create a new directory called driftTest3.

    :param path: Directory path
    :return: Next directory number.
    """
    if not os.path.exists(path):
        os.makedirs(path)

    if len(os.listdir(path)) == 0:
        os.makedirs(f"{path}/driftTest_0")
        index = 0
    else:
        folder_nums = []
        for folder_name in os.listdir(path):
            folder_nums.append(int(folder_name.split("_")[1]))
        index = max(folder_nums) + 1
        os.makedirs(f"{path}/driftTest_{index}")

    return index


class DriftThing(lt.Thing):
    """A class for measuring the drift of the OpenFlexure Microscope Stage."""

    def _capture_image(
        self, cam: CamDep, image_path: Optional[str] = None, save: bool = False
    ) -> npt.ArrayLike:
        """Capture an image using the microscope.

        :param cam: A raw_thing_client depeendency for the camera.
        :param image_path: Location where image is saved to.
        :param save: If true, image is saved to disk at image_path location.
        :return: A numpy array of the captured image.
        """
        test_jpeg = cam.grab_jpeg()
        if save:
            test_jpeg.save(f"{image_path}start.jpeg")
        return np.array(Image.open(test_jpeg.open()))

    def measure(
        self,
        data: DriftTracker,
        interval: float,
        starting_image: npt.ArrayLike,
        path: str,
        cam: CamDep,
        temp: TemperatureDep,
    ) -> DriftTracker:
        """Capture an image, save the image and wait a given interval.

        :param interval: Time between images being captured.
        :param data: A dataclass used to track the data.
        :param cam: A raw_thing_client dependency for the camera.
        :param temp: A raw_thing_client dependency for the temperature sensor.
        :return: Dataclass with everything needed for analysis.
        """
        time.sleep(interval)
        image2 = self._capture_image(cam=cam)

        offset = fft_image_tracking.displacement_between_images(
            image_0=starting_image,
            image_1=image2,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )

        data.timestamps.append(time.time())

        data.correlations.append([offset[0], offset[1]])
        data.temperature.append(temp.read_sensors())

        save_data(data=data, path=f"{path}data.json")

        return data

    @lt.thing_action
    def drift_measurement(
        self,
        initial_move: bool,
        period: float,
        interval: float,
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
        temp: TemperatureDep,
        logger: lt.deps.InvocationLogger,
    ) -> None:
        """Measure drift of the stage over a given time period.

        :param initial_move: When `True`, measurement begins with an initial movement
        in a random direction and magnitude.
        :param period: Time(minutes) that the drift measurement runs for.
        :param interval: Time(seconds) between images being captured.
        :param autofocus: A direct_thing_client dependency for autofocus.
        :param cam: A raw_thing_client depeendency for the camera.
        :param stage: A direct_thing_client dependency for the microscope stage.
        :param logger: A direct_thing_client dependency for logging
        """
        data = DriftTracker(
            initial_stage_pos=stage.position,
            time_period=period,
            interval=interval,
        )

        if initial_move:
            logger.info("Making initial move")
            step_size = _generate_random_step_sizes([1500, 2500], [1500, 2500])
            stage.move_relative(x=step_size["x"], y=step_size["y"])
            autofocus.looping_autofocus(dz=800)
            data.new_stage_pos = stage.position

        drift_path = "/var/openflexure/drift_test"

        index = file_manager(path=drift_path)

        image_path = f"{drift_path}/driftTest_{index}/drift_test{index}_"

        t_end = time.time() + (60 * period)

        starting_image = self._capture_image(cam=cam, save=True, image_path=image_path)

        while time.time() < t_end:
            self.measure(
                data=data,
                interval=interval,
                starting_image=starting_image,
                path=image_path,
                cam=cam,
                temp=temp,
            )
            logger.info("Measurement complete.")

        cam.capture_and_save(jpeg_path=f"{image_path}end.jpeg")

        dataset = save_data(data=data, path=f"{image_path}data.json")

        logger.info("Drift test complete!")

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    @lt.thing_action
    def drift_dir(
        self,
        initial_move: list[int],
        period: float,
        interval: float,
        track_capture: bool,
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
        temp: TemperatureDep,
        logger: lt.deps.InvocationLogger,
        image_interval: int = 5,
    ) -> None:
        """Measure drift of the stage over a given time period with a chosen initial move.

        :param initial_move: X and Y step sizes in a list.
        :param period: Time(minutes) that the drift measurement runs for.
        :param interval: Time(seconds) between images being captured.
        :param track_capture: If true images are saved at given interval.
        :param image_interval: Frequency at which images are saved. Number of correlations between saved.
        :param autofocus: A direct_thing_client dependency for autofocus.
        :param cam: A raw_thing_client depeendency for the camera.
        :param stage: A direct_thing_client dependency for the microscope stage.
        :param logger: A direct_thing_client dependency for logging
        """
        data = DriftTracker(
            initial_stage_pos=stage.position,
            time_period=period,
            interval=interval,
        )

        logger.info(f"Making initial move: (x:{initial_move[0]}, y:{initial_move[1]})")
        stage.move_relative(x=initial_move[0], y=initial_move[1])
        autofocus.looping_autofocus(dz=800)
        data.new_stage_pos = stage.position

        drift_path = "/var/openflexure/drift_test"

        index = file_manager(path=drift_path)

        image_path = f"{drift_path}/driftTest_{index}/drift_test{index}_"

        t_end = time.time() + (60 * period)

        starting_image = self._capture_image(cam=cam, save=True, image_path=image_path)

        capture_count = 1

        while time.time() < t_end:
            self.measure(
                data=data,
                interval=interval,
                starting_image=starting_image,
                path=image_path,
                cam=cam,
                temp=temp,
            )
            if track_capture and capture_count % image_interval == 0:
                cam.capture_and_save(
                    jpeg_path=f"{image_path}cor{str(capture_count)}.jpeg"
                )
            capture_count += 1
            logger.info("Measurement complete.")

        cam.capture_and_save(jpeg_path=f"{image_path}end.jpeg")

        dataset = save_data(data=data, path=f"{image_path}data.json")

        logger.info("Drift test complete!")

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    def manual_measure(
        self,
        interval: float,
        starting_image: npt.ArrayLike,
        path,
        cam: CamDep,
        temp: TemperatureDep,
    ) -> None:
        """Capture an image, save the image and wait a given interval.

        :param interval: Time between images being captured.
        :param data: A dataclass used to track the data.
        :param cam: A raw_thing_client dependency for the camera.
        :param temp: A raw_thing_client dependency for the temperature sensor.
        :return: Dataclass with everything needed for analysis.
        """
        time.sleep(interval)
        image2 = self._capture_image(cam=cam)

        offset = fft_image_tracking.displacement_between_images(
            image_0=starting_image,
            image_1=image2,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )

        timestamp = time.time()

        correlation = [offset[0], offset[1]]
        temperature = temp.read_sensors()

        data = {
            "timestamp": timestamp,
            "correaltion": correlation,
            "temperature": temperature,
        }

        with open(path, "a", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    @lt.thing_action
    def drift_manual(
        self,
        initial_move: list[int],
        interval: float,
        track_capture: bool,
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
        temp: TemperatureDep,
        logger: lt.deps.InvocationLogger,
        image_interval: int = 5,
    ):
        """Drift test that can be manually stopped."""
        initial_data = {
            "initial move": initial_move,
            "interval": interval,
        }

        logger.info(f"Making initial move: (x:{initial_move[0]}, y:{initial_move[1]})")
        stage.move_relative(x=initial_move[0], y=initial_move[1])
        autofocus.looping_autofocus(dz=800)
        initial_data["new_stage_pos"] = stage.position

        drift_path = "/var/openflexure/drift_test"

        index = file_manager(path=drift_path)

        image_path = f"{drift_path}/driftTest_{index}/drift_test{index}_"

        starting_image = self._capture_image(cam=cam, save=True, image_path=image_path)

        with open(f"{image_path}data.json", "w", encoding="utf-8") as f:
            json.dump(initial_data, f, ensure_ascii=False, indent=4)

        capture_count = 1
        try:
            while True:
                self.manual_measure(
                    interval=interval,
                    starting_image=starting_image,
                    path=f"{image_path}data.json",
                    cam=cam,
                    temp=temp,
                )
                if track_capture and capture_count % image_interval == 0:
                    cam.capture_and_save(
                        jpeg_path=f"{image_path}cor{str(capture_count)}.jpeg"
                    )
                capture_count += 1
                logger.info("Measurement complete.")

        except lte.InvocationCancelledError:
            logger.info("Finishing drift test.")

        finally:
            cam.capture_and_save(jpeg_path=f"{image_path}end.jpeg")

            logger.info("Drift test complete!")

    last_calibration = lt.ThingSetting(initial_value=None, model=dict, readonly=True)
