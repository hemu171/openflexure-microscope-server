"""A package responsible for, setup, booting, and shutting down the server."""

from __future__ import annotations

from typing import Optional, Callable, Any
from functools import wraps
from copy import copy
import logging
from argparse import Namespace
import time

import labthings_fastapi as lt
import uvicorn
from uvicorn.main import Server

from openflexure_microscope_server.utilities import load_patched_config
from .serve_static_files import add_static_files
from .legacy_api import add_v2_endpoints
from ..logging import configure_logging, retrieve_log, retrieve_log_from_file

LOGGER = logging.getLogger(__name__)


def set_shutdown_function(shutdown_function: Callable[[], None]) -> None:
    """Ensure a function is called before the shutdown.

    This monkey patches the Uvicorn Server's handle_exit. This is needed because
    the uvicorn ``lifecycle`` events and FastAPI ``shutdown`` events only fire once
    background tasks have completed.

    Without this the system exits cleanly only if no client is receiving a
    StreamingResponse. This patch is used to stop the async generators that
    send streaming responses.

    :param shutdown_function: A callable with no arguments or outputs. This
        should stop any async generators that may be sending to streaming responses.
    """
    original_handler = Server.handle_exit

    @wraps(Server.handle_exit)
    def handle_exit(*args: Any, **kwargs: Any) -> None:
        shutdown_function()
        # Add slight delay to ensure MJPEG generator is stopped before exit is sent
        # to camera thing
        time.sleep(0.2)
        original_handler(*args, **kwargs)

    Server.handle_exit = handle_exit


def customise_server(
    server: lt.ThingServer, log_folder: str, scans_folder: Optional[str]
) -> None:
    """Customise the server with additional endpoints, etc."""
    configure_logging(log_folder)
    add_v2_endpoints(server)
    add_static_files(server.app, scans_folder)

    # Add an endpoint to get the logs - (directly calling the FastAPI decorator)
    server.app.get("/log/")(retrieve_log)
    server.app.get("/logfile/")(retrieve_log_from_file)


def _get_scans_dir(config: dict) -> Optional[str]:
    """Read the config and return the scans directory.

    Return is None if there is no /smart_scan/ thing loaded.
    """
    if "/smart_scan/" in config["things"]:
        try:
            return config["things"]["/smart_scan/"]["kwargs"]["scans_folder"]
        except KeyError as e:
            msg = "Configuration error: smart scan should have scans_folder kwarg set"
            raise RuntimeError(msg) from e
    return None


def serve_from_cli(argv: Optional[list[str]] = None) -> None:
    """Start the server from the command line."""
    args = lt.cli.parse_args(argv)

    log_config = copy(uvicorn.config.LOGGING_CONFIG)
    log_config["loggers"]["uvicorn"]["propagate"] = True
    log_config["loggers"]["uvicorn.access"]["propagate"] = True

    # Create server and config vars before trying to configure so they are defined
    # if fallback is needed before they are set.
    config = None
    server = None
    try:
        config = _full_config_from_args(args)
        log_folder = config.get("log_folder", "./openflexure/logs")
        scans_folder = _get_scans_dir(config)
        server = lt.cli.server_from_config(config)
        customise_server(server, log_folder, scans_folder)

        def shutdown_call() -> None:
            try:
                # Kill any mjpeg streams so that StreamingResponses close.
                server.things["/camera/"].kill_mjpeg_streams()
            except BaseException as e:
                # Catch anything and log as it is essential that this
                # function cannot raise an unhandled exception or Uvicorn
                # will never get a shutdown signal.
                LOGGER.error(e, exc_info=True)

        # Monkey patch uvicorn's exit handling to stop the MJPEG Streams
        # before waiting for background tasks to complete.
        set_shutdown_function(shutdown_call)

        uvicorn.run(
            server.app,
            host=args.host,
            port=args.port,
            log_config=log_config,
            timeout_graceful_shutdown=2,
        )

    except BaseException as e:
        if args.fallback:
            # Allow printing to the terminal for fallback errors so they are not
            # presented in the fallback logs.
            print(f"Error: {e}")  # noqa: T201
            fallback_server = "labthings_fastapi.server.fallback:app"
            print(f"Starting fallback server {fallback_server}.")  # noqa: T201
            app = lt.cli.object_reference_to_object(fallback_server)
            app.labthings_config = config
            app.labthings_server = server
            app.labthings_error = e
            uvicorn.run(
                app,
                host=args.host,
                port=args.port,
                log_config=log_config,
            )
        else:
            raise e


def _full_config_from_args(args: Namespace) -> dict:
    """Load configuration from LabThings args allowing patching.

    This provides similar functionarlity to lt.cli.config_from_args except allows the
    configuration file to specify a base config, and optionally patches.
    """
    # If no config file specified let LabThings handle it.
    if not args.config:
        return lt.cli.config_from_args(args)

    return load_patched_config(args.config)
