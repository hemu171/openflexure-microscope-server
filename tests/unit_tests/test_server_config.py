"""Test server booting and shut down."""

import os
from argparse import Namespace
from pathlib import Path

import pytest

from labthings_fastapi.server.config_model import ThingServerConfig

# Import as ofm server to attempt to minimise confusion with server as a var in other
# functions and also FastAPI `Server`.
from openflexure_microscope_server import server as ofm_server
from openflexure_microscope_server.generate_config import generate_main
from openflexure_microscope_server.server import OFMApplicationData

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_CONF_DIR = os.path.join(THIS_DIR, "assets", "configs")
REPO_ROOT = os.path.dirname(os.path.dirname(THIS_DIR))

# Base configuration files:
FULL_CONFIG = os.path.join(
    REPO_ROOT, "src", "openflexure_microscope_server", "ofm_config_full.json"
)
SIM_CONFIG = os.path.join(REPO_ROOT, "config_simulation.yml")
MANUAL_CONFIG = os.path.join(
    REPO_ROOT, "src", "openflexure_microscope_server", "ofm_config_manual.json"
)

# Patch style config files (simulation is in the root dir for dev use, others are test
# assets to check generate creates the expected result.)
FULL_PATCH_CONFIG = os.path.join(TEST_CONF_DIR, "config_full.yml")
FULL_HQ_PATCH_CONFIG = os.path.join(TEST_CONF_DIR, "config_full_hq.yml")
SIM_PATCH_CONFIG = os.path.join(REPO_ROOT, "config_simulation.yml")
MANUAL_PATCH_CONFIG = os.path.join(TEST_CONF_DIR, "config_manual.yml")


def test_customise_server(mocker):
    """Check that all server customisation stages are called."""
    mock_server = mocker.Mock()
    # Mock everything to be called in customisation, partly setup may not be complete,
    # but also to limit excess coverage reporting.
    mocked_add_static = mocker.patch.object(ofm_server, "add_static_files")
    mocked_v2_endpoints = mocker.patch.object(ofm_server, "add_v2_endpoints")
    mocked_retrieve_log = mocker.patch.object(ofm_server, "retrieve_log")
    mocked_retrieve_log_file = mocker.patch.object(ofm_server, "retrieve_log_from_file")

    mock_server.api_prefix = "/api/v3/"
    mock_app = mock_server.app
    # The wrapper returned for app.get so we can see what functions are decorated.
    wrapper = mock_app.get.return_value

    application_data = OFMApplicationData(
        log_folder="mock_log_folder", data_folder="mock_data_folder"
    )
    # Finally we can run it!
    ofm_server.customise_server(mock_server, application_data)

    # Check each internal customisation function is called
    assert mocked_add_static.call_count == 1
    assert mocked_v2_endpoints.call_count == 1
    # Check app.get adds two routes
    assert mock_app.get.call_count == 2
    assert wrapper.call_count == 2

    # Check the routes and functions are as expected.
    added_routes = [call.args[0] for call in mock_app.get.call_args_list]
    assert "/api/v3/log/" in added_routes
    assert "/api/v3/logfile/" in added_routes
    wrapped_functions = [call.args[0] for call in wrapper.call_args_list]
    assert mocked_retrieve_log in wrapped_functions
    assert mocked_retrieve_log_file


def test_full_config_from_args_json():
    """Check that _full_config_from_args errors if json config is supplied."""
    msg = "OpenFlexure Microscope Server must have a configuration file specified."
    args = Namespace(
        config=None,
        json='{"things":{"example": "labthings_fastapi.example_things:MyThing"}}',
    )
    with pytest.raises(RuntimeError, match=msg):
        ofm_server._full_config_from_args(args)


@pytest.fixture
def mock_picamera(mocker):
    """Mock picamera library so LabThings can create its model."""
    mocker.patch.dict(
        "sys.modules",
        {
            "picamera2": mocker.MagicMock(),
            "picamera2.encoders": mocker.Mock(),
            "picamera2.outputs": mocker.Mock(),
        },
    )


@pytest.mark.parametrize(
    ("config", "patch_style_config", "log_dir", "data_dir"),
    [
        (
            FULL_CONFIG,
            FULL_PATCH_CONFIG,
            "/var/openflexure/logs/",
            "/var/openflexure/data/",
        ),
        (SIM_CONFIG, SIM_PATCH_CONFIG, "./openflexure/logs/", "./openflexure/data/"),
        (
            MANUAL_CONFIG,
            MANUAL_PATCH_CONFIG,
            "./openflexure/logs/",
            "./openflexure/data/",
        ),
    ],
)
@pytest.mark.usefixtures("mock_picamera")
def test_full_config_from_args(config, patch_style_config, log_dir, data_dir):
    """Check that _full_config_from_args returns as expected if json is supplied.

    Check with both the original files and the patch style files.
    """
    # Load with the base config definition
    args = Namespace(config=config, json=None)
    lt_conf = ofm_server._full_config_from_args(args)

    # Load with the patch style config definition
    args_patch_style = Namespace(config=patch_style_config, json=None)
    lt_conf_patch_style = ofm_server._full_config_from_args(args_patch_style)

    # Check they are the same
    assert lt_conf == lt_conf_patch_style

    # If json is supplied OFM config is default. As the json is passed dircectly to
    # The Pydantic Mocel in LabThings. No custom data allowed.
    assert isinstance(lt_conf, ThingServerConfig)
    # Check the configuration validates
    application_config = OFMApplicationData(**lt_conf.application_config)
    # And has the correct values
    assert application_config.log_folder == log_dir
    assert application_config.data_folder == data_dir


@pytest.mark.parametrize(
    ("config_name", "expected_result"),
    [
        ("full", FULL_PATCH_CONFIG),
        ("full-hq", FULL_HQ_PATCH_CONFIG),
        ("simulation", SIM_PATCH_CONFIG),
        ("manual", MANUAL_PATCH_CONFIG),
    ],
)
def test_generate_config(tmp_path, config_name, expected_result):
    """Check that running generate_config creates the expected file."""
    output_file = tmp_path / f"{config_name}.yaml"

    generate_main([config_name, "-o", str(output_file)])

    assert output_file.exists()
    assert output_file.read_bytes() == Path(expected_result).read_bytes()


@pytest.mark.usefixtures("mock_picamera")
def test_hq_patch():
    """Check that HQ creates the expected patched configuration."""
    # Load the HQ config into a dictionary
    args_hq = Namespace(config=FULL_HQ_PATCH_CONFIG, json=None)
    lt_conf_hq_dict = ofm_server._full_config_from_args(args_hq).model_dump()

    # Load the normal full server config into a dictionary
    args_full = Namespace(config=FULL_CONFIG, json=None)
    lt_conf_full_dict = ofm_server._full_config_from_args(args_full).model_dump()

    # The dictionaries are not the same
    assert lt_conf_hq_dict != lt_conf_full_dict
    # Pop out the camera classes
    hq_camera_class = lt_conf_hq_dict["things"]["camera"].pop("cls")
    full_camera_class = lt_conf_full_dict["things"]["camera"].pop("cls")
    # The dictionaries now they are the same
    assert lt_conf_hq_dict == lt_conf_full_dict

    # Check the classes are PiCameraV2 and PiCameraHQ
    v2_cls = "<class 'openflexure_microscope_server.things.camera.picamera.PiCameraV2'>"
    hq_cls = "<class 'openflexure_microscope_server.things.camera.picamera.PiCameraHQ'>"
    assert str(hq_camera_class) == hq_cls
    assert str(full_camera_class) == v2_cls
