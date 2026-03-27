"""Bluetooth device discovery — BLE (via bleak) and Classic (via subprocess)."""

import asyncio
import re
import shutil
import subprocess
from datetime import datetime, timezone
from typing import Optional

from .models import Device, DeviceType, ScanResult
from .utils import lookup_manufacturer

# ---------------------------------------------------------------------------
# Scan Profiles
# ---------------------------------------------------------------------------

SCAN_PROFILES: dict[str, dict] = {
    "quick": {
        "description": "BLE only, 5-second scan",
        "ble": True,
        "classic": False,
        "duration": 5,
    },
    "standard": {
        "description": "BLE + Classic Bluetooth, 10-second scan",
        "ble": True,
        "classic": True,
        "duration": 10,
    },
    "thorough": {
        "description": "BLE + Classic, 20-second extended scan",
        "ble": True,
        "classic": True,
        "duration": 20,
    },
}


# ---------------------------------------------------------------------------
# BLE scanning (bleak)
# ---------------------------------------------------------------------------

async def _scan_ble(duration: float) -> list[Device]:
    """Scan for BLE devices using the bleak library.

    Args:
        duration: Scan duration in seconds.

    Returns:
        List of discovered BLE devices.
    """
    try:
        from bleak import BleakScanner
    except ImportError:
        return []

    devices: list[Device] = []

    try:
        discovered = await BleakScanner.discover(timeout=duration, return_adv=True)
    except Exception:
        return []

    for bd, adv_data in discovered.values():
        rssi = adv_data.rssi if adv_data.rssi else None
        name = bd.name or adv_data.local_name or "Unknown"
        mac = bd.address.upper()

        uuids = []
        if adv_data.service_uuids:
            uuids = list(adv_data.service_uuids)

        manufacturer = lookup_manufacturer(mac)

        # Try to get manufacturer from advertisement data if OUI lookup fails
        if manufacturer == "Unknown" and adv_data.manufacturer_data:
            # manufacturer_data keys are company IDs — we could map these too
            # For now, just note that manufacturer data exists
            pass

        device = Device(
            mac=mac,
            name=name,
            device_type=DeviceType.BLE,
            rssi=rssi,
            manufacturer=manufacturer,
            uuids=uuids,
            raw_data={
                "service_uuids": uuids,
                "tx_power": adv_data.tx_power,
                "platform_data": str(bd.details) if bd.details else "",
            },
        )
        devices.append(device)

    return devices


def scan_ble(duration: float = 10.0) -> list[Device]:
    """Synchronous wrapper for BLE scanning.

    Args:
        duration: Scan duration in seconds.

    Returns:
        List of discovered BLE devices.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # If we're already in an async context, create a new thread
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, _scan_ble(duration))
            return future.result()
    else:
        return asyncio.run(_scan_ble(duration))


# ---------------------------------------------------------------------------
# Classic Bluetooth scanning (subprocess)
# ---------------------------------------------------------------------------

def _parse_bluetoothctl_devices(output: str) -> list[dict[str, str]]:
    """Parse output of 'bluetoothctl devices' command.

    Expected format: "Device AA:BB:CC:DD:EE:FF DeviceName"

    Args:
        output: Raw stdout from bluetoothctl.

    Returns:
        List of dicts with 'mac' and 'name' keys.
    """
    devices = []
    pattern = re.compile(r"^Device\s+([0-9A-Fa-f:]{17})\s+(.+)$")
    for line in output.strip().splitlines():
        match = pattern.match(line.strip())
        if match:
            devices.append({
                "mac": match.group(1).upper(),
                "name": match.group(2).strip(),
            })
    return devices


def _parse_hcitool_scan(output: str) -> list[dict[str, str]]:
    """Parse output of 'hcitool scan' command.

    Expected format lines: "\\tAA:BB:CC:DD:EE:FF\\tDeviceName"

    Args:
        output: Raw stdout from hcitool.

    Returns:
        List of dicts with 'mac' and 'name' keys.
    """
    devices = []
    pattern = re.compile(r"^\s*([0-9A-Fa-f:]{17})\s+(.+)$")
    for line in output.strip().splitlines():
        match = pattern.match(line.strip())
        if match:
            devices.append({
                "mac": match.group(1).upper(),
                "name": match.group(2).strip(),
            })
    return devices


def _get_rssi_for_device(mac: str) -> Optional[int]:
    """Attempt to get RSSI for a Classic BT device using hcitool.

    Args:
        mac: Device MAC address.

    Returns:
        RSSI value in dBm, or None if unavailable.
    """
    if not shutil.which("hcitool"):
        return None

    try:
        result = subprocess.run(
            ["hcitool", "rssi", mac],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            # Output like: "RSSI return value: -45"
            match = re.search(r"(-?\d+)", result.stdout)
            if match:
                return int(match.group(1))
    except (subprocess.TimeoutExpired, OSError):
        pass

    return None


def scan_classic(duration: float = 10.0) -> list[Device]:
    """Scan for Classic Bluetooth devices using system tools.

    Tries bluetoothctl first (modern), falls back to hcitool scan.

    Args:
        duration: Approximate scan duration in seconds.

    Returns:
        List of discovered Classic BT devices.
    """
    devices: list[Device] = []
    seen_macs: set[str] = set()

    # Strategy 1: Use bluetoothctl to initiate a scan and list devices
    if shutil.which("bluetoothctl"):
        try:
            # Start a scan for the given duration, then list what was found
            # bluetoothctl scan on runs in background; we do a timed approach
            scan_proc = subprocess.run(
                ["bluetoothctl", "--timeout", str(int(duration)), "scan", "on"],
                capture_output=True,
                text=True,
                timeout=int(duration) + 5,
            )
        except (subprocess.TimeoutExpired, OSError):
            pass

        try:
            result = subprocess.run(
                ["bluetoothctl", "devices"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                parsed = _parse_bluetoothctl_devices(result.stdout)
                for entry in parsed:
                    mac = entry["mac"]
                    if mac not in seen_macs:
                        seen_macs.add(mac)
                        manufacturer = lookup_manufacturer(mac)
                        device = Device(
                            mac=mac,
                            name=entry["name"],
                            device_type=DeviceType.CLASSIC,
                            rssi=None,
                            manufacturer=manufacturer,
                        )
                        devices.append(device)
        except (subprocess.TimeoutExpired, OSError):
            pass

    # Strategy 2: Fall back to hcitool scan (older but widely available)
    if not devices and shutil.which("hcitool"):
        try:
            result = subprocess.run(
                ["hcitool", "scan", "--flush"],
                capture_output=True,
                text=True,
                timeout=int(duration) + 10,
            )
            if result.returncode == 0:
                parsed = _parse_hcitool_scan(result.stdout)
                for entry in parsed:
                    mac = entry["mac"]
                    if mac not in seen_macs:
                        seen_macs.add(mac)
                        manufacturer = lookup_manufacturer(mac)
                        rssi = _get_rssi_for_device(mac)
                        device = Device(
                            mac=mac,
                            name=entry["name"],
                            device_type=DeviceType.CLASSIC,
                            rssi=rssi,
                            manufacturer=manufacturer,
                        )
                        devices.append(device)
        except (subprocess.TimeoutExpired, OSError):
            pass

    return devices


# ---------------------------------------------------------------------------
# Combined scan entry point
# ---------------------------------------------------------------------------

def run_scan(
    duration: float = 10.0,
    ble: bool = True,
    classic: bool = True,
    profile: Optional[str] = None,
) -> ScanResult:
    """Run a Bluetooth device discovery scan.

    Args:
        duration: Scan duration in seconds.
        ble: Whether to scan for BLE devices.
        classic: Whether to scan for Classic BT devices.
        profile: Optional profile name to use (overrides ble/classic/duration).

    Returns:
        ScanResult containing all discovered devices.
    """
    # Apply profile settings if specified
    if profile and profile in SCAN_PROFILES:
        p = SCAN_PROFILES[profile]
        duration = p["duration"]
        ble = p["ble"]
        classic = p["classic"]

    start = datetime.now(timezone.utc)
    all_devices: list[Device] = []
    seen_macs: set[str] = set()

    # Determine scan type label
    if ble and classic:
        scan_type = "all"
    elif ble:
        scan_type = "ble_only"
    else:
        scan_type = "classic_only"

    # Run BLE scan
    if ble:
        ble_devices = scan_ble(duration)
        for d in ble_devices:
            if d.mac not in seen_macs:
                seen_macs.add(d.mac)
                all_devices.append(d)

    # Run Classic BT scan
    if classic:
        classic_devices = scan_classic(duration)
        for d in classic_devices:
            if d.mac in seen_macs:
                # Device seen in both BLE and Classic — mark as Dual
                for existing in all_devices:
                    if existing.mac == d.mac:
                        existing.device_type = DeviceType.DUAL
                        # Keep the better name
                        if existing.name == "Unknown" and d.name != "Unknown":
                            existing.name = d.name
                        # Keep the RSSI if we didn't have one
                        if existing.rssi is None and d.rssi is not None:
                            existing.rssi = d.rssi
                        break
            else:
                seen_macs.add(d.mac)
                all_devices.append(d)

    end = datetime.now(timezone.utc)
    elapsed = (end - start).total_seconds()

    return ScanResult(
        devices=all_devices,
        scan_duration=elapsed,
        scan_type=scan_type,
        start_time=start.isoformat(),
        end_time=end.isoformat(),
        adapter="default",
    )
