"""ActuatorDriver interface and simulation, serial (ESP32/Arduino), and Modbus TCP implementations."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ActuatorAck:
    """Acknowledgement returned by an ejector driver after triggering a reject pulse."""

    ok: bool
    latency_ms: float
    detail: str = ""


class ActuatorDriver(ABC):
    """Hardware-agnostic reject actuator interface."""

    @abstractmethod
    def reject(self, part_id: int) -> ActuatorAck:
        """Send a reject command for part_id and wait for acknowledgement."""

    @abstractmethod
    def heartbeat(self) -> bool:
        """Verify actuator controller link health."""

    def close(self) -> None:
        """Release any hardware transport resources."""


class SimActuatorDriver(ActuatorDriver):
    """In-memory simulated ejector for offline testing and demos."""

    def __init__(self, should_ack: bool = True, alive: bool = True) -> None:
        self.should_ack = should_ack
        self.alive = alive
        self.rejected_parts: list[int] = []

    def reject(self, part_id: int) -> ActuatorAck:
        self.rejected_parts.append(part_id)
        return ActuatorAck(
            ok=self.should_ack,
            latency_ms=1.5,
            detail="sim ACK" if self.should_ack else "sim missing ACK",
        )

    def heartbeat(self) -> bool:
        return self.alive


class SerialActuatorDriver(ActuatorDriver):
    """UART serial reject driver communicating with Arduino / ESP32 servo firmware."""

    def __init__(self, port: str, baudrate: int = 115200, timeout_s: float = 0.5) -> None:
        import serial  # type: ignore

        self._ser = serial.Serial(port=port, baudrate=baudrate, timeout=timeout_s)

    def reject(self, part_id: int) -> ActuatorAck:
        t0 = time.monotonic()
        self._ser.write(f"REJ:{part_id}\n".encode("ascii"))
        reply = self._ser.readline().decode("ascii", errors="ignore").strip()
        latency = (time.monotonic() - t0) * 1000.0
        expected = f"ACK:{part_id}"
        return ActuatorAck(ok=(reply == expected), latency_ms=latency, detail=reply or "serial timeout")

    def heartbeat(self) -> bool:
        self._ser.write(b"PING\n")
        return self._ser.readline().decode("ascii", errors="ignore").strip() == "PONG"

    def close(self) -> None:
        if self._ser.is_open:
            self._ser.close()


class ModbusActuatorDriver(ActuatorDriver):
    """Modbus TCP coil pulse driver for OpenPLC / Factory I/O conveyor simulation."""

    def __init__(self, host: str = "127.0.0.1", port: int = 502, coil_address: int = 0, pulse_ms: int = 120) -> None:
        self.host = host
        self.port = port
        self.coil_address = coil_address
        self.pulse_ms = pulse_ms
        self._client = None

    def _get_client(self):
        if self._client is None:
            from pymodbus.client import ModbusTcpClient  # type: ignore

            self._client = ModbusTcpClient(host=self.host, port=self.port)
        if not self._client.connected:
            self._client.connect()
        return self._client

    def reject(self, part_id: int) -> ActuatorAck:
        t0 = time.monotonic()
        client = self._get_client()
        wr_on = client.write_coil(self.coil_address, True)
        time.sleep(self.pulse_ms / 1000.0)
        wr_off = client.write_coil(self.coil_address, False)
        latency = (time.monotonic() - t0) * 1000.0
        ok = (not wr_on.isError()) and (not wr_off.isError())
        return ActuatorAck(ok=ok, latency_ms=latency, detail=f"coil {self.coil_address} pulsed for part {part_id}")

    def heartbeat(self) -> bool:
        client = self._get_client()
        return bool(client.connected)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
