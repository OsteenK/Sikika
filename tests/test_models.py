"""Tests for Sikika data models."""

from sikika.models import Device, DeviceType, ScanResult


class TestDevice:
    """Tests for the Device dataclass."""

    def test_default_device(self):
        d = Device(mac="AA:BB:CC:DD:EE:FF")
        assert d.mac == "AA:BB:CC:DD:EE:FF"
        assert d.name == "Unknown"
        assert d.device_type == DeviceType.BLE
        assert d.rssi is None
        assert d.manufacturer == "Unknown"
        assert d.uuids == []

    def test_mac_prefix(self):
        d = Device(mac="AA:BB:CC:DD:EE:FF")
        assert d.mac_prefix == "AA:BB:CC"

    def test_mac_prefix_dash_format(self):
        d = Device(mac="aa-bb-cc-dd-ee-ff")
        assert d.mac_prefix == "AA:BB:CC"

    def test_display_name_with_name(self):
        d = Device(mac="AA:BB:CC:DD:EE:FF", name="My Speaker")
        assert d.display_name == "My Speaker"

    def test_display_name_unknown(self):
        d = Device(mac="AA:BB:CC:DD:EE:FF")
        assert "Unknown" in d.display_name
        assert "DD:EE:FF" in d.display_name

    def test_to_dict(self):
        d = Device(
            mac="AA:BB:CC:DD:EE:FF",
            name="Test Device",
            device_type=DeviceType.CLASSIC,
            rssi=-55,
            manufacturer="Sony Corporation",
        )
        result = d.to_dict()
        assert result["mac"] == "AA:BB:CC:DD:EE:FF"
        assert result["name"] == "Test Device"
        assert result["type"] == "Classic"
        assert result["rssi"] == -55
        assert result["manufacturer"] == "Sony Corporation"

    def test_device_types(self):
        assert DeviceType.BLE.value == "BLE"
        assert DeviceType.CLASSIC.value == "Classic"
        assert DeviceType.DUAL.value == "Dual"


class TestScanResult:
    """Tests for the ScanResult dataclass."""

    def test_empty_result(self):
        r = ScanResult()
        assert r.total_devices == 0
        assert r.ble_count == 0
        assert r.classic_count == 0
        assert r.devices == []

    def test_counts(self):
        devices = [
            Device(mac="AA:BB:CC:DD:EE:01", device_type=DeviceType.BLE),
            Device(mac="AA:BB:CC:DD:EE:02", device_type=DeviceType.BLE),
            Device(mac="AA:BB:CC:DD:EE:03", device_type=DeviceType.CLASSIC),
            Device(mac="AA:BB:CC:DD:EE:04", device_type=DeviceType.DUAL),
        ]
        r = ScanResult(devices=devices)
        assert r.total_devices == 4
        assert r.ble_count == 3  # BLE + DUAL
        assert r.classic_count == 2  # CLASSIC + DUAL

    def test_to_dict(self):
        devices = [
            Device(mac="AA:BB:CC:DD:EE:01", name="Speaker", device_type=DeviceType.BLE),
        ]
        r = ScanResult(
            devices=devices,
            scan_duration=10.5,
            scan_type="ble_only",
            start_time="2026-01-01T00:00:00+00:00",
            end_time="2026-01-01T00:00:10+00:00",
        )
        result = r.to_dict()
        assert result["total_devices"] == 1
        assert result["scan_type"] == "ble_only"
        assert result["scan_duration"] == 10.5
        assert len(result["devices"]) == 1
        assert result["devices"][0]["name"] == "Speaker"
