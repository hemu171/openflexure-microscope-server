"""Generate configuration files for using different microscope modes."""

import argparse
from pathlib import Path

import yaml

HEADING = {
    "manual": "# Configuration for the manual OpenFlexure Microscope with webcam optics.",
    "full": "# Configuration for the OpenFlexure Microscope Server.",
    "full-hq": (
        "# Configuration for the OpenFlexure Microscope Server with a Raspberry Pi "
        "HQ Camera."
    ),
    "simulation": "# Simulation configuration for development.",
}

SIMULATION_BLURB = (
    "# A similar file sits in /var/openflexure/settings on the actual microscope."
)

BASE_BLURB = "# This specifies the base configuration file used."

BASE_CONFIG_FILE = {
    "manual": "openflexure_microscope_server::ofm_config_manual.json",
    "full": "openflexure_microscope_server::ofm_config_full.json",
    "full-hq": "openflexure_microscope_server::ofm_config_full.json",
    "simulation": "openflexure_microscope_server::ofm_config_simulation.json",
}

PATCHING_BLURB = """
# Optionally add a patch to configure the microscope using the key "patch" and a patch
# in the style of JSON Merge Patch (See RFC 7396). This patch file is processed by the
# config-patching library.
#
# RFC 7396: https://www.rfc-editor.org/info/rfc7396/
# config-patching: https://gitlab.com/openflexure/config-patching
""".strip()  # Strip excess leading and trailing whitespace from multiline string.


PATCHES = {
    "manual": None,
    "full": None,
    "full-hq": {
        "things": {
            "camera": "openflexure_microscope_server.things.camera.picamera:PiCameraHQ",
        },
    },
    "simulation": None,
}


def gen_parser() -> argparse.ArgumentParser:
    """Generate a CLI parser for generating configuration files."""
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "configuration",
        choices=["manual", "full", "full-hq", "simulation"],
        help="Configuration of the system",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Output configuration file",
    )

    return parser


def generate_main(argv: list[str] | None = None) -> None:
    """Generate a configuration file from CLI.

    This is the main function run by ``ofm-generate-config``.

    :param argv: The CLI args if passing directly. If None then argparse will read
        ``sys.argv``.
    """
    parser = gen_parser()
    args = parser.parse_args(argv)

    config_type = args.configuration

    config_file = HEADING[config_type] + "\n\n"
    if config_type == "simulation":
        config_file += SIMULATION_BLURB + "\n\n"
    config_file += BASE_BLURB + "\n"
    config_file += f'base_config_file: "{BASE_CONFIG_FILE[config_type]}"\n\n'
    config_file += PATCHING_BLURB + "\n"

    if PATCHES[config_type] is not None:
        patch = {"patch": PATCHES[config_type]}
        config_file += yaml.dump(patch)

    with args.output.open("w", encoding="utf-8") as f_obj:
        f_obj.write(config_file)
