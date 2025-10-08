"""Module contains necessary functionality for measuring the accuracy and repeatability."""

import labthings_fastapi as lt
from PIL import Image
import numpy as np
from camera_stage_mapping import fft_image_tracking
from labthings_fastapi.types.numpy import DenumpifyingDict
from typing import Literal
import numpy.typing as npt
from .drift_test import _generate_random_step_sizes as random_step
import random

# Things
from .autofocus import AutofocusThing
from .camera_stage_mapping import CameraStageMapper
from .camera import CameraDependency as CamDep
from .stage import StageDependency as StageDep

CSMDep = lt.deps.direct_thing_client_dependency(
    CameraStageMapper, "/camera_stage_mapping/"
)
AutofocusDep = lt.deps.direct_thing_client_dependency(AutofocusThing, "/autofocus/")


class AccRepTracker:
    """Class for tracking data collection."""

    def __init__(self, stage_coords=None, pixels=None, start_difs=None):
        """Initialise necessary variables for tracking."""
        self.stage_coords = stage_coords if stage_coords is not None else []
        self.pixels = pixels if pixels is not None else []
        self.start_difs = start_difs if start_difs is not None else []

    def measure(self, current_pos, cor):
        """Collect the stage position and correlation value.

        :param current_pos: The current stage position.
        :param cor: The correlation value being recorded.
        """
        self.stage_coords.append(current_pos)
        self.pixels.append(cor)

    def save_start_diffs(self, pixel_diff):
        """Save the correlation between two images.

        This is used to measure the pixel difference between
        images of the starting position and when it returns to
        the starting position.

        :param pixel_diff: Pixel difference between two images.
        """
        self.start_difs.append(pixel_diff)


def circle(radius: float, x: float) -> float:
    """Circle function assuming (0,0) centre.

    :param radius: Radius of the circle.
    :param x: X coordinate of the circle.
    :return: Corresponding y coordinate of the circle.
    """
    return np.sqrt(radius**2 - x**2)


def cal_radius(x: int, y: int) -> float:
    """Calculate radius based on x and y coordinates.

    :param x: x coordinate.
    :param y: y coordinate.
    :return: Radius of circle.
    """
    return np.sqrt(x**2 + y**2)


def find_theta(x: int, y: int) -> float:
    """Calculate theta for polar coordinates.

    :param x: x coordinate.
    :param y: y coordinate.
    :return: Angle theta for polar coordinates.
    """
    return np.arctan(y / x)


def new_x(r: float, theta: float) -> float:
    """Calculate x position based on new radius.

    :param r: Radius of circle
    :param theta: Angle of x and y coordinates.
    :return: x position in new circle.
    """
    return r * np.cos(theta)


def new_y(r: float, theta: float) -> float:
    """Calculate y position based on new radius.

    :param r: Radius of circle
    :param theta: Angle of x and y coordinates.
    :return: y position in new circle.
    """
    return r * np.sin(theta)


def backlash_coords(x: int, y: int) -> list[float]:
    """Calculate backlash accounted move using polar coordinates.

    Extends the radius by 200 and calculates coordinates in new circle.

    :param x: x coordinate.
    :param y: y coordinate.
    :return: x and y coordinates in circle with increased radius of 200
    """
    backlash_dir = _backlash_dir(x_move=x, y_move=y)
    radius = cal_radius(x=x, y=y)
    theta = find_theta(x=x, y=y)
    new_radius = (radius + 200) * backlash_dir["x"]
    return [new_x(r=new_radius, theta=theta), new_y(r=new_radius, theta=theta)]


def _compare_start_pos(
    image1: npt.ArrayLike, image2: npt.ArrayLike, data: AccRepTracker
) -> None:
    """Find the displacement between two images of the starting position.

    :param image1: First image of the starting position.
    :param image2: Second image of the starting position.
    :param data: A class object for tracking data.
    """
    offset = fft_image_tracking.displacement_between_images(
        image_0=image1,
        image_1=image2,
        sigma=10,
        fractional_threshold=0.1,
        pad=True,
    )
    data.save_start_diffs(offset)


def _backlash_dir(x_move: int, y_move: int) -> dict[str, float]:
    """Calculate the direction the stage needs to move to account for backlash.

    :param x_move: The number of steps the stage will move in x.
    :param y_move: The number of steps the stage will move in y.
    :return: Dictionary with keys 'x' and 'y' where both are
    +/-1 depending on the direction the stage will move.
    """
    return {"x": (x_move / abs(x_move)), "y": (y_move / abs(y_move))}


def circle_move(radius):
    """Generate move to point around a circle."""
    rand_x = random.randrange(-radius, radius)
    return [rand_x, round(circle(radius=radius, x=rand_x) * random.choice([1, -1]))]


class AccRepThing(lt.Thing):
    """A class for measureing the drift and repeatability."""

    def prep_start(self, x_move: int, y_move: int, stage: StageDep) -> None:
        """Prep the stage to move in the direction chosen.

        To avoid backlash caused by any previous movements, move the stage
        200, -400 and 200 steps where the final movement is in the same
        direction the stage will move for data collection.

        :param x_move: The number of steps the stage will move in x.
        :param y_move: The number of steps the stage will move in y.
        :param stage: A direct_thing_client dependency for the microscope stage.
        """
        if x_move == 0 and y_move != 0:
            x_factor = 0
            y_factor = y_move / abs(y_move)
        elif y_move == 0 and x_move != 0:
            x_factor = x_move / abs(x_move)
            y_factor = 0
        else:
            x_factor = x_move / abs(x_move)
            y_factor = y_move / abs(y_move)
        for i in [200, -400, 200]:
            stage.move_relative(x=i * x_factor, y=i * y_factor)

    def capture_image(self, cam: CamDep) -> npt.ArrayLike:
        """Capture an image using the microscope.

        :param cam: A raw_thing_client depeendency for the camera.
        :return: A numpy array of the captured image.
        """
        test_jpeg = cam.grab_jpeg()
        return np.array(Image.open(test_jpeg.open()))

    def move_and_measure(
        self,
        x_move: int,
        y_move: int,
        data: AccRepTracker,
        starter: Literal[1, 2],
        backlash: bool,
        stage: StageDep,
        cam: CamDep,
        autofocus: AutofocusDep,
    ) -> npt.ArrayLike:
        """Capture an image and move a given step size and capture a second image. Displacement in pixels between the two images is calculated.

        :param x_move: The step size moved in x.
        :param y_move: The step size moved in y.
        :param data: A class object for tracking data.
        :param starter: Specifies whether the first or second image is the starting position.
        :param autofocus: A direct_thing_client dependency for autofocus.
        :param cam: A raw_thing_client depeendency for the camera.
        :param stage: A direct_thing_client dependency for the microscope stage.
        :param backlash: If true, the move will account for backlash.
        :return: The image of the starting position. This is specified by starter param.
        """
        image1 = self.capture_image(cam=cam)
        if backlash:
            backlash_x, backlash_y = backlash_coords(x=x_move, y=y_move)
            target_move = [backlash_x - x_move, backlash_y - y_move]
            stage.move_relative(x=backlash_x, y=backlash_y)
            stage.move_relative(x=-target_move[0], y=-target_move[1])
        else:
            stage.move_relative(x=x_move, y=y_move)
        if abs(x_move) > 1000 or abs(y_move) > 1000:
            autofocus.looping_autofocus(dz=600)
        image2 = self.capture_image(cam=cam)
        offset = fft_image_tracking.displacement_between_images(
            image_0=image1,
            image_1=image2,
            sigma=10,
            fractional_threshold=0.1,
            pad=True,
        )
        data.measure(stage.position, offset)
        if starter == 1:
            start_image = image1
        else:
            start_image = image2

        return start_image

    @lt.thing_action
    def accrep_test_rand(
        self,
        repeats: int,
        step_size: Literal["small", "big"],
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
    ) -> None:
        """Move the stage between the starting position and a randomly selected position.

        The randomly selected position needs to be within the starting FOV.

        :param repeats: The number of times repeatability is tested.
        :param step_size: Defines whether it uses big step range or small step range.
        :param autofocus: A direct_thing_client dependency for autofocus.
        :param cam: A raw_thing_client depeendency for the camera.
        :param stage: A direct_thing_client dependency for the microscope stage.
        """
        data = AccRepTracker()
        if step_size == "small":
            number_steps = random_step([300, 410], [250, 308])
        else:
            number_steps = random_step([1500, 2500], [1500, 2500])

        self.prep_start(x_move=number_steps["x"], y_move=number_steps["y"], stage=stage)
        print(number_steps)
        print(f"Starting position is {stage.position}")  # pyright: ignore[reportAttributeAccessIssue]
        autofocus.looping_autofocus(dz=800)  # pyright: ignore[reportAttributeAccessIssue]
        for _ in range(repeats):
            start_img1 = self.move_and_measure(
                x_move=number_steps["x"],
                y_move=number_steps["y"],
                data=data,
                starter=1,
                backlash=False,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            start_img2 = self.move_and_measure(
                x_move=-number_steps["x"],
                y_move=-number_steps["y"],
                data=data,
                starter=2,
                backlash=False,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            _compare_start_pos(image1=start_img1, image2=start_img2, data=data)

        dataset = {
            "stage_coords": data.stage_coords,
            "pixels": data.pixels,
            "start_difs": data.start_difs,
        }

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    @lt.thing_action
    def accrep_test(
        self,
        repeats: int,
        x_size: int,
        y_size: int,
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
    ) -> None:
        """Move the stage between the starting position and a chosen distance.

        The randomly selected position needs to be within the starting FOV.

        :param repeats: The number of times repeatability is tested.
        :param x_size: Number of steps moved in x
        :param y_size: Number of steps moved in y
        :param autofocus: A direct_thing_client dependency for autofocus.
        :param cam: A raw_thing_client depeendency for the camera.
        :param stage: A direct_thing_client dependency for the microscope stage.
        """
        data = AccRepTracker()

        self.prep_start(x_move=x_size, y_move=y_size, stage=stage)
        print(f"Starting position is {stage.position}")  # pyright: ignore[reportAttributeAccessIssue]
        autofocus.looping_autofocus(dz=800)  # pyright: ignore[reportAttributeAccessIssue]
        for _ in range(repeats):
            start_img1 = self.move_and_measure(
                x_move=x_size,
                y_move=y_size,
                data=data,
                starter=1,
                backlash=False,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            start_img2 = self.move_and_measure(
                x_move=-x_size,
                y_move=-y_size,
                data=data,
                starter=2,
                backlash=False,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            _compare_start_pos(image1=start_img1, image2=start_img2, data=data)

        dataset = {
            "stage_coords": data.stage_coords,
            "pixels": data.pixels,
            "start_difs": data.start_difs,
            "step_size": [x_size, y_size],
        }

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    @lt.thing_action
    def acc_rep_test_rand_dir(
        self,
        repeats: int,
        radius: float,
        stage: StageDep,
        autofocus: AutofocusDep,
        cam: CamDep,
    ):
        """Measure accuracy and repeatability with constant magnitude and random direction."""
        data = AccRepTracker()
        print(f"Starting position is {stage.position}")  # pyright: ignore[reportAttributeAccessIssue]
        autofocus.looping_autofocus(dz=800)
        for _ in range(repeats):
            move = circle_move(radius)
            start_img1 = self.move_and_measure(
                x_move=move[0],
                y_move=move[1],
                data=data,
                starter=1,
                backlash=True,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            start_img2 = self.move_and_measure(
                x_move=-move[0],
                y_move=-move[1],
                data=data,
                starter=2,
                backlash=True,
                stage=stage,
                cam=cam,
                autofocus=autofocus,
            )
            _compare_start_pos(image1=start_img1, image2=start_img2, data=data)

        dataset = {
            "stage_coords": data.stage_coords,
            "pixels": data.pixels,
            "start_difs": data.start_difs,
            "radius": radius,
        }

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    last_calibration = lt.ThingSetting(initial_value=None, model=dict, readonly=True)
