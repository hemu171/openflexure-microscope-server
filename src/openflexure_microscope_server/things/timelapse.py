"""A timelapse thing written using the extension framework."""

import hashlib
import json
import os
import queue
import shutil
import threading
import time
import zipfile
from datetime import datetime
from types import TracebackType
from typing import Any, Optional, Self

from fastapi import HTTPException
from pydantic import BaseModel

import labthings_fastapi as lt

from openflexure_microscope_server import ui
from openflexure_microscope_server.formatter import format_duration
from openflexure_microscope_server.gallery_db import (
    DirectoryViewerData,
    DZIViewerData,
    GalleryEntry,
    ImageViewerData,
    OFMGalleryDBEngine,
)
from openflexure_microscope_server.things import OFMThing, RelativeDataPath

from .autofocus import AutofocusThing
from .camera import BaseCamera

TIMELAPSE_DATA_FILENAME = "timelapse_data.json"


class TimelapseCaptureData(BaseModel):
    """Data about each captured image.

    This is stored in the JSON about the timelapse and used for reporting to the
    gallery.

    This may need to be expanded if it becomes possible for capture to take more than
    one image at a time during timelapses.
    """

    name: str
    """Name of the image"""
    time: float
    """Time the image was taken after the start of the timelapse in seconds."""


class TimelapseGalleryInfo(BaseModel):
    """Summary information for the UI about a timelapse.

    This is also the structure of the data saved to disk.
    """

    duration_set: int
    """The duration set when the timelapse started (in seconds)."""
    dt: float
    """The time between images."""
    duration: float
    """The duration of the timelapse from first to last image (in seconds)."""
    number_of_images: int
    """The number of images captured."""
    captures: list[TimelapseCaptureData]
    """The data about each capture."""
    settings: dict[str, Any]
    """Any other settings in a dictionary."""


class TimelapseGalleryDBEngine(OFMGalleryDBEngine):
    """The database engine to back gallery interactions for timelapse."""

    card_type = "Timelapse"
    gallery_info_model = TimelapseGalleryInfo

    def _list_all_items_on_file_system(self) -> list[str]:
        """List all the timelapses in this Thing's data directory.

        :return: A list of paths.
        """
        dirs = [
            self.fullpath_to_normpath(item.path)
            for item in os.scandir(self._data_dir)
            if item.is_dir()
        ]
        return [d for d in dirs if os.path.isfile(self.data_path_for(d))]

    def _hash(self, path: str) -> str:
        """Create a unique hash for a timelapse, by hashing the JSON file.

        This hashing function may update once timelapse can process files into a GIF
        or video.

        :param path: The normalised relative posixpath for the item to hash, in this
            case, the timelapse directory. This is the primary key of the GalleryEntry
            table.

        :return: A unique identifier to check if the item has changed.
        """
        data_path = self.data_path_for(path)

        hash_object = hashlib.blake2b(digest_size=8)
        with open(data_path, "rb") as f_obj:
            # Update hash object based on the scan info file and the folder
            # modified time
            hash_object.update(f_obj.read())

        return hash_object.hexdigest()

    def _create_viewer_data(self, entry: GalleryEntry) -> Optional[DirectoryViewerData]:
        """Create the viewer data for the GalleryEntryModel.

        :param entry: The GalleryEntry from the database for this item.
        """
        items: list[ImageViewerData | DZIViewerData] = [
            ImageViewerData(
                path=self._mounted_path(f"{entry.path}/{capture['name']}"),
                title=f"{format_duration(capture['time'], decimal_places=1)}",
            )
            for capture in entry.gallery_info["captures"]
        ]
        return DirectoryViewerData(items=items)

    def _download_buttons(self, entry: GalleryEntry) -> list[ui.DownloadButton]:
        """Create the download buttons for the timelapse."""
        return [
            ui.DownloadButton(
                api_call=ui.ActionDownloadCall(
                    thing=self._thing.name,
                    action="download_zip",
                    submit_data={"name": entry.path},
                ),
                button_primary=True,
                button_label="Download All",
                filename=f"{entry.path}.zip",
            ),
        ]

    def _generate_entry(
        self, path: str, gallery_added_data: Optional[dict] = None
    ) -> GalleryEntry:
        """Create a GalleryEntry for an item based on the data on disk.

        :param path: The normalised relative posixpath for the item. This is the
            primary key of the GalleryEntry table.
        :param gallery_added_data: Any data added by the gallery. This can be used to
            persist gallery added data even if item is modified on disk.

        :return: A GalleryEntry for the item.
        """
        data_path = self.data_path_for(path)
        st = os.stat(data_path)

        with open(data_path, "r", encoding="utf-8") as data_file:
            gallery_info = TimelapseGalleryInfo(**json.load(data_file)).model_dump()

        first_image = gallery_info["captures"][0]["name"]
        return GalleryEntry(
            path=path,
            hash=self._hash(path),
            created=st.st_ctime,
            modified=st.st_mtime,
            gallery_info=gallery_info,
            thumbnail_source=f"{path}/{first_image}",
            gallery_added_data={} if gallery_added_data is None else gallery_added_data,
        )

    def _delete_endpoint(self, path: str) -> str:
        """Return the endpoint for deleting an entry (relative to the base URL).

        :param path: The normalised relative posixpath for the item. This is the
            primary key of the GalleryEntry table.
        """
        return self._thing.name + "/timelapse/" + path

    def data_path_for(self, path: str) -> str:
        """Return the full datafile path for a given timelapse directory path.

        :param path: The relative path for the directory (primary key).

        :return: The timelapse datafile path.
        """
        return os.path.join(self.normpath_to_fullpath(path), TIMELAPSE_DATA_FILENAME)


class SaveQueueData(BaseModel):
    """The data to queue for saving captures."""

    buffer_id: int
    """Camera memory buffer ID."""
    save_path: RelativeDataPath
    """The path to save the image."""
    data_path: str
    """The path to save the JSON data."""
    info: TimelapseGalleryInfo
    """The data to save as a JSON."""


class Timelapse(OFMThing):
    """A thing for creating timelapses."""

    _class_settings = {"validate_properties_on_set": True}

    _cam: BaseCamera = lt.thing_slot()
    _autofocus: AutofocusThing = lt.thing_slot()

    def __init__(self, thing_server_interface: lt.ThingServerInterface) -> None:
        """Initialise the thing by creating a save queue."""
        super().__init__(thing_server_interface)

        self._save_queue: queue.Queue[Optional[SaveQueueData]] = queue.Queue()

    # Register with gallery.
    _show_data_in_gallery = True

    _gallery_db_engine: Optional[TimelapseGalleryDBEngine] = None

    @property
    def gallery_db_engine(self) -> TimelapseGalleryDBEngine:
        """The database engine."""
        if self._gallery_db_engine is None:
            raise RuntimeError(
                "Gallery engine has not been created yet. Has the LabThings server "
                "started?"
            )
        return self._gallery_db_engine

    def delete_all_gallery_items(self) -> None:
        """Delete all the timelapses on the microscope.

        Use with extreme caution.
        """
        for path in self.gallery_db_engine.get_all_paths():
            lt.raise_if_cancelled()
            self.logger.info(f"Deleting: {path}")
            fullpath = self.gallery_db_engine.normpath_to_fullpath(path)
            shutil.rmtree(fullpath)
            # Remove the database entry too
            self.gallery_db_engine.delete(path)

    def get_gallery_bulk_actions(self) -> list[ui.ActionButton]:
        """Return the bulk gallery actions for timelapse.

        Currently there are no bulk actions.
        """
        return []

    @lt.endpoint(
        "delete",
        "timelapse/{name}",
        responses={
            200: {"description": "Successfully deleted timelapse"},
            400: {"description": "An error occurred while trying to delete timelapse"},
        },
    )
    def delete_timelapse(self, name: str) -> None:
        """Delete the specified timelapse.

        This endpoint allows timelapses to be deleted from disk.

        :param name: The name of the timelapse to delete
        """
        if self.gallery_db_engine.get(name) is None:
            self.logger.warning(f"Cannot find a timelapse with name {name}")
            raise HTTPException(400, "Timelapse not found")
        fullpath = self.gallery_db_engine.normpath_to_fullpath(name)
        try:
            shutil.rmtree(fullpath)
            self.gallery_db_engine.delete(name)
        except OSError as e:
            self.logger.warning(f"Failed to delete {name}.")
            raise HTTPException(
                400, "Couldn't delete capture, check log for details"
            ) from e

    def __enter__(self) -> Self:
        """Open database engine when the Thing context manager is opened."""
        super().__enter__()

        self._gallery_db_engine = TimelapseGalleryDBEngine(self.data_dir, self)
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException],
        _exc_value: Optional[BaseException],
        _traceback: Optional[TracebackType],
    ) -> None:
        """Close database engine when the Thing context manager is closed."""
        self.gallery_db_engine.dispose()

    # Create a tab in the UI
    tab_description: ui.TabDescription = lt.property(
        default=ui.TabDescription(
            title="Timelapse", icon="timelapse", path="/timelapse"
        ),
        readonly=True,
    )

    @lt.endpoint("get", "tab_ui", responses=ui.WEBAPP_TAB_RESPONSE)
    def tab_ui(self) -> ui.SidebarTabSpec:
        """Return the UI specification for the tab in the webapp."""
        return ui.SidebarTabSpec(
            ui_elements_sidebar=ui.UIElementList(
                [
                    ui.TextBlock(
                        text=(
                            "Timelapse captures images at regular intervals. <br/><br/>"
                            "Set the total time the microscope should capture for, "
                            "and how many seconds apart to schedule each image. <br/><br/>"
                            "In the Gallery, you can view the  "
                            "individual JPEGs or download them together as a ZIP."
                        ),
                    ),
                    ui.property_control_for(
                        self,
                        "duration",
                        label="Total Capture Duration",
                        input_style="DurationHMS",
                    ),
                    ui.property_control_for(
                        self, "dt", label="Seconds Between Each Capture"
                    ),
                    ui.property_control_for(
                        self, "autofocus_enabled", label="Autofocus Before Each Capture"
                    ),
                    ui.property_control_for(
                        self, "autofocus_dz", label="Autofocus Range (steps)"
                    ),
                    ui.action_button_for(
                        self,
                        "capture_timelapse",
                        submit_label="Capture Timelapse",
                        can_terminate=True,
                        requires_confirmation=False,
                    ),
                ],
            ),
            # An empty UIElementList in ui_elements_main provides only a stream as the main view
            ui_elements_main=ui.UIElementList([]),
        )

    dt: float = lt.setting(default=2.0, ge=0.2)
    """Time interval between captures in seconds."""

    duration: int = lt.setting(default=10, ge=1)
    """Total duration of the timelapse in seconds."""

    autofocus_enabled: bool = lt.setting(default=False)
    """Set to True to autofocus prior to each image."""

    autofocus_dz: int = lt.setting(default=1000, ge=400, le=3000)
    """Z range in steps over which autofocus is performed."""

    @lt.action
    def capture_timelapse(self, name: Optional[str] = None) -> None:
        """Capture a timelapse.

        A directory will be created with all timelapse images. These will show in the
        gallery.

        :param name: The name of the timelapse. The date will be appended to the name.
            If no name is given the name "Timelapse" is used.
        """
        name = "Timelapse" if name is None else name
        name += "_" + datetime.now().strftime("%Y-%m-%d-%H%M%S")

        timelapse_dir = self.gallery_db_engine.normpath_to_fullpath(name)
        os.makedirs(timelapse_dir)

        try:
            all_captures: list[TimelapseCaptureData] = []
            # Create a new queue
            self._save_queue = queue.Queue()
            save_thread = threading.Thread(target=self._save_thread_loop)
            save_thread.start()
            self._cam.change_streaming_mode(mode="full_resolution")
            self._run_timelapse(name, all_captures)
        finally:
            # Add None to the queue to signal the timelapse is done.
            self._save_queue.put(None)
            self._cam.change_streaming_mode(mode="default")
            # Wait for the save queue to complete
            save_thread.join()
            self._completion_routine(name, all_captures)

    def _completion_routine(
        self, name: str, all_captures: list[TimelapseCaptureData]
    ) -> None:
        """Tidy up and add to gallery after the timelapse.

        This runs even if there is an error. It is run in a finally block so must
        never error!

        :param name: The name of the timelapse directory.
        :param all_captures: All captures recorded during the run.
        """
        try:
            if len(all_captures) > 0:
                # Add to gallery once complete.
                self.gallery_db_engine.add(name)
            else:
                shutil.rmtree(self.gallery_db_engine.normpath_to_fullpath(name))
        except BaseException as e:
            # As this method is called from a finally block it must not be allowed to
            # error.
            self.logger.exception(e)

    def _run_timelapse(
        self,
        name: str,
        all_captures: list[TimelapseCaptureData],
    ) -> None:
        """Run the internal main loop of the timelapse.

        :param name: The name of the timelapse directory.
        :param all_captures: An empty list to add each capture object to during the run.
        """
        # Start in 0.5 second. This gives everything time to set up, preventing
        # the first frame from being late.
        start_time = time.monotonic() + 0.5
        # Add 0.05 as the smallest dt is 0.1, but floating point rounding errors can
        # stop the last capture
        end_time = start_time + self.duration + 0.05
        next_capture = start_time

        while next_capture <= end_time:
            wait = next_capture - time.monotonic()
            # Warn and skip the image if the capture is getting behind. Allow 1/4 of dt
            # as jitter
            if wait < -self.dt / 4:
                self.logger.warning("Skipping capture as the time already passed.")
            else:
                if wait > 0:
                    lt.cancellable_sleep(wait)
                # Note the captures list will be appended to
                self._capture(name, all_captures, start_time)

            next_capture += self.dt

    def _capture(
        self,
        dir_name: str,
        all_captures: list[TimelapseCaptureData],
        start_time: float,
    ) -> None:
        """Capture a single image in the timelapse and update json data.

        :param dir_name: Directory to write to
        :param all_captures: A list of all captures already captured. When the capture
            is taken, this will be added to.
        :param start_time: The time that the timelapse started.
        """
        image_index = len(all_captures)
        # Use a posix path, RelativeDataPath handles OS specific data.
        save_name = f"image_{image_index:05d}.jpeg"
        save_path = RelativeDataPath(f"{dir_name}/{save_name}")
        save_path.set_saving_thing(self)

        if self.autofocus_enabled:
            self._autofocus.fast_autofocus(dz=self.autofocus_dz, start="centre")
        capture_time = time.monotonic() - start_time

        buffer_id = self._cam.capture_to_memory(buffer_max=8)

        all_captures.append(TimelapseCaptureData(name=save_name, time=capture_time))
        data_path = self.gallery_db_engine.data_path_for(dir_name)
        info = self._generate_gallery_info(all_captures, start_time)

        self._save_queue.put(
            SaveQueueData(
                buffer_id=buffer_id,
                save_path=save_path,
                data_path=data_path,
                info=info,
            )
        )

    def _generate_gallery_info(
        self,
        all_captures: list[TimelapseCaptureData],
        start_time: float,
    ) -> TimelapseGalleryInfo:
        """Generate a TimelapseGalleryInfo object with the current data.

        :param all_captures: A list of all captures already captured.
        :param start_time: The time that the timelapse started.
        """
        return TimelapseGalleryInfo(
            duration_set=self.duration,
            dt=self.dt,
            duration=time.monotonic() - start_time,
            number_of_images=len(all_captures),
            captures=all_captures,
            settings={
                "autofocus_dz": self.autofocus_dz,
                "autofocus_enabled": self.autofocus_enabled,
            },
        )

    def _save_thread_loop(self) -> None:
        """Loop and save all queued data. Runs in a separate thread."""
        while True:
            item = self._save_queue.get()

            if item is None:
                break

            try:
                self._cam.save_from_memory(item.save_path, item.buffer_id)
                with open(item.data_path, "w", encoding="utf-8") as file_obj:
                    file_obj.write(item.info.model_dump_json(indent=4))
            finally:
                self._save_queue.task_done()

    @lt.action(use_global_lock=False)
    def download_zip(
        self,
        name: str,
    ) -> lt.blob.Blob:
        """Return zip of the files captured in the timelapse."""
        entry = self.gallery_db_engine.get(name)
        if entry is None:
            raise lt.exceptions.InvocationError(f"Timelapse: {name} was not found.")

        directory = os.path.join(self.data_dir, name)
        zip_path = os.path.join(directory, name + ".zip")
        info = TimelapseGalleryInfo(**entry.gallery_info)
        captures = [capture.name for capture in info.captures]

        # If the zip doesn't exist, make it.
        if not os.path.isfile(zip_path):
            self.logger.info(f"Creating zip of data for {name}")
            files = [TIMELAPSE_DATA_FILENAME] + captures
            with zipfile.ZipFile(zip_path, mode="a") as zip_obj:
                for file in files:
                    fullpath = os.path.join(directory, file)
                    if os.path.isfile(fullpath):
                        zip_obj.write(os.path.join(directory, file), arcname=file)
                    else:
                        self.logger.warning(f"File {file} not found")
            self.logger.info("Zip created")
        else:
            self.logger.info(f"Zip of data for {name} already exists")

        return lt.blob.Blob.from_file(zip_path, media_type="application/zip")
