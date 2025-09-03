"""Module contains necessary functionality for measuring the accuracy and repeatability."""

import labthings_fastapi as lt
from PIL import Image
import numpy as np
import random
from camera_stage_mapping import fft_image_tracking
from labthings_fastapi.types.numpy import DenumpifyingDict
from typing import Literal
import numpy.typing as npt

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


def _generate_random_step_sizes(xrange: list[int], yrange: list[int]) -> dict[str, int]:
    """Generate a dictionary of step sizes within the FOV.

    :param xrange: A list where the first index is the lowest of the range and the second index is the highest of the range for the x axis step size.
    :param yrange: A list where the first index is the lowest of the range and the second index is the highest of the range for the y axis step size.
    :return: A dictionary with keys 'x' and 'y' of randomly generated step sizes.
    """
    x_step = random.randrange(xrange[0], xrange[1]) * random.choice([1, -1])
    y_step = random.randrange(yrange[0], yrange[1]) * random.choice([1, -1])
    return {"x": x_step, "y": y_step}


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


def _backlash_move(x_move: int, y_move: int) -> dict[str, float]:
    """Calculate the direction the stage needs to move to account for backlash.

    :param x_move: The number of steps the stage will move in x.
    :param y_move: The number of steps the stage will move in y.
    :return: Dictionary with keys 'x' and 'y' where both are +/-
    200 depending on the direction the stage will move.
    """
    return {"x": (x_move / abs(x_move)) * 200, "y": (y_move / abs(y_move)) * 200}


class AccRepThing(lt.Thing):
    """A class for measureing the drift and repeatability."""

    def prep_start(self, x_move: int, y_move: int, stage: StageDep) -> None:
        """Prep the stage to move in the direction chosen.

        To avoid backlash caused by any previous movements, move the stage
        200, -400 and 200 steps where the final movement is in the same
        direction the stage will move for data collection.

        :param x_move: The number of steps the stage will move in x.
        :param y_move: The number of steps the stage will move in y.
        """
        x_factor = x_move / abs(x_move)
        y_factor = y_move / abs(y_move)
        for i in [200, -400, 200]:
            stage.move_relative(x=i * x_factor, y=i * y_factor)

    def capture_image(self, cam: CamDep) -> npt.ArrayLike:
        """Capture an image using the microscope.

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
        stage: StageDep,
        cam: CamDep,
    ) -> npt.ArrayLike:
        """Capture an image and move a given step size and capture a second image. Displacement in pixels between the two images is calculated.

        :param x_move: The step size moved in x.
        :param y_move: The step size moved in y.
        :param data: A class object for tracking data.
        :param starter: Specifies whether the first or second image is the starting position.
        :return: The image of the starting position. This is specified by starter param.
        """
        image1 = self.capture_image(cam=cam)
        stage.move_relative(x=x_move, y=y_move)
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
    def accrep_test(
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
        """
        data = AccRepTracker()
        if step_size == "small":
            number_steps = _generate_random_step_sizes([300, 410], [250, 308])
        else:
            number_steps = _generate_random_step_sizes([1500, 2500], [1500, 2500])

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
                stage=stage,
                cam=cam,
            )
            start_img2 = self.move_and_measure(
                x_move=-number_steps["x"],
                y_move=-number_steps["y"],
                data=data,
                starter=2,
                stage=stage,
                cam=cam,
            )
            _compare_start_pos(image1=start_img1, image2=start_img2, data=data)

        dataset = {
            "stage_coords": data.stage_coords,
            "pixels": data.pixels,
            "start_difs": data.start_difs,
        }

        self.last_calibration = DenumpifyingDict(dataset).model_dump()

    last_calibration = lt.ThingSetting(initial_value=None, model=dict, readonly=True)
