"""Provide functionality for automatically recentring the Stage."""

import numpy as np
import logging

import labthings_fastapi as lt

from .stage import StageDependency as StageDep
from openflexure_microscope_server.things.autofocus import AutofocusThing
from openflexure_microscope_server.things.camera_stage_mapping import CameraStageMapper

CSMDep = lt.deps.direct_thing_client_dependency(
    CameraStageMapper, "/camera_stage_mapping/"
)
AutofocusDep = lt.deps.direct_thing_client_dependency(AutofocusThing, "/autofocus/")


class RecentringFailedError(RuntimeError):
    """Exception called when attempting to recentre the stage fails."""


class RecentringThing(lt.Thing):
    """A Thing for recentring the stage by monitoring parasitic z motion of the stage.

    As the stage moves over a sphere-cap there is parasitic motion in z during xy
    movement. The highest z position is the centre of motion.
    """

    @lt.thing_action
    def recentre(
        self,
        autofocus: AutofocusDep,
        stage: StageDep,
        max_steps: int = 15,
        lateral_distance: int = 5000,
    ) -> None:
        """Recentre the stage, based on the focal plane.

        Autofocuses at multiple points around the sample to
        find the overall maximum (or minimum) height, which
        corresponds to the centre of the stage. This exploits the
        fact that the OpenFlexure stage moves in an arc, i.e. its
        height will vary with X and Y. The point where the variation
        of Z with X and Y motion is smallest is the centre of its
        XY travel. This routine moves in X and Y, monitoring the
        Z value of the focal plane, and attempts to find the point
        where Z does not vary with X and Y, which is where it stops.
        It will set the motor position to (0,0,0) at the estimated
        peak.

        max_steps: The maximum number of moves in x or y before
        aborting due to a poorly positioned stage or hard to focus
        sample

        lateral_distance: The xy distance between areas to check.
        Below 3000 becomes less reliable, as focus shouldn't shift
        much between these sites, making the procedure more sensitive
        to noise or a failed autofocus.
        """
        # A list of all the positions we've focused
        focused_pos = [[], []]

        for direction in [0, 1]:
            focused_pos[direction], turning_coordinate, peak_height = (
                self.recentre_axis(
                    direction, stage, lateral_distance, autofocus, max_steps
                )
            )
            centre_estimate = list(stage.position.values())
            centre_estimate[direction] = turning_coordinate
            centre_estimate[2] = peak_height
            stage.move_absolute(
                x=centre_estimate[0], y=centre_estimate[1], z=centre_estimate[2]
            )
        logging.info(focused_pos[0])
        logging.info(focused_pos[1])
        logging.info(f"Centre of ROM is at {centre_estimate}")

        # Set the central position to (0,0,0)
        stage.set_zero_position()

    def recentre_axis(
        self,
        axis: int,
        stage: StageDep,
        lateral_distance: int,
        autofocus: AutofocusDep,
        max_steps: int,
    ) -> tuple[list, int, int]:
        """Move along the given axis, until the turning point has been crossed and confidently mapped."""
        # Start off with the current position, and moving in the positive direction
        autofocus.looping_autofocus(dz=1000)
        starting_pos = [
            v.item() if hasattr(v, "item") else v for v in stage.position.values()
        ]
        focused_list = [starting_pos.copy()]

        move_direction = +1
        step_count = 1

        quad_fit_func = None

        while True:
            if move_direction > 0:
                starting_point = max(points[axis] for points in focused_list)
            else:
                starting_point = min(points[axis] for points in focused_list)

            # Next location is an extra move in the direction we want
            destination = starting_pos
            destination[axis] = starting_point + move_direction * lateral_distance
            if quad_fit_func is not None:
                destination[2] = quad_fit_func(destination[axis])

            stage.move_absolute(
                x=int(destination[0]), y=int(destination[1]), z=destination[2]
            )
            autofocus.looping_autofocus(dz=1000)
            focused_list.append([int(v) for v in stage.position.values()])

            step_count += 1

            if step_count >= 3:
                all_lateral_positions = [int(x[axis]) for x in focused_list]
                turning_point, peak_height, quad_fit_func = self.find_turning_point(
                    focused_list, axis
                )
                lo = min(all_lateral_positions)
                hi = max(all_lateral_positions)

                if (
                    turning_point > lo + lateral_distance
                    and turning_point < hi - lateral_distance
                ):
                    return focused_list, turning_point, peak_height

                if turning_point < np.mean(all_lateral_positions):
                    move_direction = -1
                elif turning_point >= np.mean(all_lateral_positions):
                    move_direction = 1

            if step_count == max_steps:
                raise RecentringFailedError(
                    "Couldn't find a suitable position. Roughly centre the stage and check your sample is suitable for autofocus"
                )

    def find_turning_point(
        self, focused_list: list[list], axis: int
    ) -> tuple[int, int, np.ndarray]:
        """Find the turning point of the given coordinates, assuming a quadratic fit."""
        all_heights = [x[2] for x in focused_list]
        direction_index = [x[axis] for x in focused_list]

        sorted_all_heights = [
            x for y, x in sorted(zip(direction_index, all_heights, strict=False))
        ]

        sorted_lateral = sorted(direction_index)
        quad_fit = np.polyfit(sorted_lateral, sorted_all_heights, 2)
        quad_fit_func = np.poly1d(quad_fit)

        turning = quad_fit_func.deriv()

        turning_loc = -turning[0] / (turning[1])

        return int(turning_loc), int(quad_fit_func(turning_loc)), quad_fit_func
