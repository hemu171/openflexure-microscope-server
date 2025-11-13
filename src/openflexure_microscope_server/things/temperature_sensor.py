"""Thing for interfaceing with MCP9808 temperature sensors."""

import labthings_fastapi as lt
import board
import busio
from adafruit_mcp9808 import MCP9808


class TemperatureSensors(lt.Thing):
    """Read Adafruit MCP9808 sensors."""

    def __init__(self, addresses: list[int] | None = None) -> None:
        """Initialise temperature sensors.

        :param addresses: The i2c addresses to use, or None for
            a single sensor with the default address.
        """
        self.addresses = [int(x, 16) for x in addresses]
        self.sensors: list[MCP9808] | None = None
        self.i2c: busio.I2C | None = None

    def __enter__(self):
        """Set up hardware communications."""
        if self.sensors is not None:
            raise RuntimeError("I've already made the sensors!")
        if self.i2c is not None:
            raise RuntimeError("I've already got i2c")
        self.i2c = board.I2C()
        if self.addresses is None:
            self.sensors = [MCP9808(self.i2c)]
        else:
            self.sensors = [MCP9808(self.i2c, address=addr) for addr in self.addresses]

    def __exit__(self, *_args):
        """Exit temperature sensors safely."""
        pass

    @lt.thing_action
    def read_sensors(self, logger: lt.deps.InvocationLogger) -> list[float]:
        """Return temperature from each connected sensor."""
        temps_list = [sensor.temperature for sensor in self.sensors]
        logger.info(f"Current temperature(s): {temps_list}")
        return temps_list
