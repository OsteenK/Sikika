"""Data models for Sikika Bluetooth scan results."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DeviceType(Enum):
    """Type of Bluetooth device discovered."""

    BLE = "BLE"
    CLASSIC = "Classic"
    DUAL = "Dual"


@dataclass
class Device:
    """A discovered Bluetooth device."""

    mac: str
    name: str = "Unknown"
    device_type: DeviceType = DeviceType.BLE
    rssi: Optional[int] = None
    manufacturer: str = "Unknown"
    uuids: list[str] = field(default_factory=list)
    raw_data: dict = field(default_factory=dict)

    @property
    def mac_prefix(self) -> str:
        """Return the first 3 octets of the MAC address (OUI prefix)."""
        parts = self.mac.upper().replace("-", ":").split(":")
        if len(parts) >= 3:
            return ":".join(parts[:3])
        return self.mac.upper()

    @property
    def display_name(self) -> str:
        """Return the device name or 'Unknown' with MAC suffix for display."""
        if self.name and self.name != "Unknown":
            return self.name
        return f"Unknown ({self.mac[-8:]})"

    def to_dict(self) -> dict:
        """Serialize device to a dictionary."""
        return {
            "mac": self.mac,
            "name": self.name,
            "type": self.device_type.value,
            "rssi": self.rssi,
            "manufacturer": self.manufacturer,
            "uuids": self.uuids,
        }


@dataclass
class ScanResult:
    """Result of a Bluetooth scan session."""

    devices: list[Device] = field(default_factory=list)
    scan_duration: float = 0.0
    scan_type: str = "all"
    start_time: str = ""
    end_time: str = ""
    adapter: str = ""
    error: Optional[str] = None

    @property
    def total_devices(self) -> int:
        """Total number of discovered devices."""
        return len(self.devices)

    @property
    def ble_count(self) -> int:
        """Number of BLE devices."""
        return sum(1 for d in self.devices if d.device_type in (DeviceType.BLE, DeviceType.DUAL))

    @property
    def classic_count(self) -> int:
        """Number of Classic Bluetooth devices."""
        return sum(1 for d in self.devices if d.device_type in (DeviceType.CLASSIC, DeviceType.DUAL))

    def to_dict(self) -> dict:
        """Serialize scan result to a dictionary."""
        return {
            "scan_type": self.scan_type,
            "scan_duration": self.scan_duration,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "adapter": self.adapter,
            "total_devices": self.total_devices,
            "ble_count": self.ble_count,
            "classic_count": self.classic_count,
            "devices": [d.to_dict() for d in self.devices],
        }
