"""Thing for interfaceing with MCP9808 temperature sensors."""

import json
import time
from types import TracebackType
from typing import Optional, Type

import board
import busio
from adafruit_mcp9808 import MCP9808

import labthings_fastapi as lt

from .stage_creep_test import file_manager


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
    def read_sensors(self, measure_cpu: bool) -> tuple[list[float], float]:
        """Return temperature from each connected sensor.

        :param measure_cpu: If true, the CPU temperature is saved. Otherwise, CPU temperature is saved as 0.
        :return: Temperatures measured from external sensors and optionally the CPU temperature.
        """
        temps_list = [sensor.temperature for sensor in self.sensors]
        cpu_temp = 0
        if measure_cpu:
            cpu_temp = self.get_cpu_temp()
        self.logger.info(f"Current temperature(s): {temps_list}")
        return temps_list, cpu_temp

    def get_cpu_temp(self) -> float:
        """Return the CPU temperature from a Raspberry Pi."""
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp = float(f.read()) / 1000  # convert millidegree to degree
        self.logger.info(f"CPU Temperature: {temp}")
        return temp

    @lt.action
    def monitor_temperature(self, duration: int, interval: int) -> None:
        """Monitor and save temperature readings over a given duration at a regular interval.

        This uses external MCP9808 sensors and the CPU temperature from a Raspberry Pi.

        :param duration: Time in minutes that the temperature is monitored.
        :param interval: Time in seconds between temperature readings.
        """
        save_path = file_manager(
            path="/var/openflexure/temp_monitoring", test_name="tempMonitor"
        )
        temp_list = []
        cpu_temps = []
        timestamps = []
        t_end = time.time() + (60 * duration)
        while time.time() < t_end:
            measurement = self.read_sensors(measure_cpu=True)
            temp_list.append(measurement[0])
            cpu_temps.append(measurement[1])
            timestamps.append(time.time())
            time.sleep(interval)

        temp_data = {}
        temp_data["temperatures"] = temp_list
        temp_data["cpu_temps"] = cpu_temps
        temp_data["timestamps"] = timestamps
        temp_data["duration"] = duration
        temp_data["interval"] = interval

        with open(f"{save_path}/TempMonitorData.json", "w", encoding="utf-8") as f:
            json.dump(temp_data, f, ensure_ascii=False, indent=4)
