"""Module for measuring the flatness of the CSM calibration over a given range of motion."""

import json
import os

from typing_extensions import Literal

import labthings_fastapi as lt

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper
from .stage import BaseStage


def construct_grid(
    initial: list[int],
    step_sizes: list[int],
    n_steps: list[int],
    style: Literal["raster", "snake", "spiral"] = "raster",
) -> list[list[int]]:
    """Generate a spiral coordinate pattern."""
    arr = []  # 2D array of coordinates

    if style == "spiral":
        # deal with the centre image immediately
        coord = initial
        arr.append([initial])
        # for spiral, n_steps is the number of shells, and so only requires n_steps[0]
        for i in range(2, n_steps[0] + 1):
            arr.append([])  # Append new shell holder
            side_length = (2 * i) - 1

            # Iteratively generate the next location to append

            # Start coordinate of the shell
            # We create a copy of coord so that the new value of coord doesn't depend on itself
            # Otherwise we create a generator, not a tuple, which makes type checking angry
            last_coordinate = coord
            coord = (
                last_coordinate[0] + [-1, 1][0] * step_sizes[0],
                last_coordinate[1] + [-1, 1][1] * step_sizes[1],
            )
            for direction in ([1, 0], [0, -1], [-1, 0], [0, 1]):
                for _ in range(side_length - 1):
                    last_coordinate = coord
                    coord = (
                        last_coordinate[0] + direction[0] * step_sizes[0],
                        last_coordinate[1] + direction[1] * step_sizes[1],
                    )
                    arr[i - 1].append(list(coord))

    # If raster or snake
    else:
        for i in range(n_steps[0]):  # x axis
            arr.append([])
            for j in range(n_steps[1]):  # y axis
                # Create a coordinate tuple
                coord = (
                    initial[0] + [i, j][0] * step_sizes[0],
                    initial[1] + [i, j][1] * step_sizes[1],
                )
                # Append coordinate array to position grid
                arr[i].append(coord)

        # Style modifiers
        if style == "snake":
            # For each line (row) in the coordinate array
            for i, line in enumerate(arr):
                # If it's an odd row
                if i % 2 != 0:
                    # Reverse the list of coordinates
                    line.reverse()

    return arr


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
        os.makedirs(f"{path}/csmFlatTest_0")
        index = 0
    else:
        folder_nums = []
        for folder_name in os.listdir(path):
            folder_nums.append(int(folder_name.split("_")[1]))
        index = max(folder_nums) + 1
        os.makedirs(f"{path}/csmFlatTest_{index}")

    return index


class CSMFlatTracker:
    """Class for tracking data collection."""

    def __init__(
        self,
        csm_x: list[float] | None = None,
        csm_y: list[float] | None = None,
        stage_pos: list[list[float]] | None = None,
    ) -> None:
        """Initialise necessary variables for tracking."""
        self.csm_x = csm_x if csm_x is not None else []
        self.csm_y = csm_y if csm_y is not None else []
        self.stage_pos = stage_pos if stage_pos is not None else []


class CsmFlatThing(lt.Thing):
    """A Thing for measuring the CSM at multiple positions."""

    _autofocus: AutofocusThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()
    _csm: CameraStageMapper = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise flatness test."""
        super().__init__(thing_server_interface)

    @lt.action
    def csm_flatness_check(self, xy_steps: int, rom: int) -> None:
        """Measure CSM in multiple positions over the full range of motion.

        A spiral path is defined, an image is captured and saved, CSM is measured and then the stage moves to the next position.
        """
        self.logger.info(f"Measuring the flatness of CSM over {rom}.")
        data = CSMFlatTracker()

        csm_flat_path = "/var/openflexure/csmFlat_test"

        index = file_manager(path=csm_flat_path)

        data_path = f"{csm_flat_path}/csmFlatTest_{index}/csmFlatTest{index}"

        start_pos = self._stage.get_xyz_position()
        n_shells = int(rom / xy_steps)
        spiral_path = construct_grid(
            [start_pos[0], start_pos[1]],
            step_sizes=[xy_steps, xy_steps],
            n_steps=[n_shells, 0],
            style="spiral",
        )
        flat_spiral = [item for sublist in spiral_path for item in sublist]
        for coords in flat_spiral:
            self.logger.info(f"Moving to position {coords}")
            self._stage.move_absolute(x=coords[0], y=coords[1])
            self._autofocus.looping_autofocus()
            self._cam.capture_and_save(
                jpeg_path=f"{data_path}_{coords[0]}_{coords[1]}.jpeg"
            )  # Image saved at each spiral position, named with spiral coords
            self.logger.info("Measuring CSM in new position.")
            csm_data = self._csm.calibrate_xy()
            with open(
                f"{data_path}_csmData_{coords[0]}_{coords[1]}.json",
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(csm_data, f, ensure_ascii=False, indent=4)
            data.csm_x.append(
                csm_data["camera_stage_mapping_calibration"][
                    "image_to_stage_displacement"
                ][1][0]
            )
            data.csm_y.append(
                csm_data["camera_stage_mapping_calibration"][
                    "image_to_stage_displacement"
                ][0][1]
            )
            data.stage_pos.append([coords[0], coords[1]])

        data_dict = {
            "stage_coords": data.stage_pos,
            "csm_x": data.csm_x,
            "csm_y": data.csm_y,
            "ROM": rom,
            "xy_steps": xy_steps,
        }

        with open(f"{data_path}_flat.json", "w", encoding="utf-8") as f:
            json.dump(data_dict, f, ensure_ascii=False, indent=4)

        self.logger.info("Flatness test complete.")
