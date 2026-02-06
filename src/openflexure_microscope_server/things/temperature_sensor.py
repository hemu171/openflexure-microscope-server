"""Thing for interfaceing with MCP9808 temperature sensors."""

from types import TracebackType
from typing import Optional, Type

import board
import busio
from adafruit_mcp9808 import MCP9808

import labthings_fastapi as lt


class TemperatureSensors(lt.Thing):
    """Read Adafruit MCP9808 sensors."""

    def __init__(
        self,
        thing_server_interface: lt.ThingServerInterface,
        addresses: list[int] | None = None,
    ) -> None:
        """Initialise temperature sensors.

        :param addresses: The i2c addresses to use, or None for
            a single sensor with the default address.
        """
        super().__init__(thing_server_interface)
        self.addresses = [int(x, 16) for x in addresses]
        self.sensors: list[MCP9808] | None = None
        self.i2c: busio.I2C | None = None

    def __enter__(self) -> None:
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

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        """Exit temperature sensors safely."""
        pass

    @lt.action
    def read_sensors(self) -> list[float]:
        """Return temperature from each connected sensor."""
        temps_list = [sensor.temperature for sensor in self.sensors]
        self.logger.info(f"Current temperature(s): {temps_list}")
        return temps_list
