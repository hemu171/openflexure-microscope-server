"""Module for measuring the flatness of the CSM calibration over a given range of motion."""

import json

import numpy as np
from typing_extensions import Literal

import labthings_fastapi as lt
from camera_stage_mapping.exceptions import MappingError

from .autofocus import AutofocusThing
from .camera import BaseCamera
from .camera_stage_mapping import CameraStageMapper
from .stage import BaseStage
from .stage_creep_test import _gather_scope_data, file_manager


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


class CSMFlatTracker:
    """Class for tracking data collection."""

    def __init__(
        self,
        csm_x: list[list[float]] | None = None,
        csm_y: list[list[float]] | None = None,
        x_averages: list[float] | None = None,
        y_averages: list[float] | None = None,
        temp_x: list[float] | None = None,
        temp_y: list[float] | None = None,
        stage_pos: list[list[float]] | None = None,
    ) -> None:
        """Initialise necessary variables for tracking."""
        self.csm_x = csm_x if csm_x is not None else []
        self.csm_y = csm_y if csm_y is not None else []
        self.x_averages = x_averages if x_averages is not None else []
        self.y_averages = y_averages if y_averages is not None else []
        self.temp_x = temp_x if temp_x is not None else [0, 0, 0]
        self.temp_y = temp_y if temp_y is not None else [0, 0, 0]
        self.stage_pos = stage_pos if stage_pos is not None else []

    def reset_temp_lists(self) -> None:
        """Set all indices of temp lists back to 0."""
        self.temp_x = [0, 0, 0]
        self.temp_y = [0, 0, 0]

    def save_averages(self) -> None:
        """Calculate and save averages."""
        self.x_averages.append(float(np.average(self.temp_x)))
        self.y_averages.append(float(np.average(self.temp_y)))

    def save_temp_to_data(self) -> None:
        """Save temporary data array into the raw data."""
        self.csm_x.append(self.temp_x)
        self.csm_y.append(self.temp_y)


class CsmFlatThing(lt.Thing):
    """A Thing for measuring the CSM at multiple positions."""

    _autofocus: AutofocusThing = lt.thing_slot()
    _cam: BaseCamera = lt.thing_slot()
    _csm: CameraStageMapper = lt.thing_slot()
    _stage: BaseStage = lt.thing_slot()

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise flatness test."""
        super().__init__(thing_server_interface)

    def generate_spiral(self, rom: int, xy_steps: int) -> tuple[list[int], list[int]]:
        """Generate list of spiral positions.

        :param xy_steps: Number of steps between points in the spiral path.
        :param rom: Total distance in one axis and direction the spiral path extends to.
        :return: Spiral path coordinates and starting position of the test.
        """
        start_pos = self._stage.get_xyz_position()
        n_shells = int(rom / xy_steps)
        spiral_path = construct_grid(
            [start_pos[0], start_pos[1]],
            step_sizes=[xy_steps, xy_steps],
            n_steps=[n_shells, 0],
            style="spiral",
        )
        flat_spiral = [item for sublist in spiral_path for item in sublist]
        return flat_spiral, start_pos

    def prep_position(self, position: list[int], path: str) -> None:
        """Move, autofocus and capture an image at new spiral position.

        :param position: Stage coordinate in pre-defined spiral path.
        :param path: Filepath where images are being saved.
        """
        self.logger.info(f"Moving to position {position}")
        self._stage.move_absolute(x=position[0], y=position[1])
        self._autofocus.looping_autofocus()
        self._cam.capture_and_save(
            jpeg_path=f"{path}/img_{position[0]}_{position[1]}.jpeg"
        )  # Image saved at each spiral position, named with spiral coords

    def csm_check_and_save(
        self, position: list[int], path: str, data: CSMFlatTracker, index: int
    ) -> None:
        """Measure camera to stage mapping and save data to array and JSON file.

        :param position: Stage coordinate in pre-defined spiral path.
        :param path: Filepath where the JSON file is being saved.
        :param data: CSMFlatTracker object for tracking all useful data.
        :return: Image to stage displacement in X and Y.
        """
        self.logger.info("Measuring CSM in new position.")
        try:
            csm_data = self._csm.calibrate_xy()
        except (MappingError, ValueError):
            self.logger.info("Calibration failed. Attempting CSM calibration again.")
            try:
                csm_data = self._csm.calibrate_xy()
            except (MappingError, ValueError):
                self.logger.info(
                    "Calibration failed. Saving null results and moving on."
                )
                csm_data = {
                    "status": "failed",
                    "failures": 2,
                    "camera_stage_mapping_calibration": {
                        "image_to_stage_displacement": [[0, 0], [0, 0]]
                    },
                }
        finally:
            with open(
                f"{path}/csmData_{position[0]}_{position[1]}.json",
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(csm_data, f, ensure_ascii=False, indent=4)
            data.temp_x[index] = csm_data["camera_stage_mapping_calibration"][
                "image_to_stage_displacement"
            ][1][0]

            data.temp_y[index] = csm_data["camera_stage_mapping_calibration"][
                "image_to_stage_displacement"
            ][0][1]

    @lt.action
    def csm_flatness_check(self, xy_steps: int, rom: int, note: str) -> None:
        """Measure CSM in multiple positions over the full range of motion.

        A spiral path is defined, an image is captured and saved, CSM is measured and then the stage moves to the next position.

        :param xy_steps: Number of steps between points in the spiral path.
        :param rom: Total distance in one axis and direction the spiral path extends to.
        """
        self.logger.info(f"Measuring the flatness of CSM over {rom}.")
        data = CSMFlatTracker()

        csm_flat_path = "/var/openflexure/csmFlat_test"

        path = file_manager(path=csm_flat_path, test_name="csmFlatTest")

        _gather_scope_data(note=note, filepath=path)

        flat_spiral, start_pos = self.generate_spiral(rom=rom, xy_steps=xy_steps)

        self.logger.info(f"Testing CSM at {len(flat_spiral)} positions.")

        for coords in flat_spiral:
            self.prep_position(position=coords, path=path)
            data.stage_pos.append(coords)
            for index in range(3):
                self.csm_check_and_save(
                    position=coords, path=path, data=data, index=index
                )

            data.save_temp_to_data()
            data.save_averages()
            data.reset_temp_lists()

        self.logger.info("Returning to starting position")
        self._stage.move_absolute(x=start_pos[0], y=start_pos[1], z=start_pos[2])

        data_dict = {
            "stage_coords": data.stage_pos,
            "csm_x": data.csm_x,
            "csm_y": data.csm_y,
            "x_averages": data.x_averages,
            "y_averages": data.y_averages,
            "ROM": rom,
            "xy_steps": xy_steps,
        }

        with open(f"{path}/flatData.json", "w", encoding="utf-8") as f:
            json.dump(data_dict, f, ensure_ascii=False, indent=4)

        self.logger.info("Flatness test complete.")
