"""Use micat.usafcal to label the current field of view with the estimate groups and elements, and estimate the physical pixel size."""

import numpy as np
import cv2
from PIL import Image
import os
from fastapi.responses import FileResponse
from fastapi import HTTPException

import micat

import labthings_fastapi as lt
from labthings_fastapi.thing import Thing
from labthings_fastapi.dependencies.thing import direct_thing_client_dependency
from labthings_fastapi.decorators import thing_action, fastapi_endpoint
from .camera import CameraDependency as CamDep
from labthings_fastapi.types.numpy import DenumpifyingDict
from openflexure_microscope_server.things.autofocus import AutofocusThing
from openflexure_microscope_server.things.camera_stage_mapping import CameraStageMapper

CSMDep = direct_thing_client_dependency(CameraStageMapper, "/camera_stage_mapping/")
AutofocusDep = direct_thing_client_dependency(AutofocusThing, "/autofocus/")


class MicatThing(Thing):
    """The Thing to run the capturing and micat analysis."""

    @thing_action
    def run_micat(
        self,
        cam: CamDep,
        group: int,
        element: int,
    ) -> dict:
        """Run the ufasfcal micat function on the current field of view."""
        if isinstance(group, str):
            group = int(group)
        if isinstance(element, str):
            element = int(element)
        img = np.array(Image.open(cam.grab_jpeg().open()))
        micat.usafcal.export_preview(img, "logs/preview_micat.png", group, element)

        results = micat.usafcal.analyse_image(
            img, g=group, e=element, smallest=True, verbose=True
        )

        keys = [
            "field_of_view",
            "field_of_view_uncert",
            "um_per_px",
            "um_per_px_uncert",
            "fov_pixels",
        ]
        logged_results = {x: results[x] for x in keys}

        micat.usafcal.export_results(results, os.path.join("logs", "micat"))
        cv2.imwrite(os.path.join("logs", "micat_img.jpeg"), results["image"])

        self.last_micat = DenumpifyingDict(logged_results).model_dump()

        return DenumpifyingDict(logged_results).model_dump()

    @thing_action
    def generate_preview(
        self,
        cam: CamDep,
        group: int,
        element: int,
    ) -> None:
        """Produce a preview of how the current FOV would be labelled, based on the groups and elements seen."""
        if isinstance(group, str):
            group = int(group)
        if isinstance(element, str):
            element = int(element)
        img = np.array(Image.open(cam.grab_jpeg().open()))
        micat.usafcal.export_preview(img, "logs/preview_micat.png", group, element)

    @fastapi_endpoint(
        "get",
        "get_latest_preview.png",
        responses={
            200: {
                "description": "A preview-quality stitched image",
                "content": {"image/png": {}},
            },
            404: {"description": "File not found"},
        },
    )
    def get_latest_preview(
        self,
    ) -> FileResponse:
        """Retrieve the latest preview image."""
        path = "logs/preview_micat.png"
        if not os.path.isfile(path):
            raise HTTPException(404, "File not found")
        return FileResponse(path)

    _last_micat: dict = {}

    @lt.thing_setting
    def last_micat(self) -> dict:
        """Get the results of the most recent micat test."""
        return self._last_micat

    @last_micat.setter
    def last_micat(self, value: dict) -> None:
        """Set last_micat to the dictionary containing updated results."""
        self._last_micat = value
