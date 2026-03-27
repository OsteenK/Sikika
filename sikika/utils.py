"""Utility functions — OUI lookup, helpers."""

import json
from pathlib import Path
from typing import Optional

# Path to the bundled OUI data file
_OUI_DATA_PATH = Path(__file__).parent.parent / "data" / "oui_bt.json"

# Cached OUI table (loaded on first use)
_oui_table: Optional[dict[str, str]] = None


def _load_oui_table() -> dict[str, str]:
    """Load the Bluetooth OUI lookup table from data/oui_bt.json.

    Returns:
        Dict mapping MAC prefix (e.g. "AA:BB:CC") to manufacturer name.
    """
    global _oui_table
    if _oui_table is not None:
        return _oui_table

    try:
        with open(_OUI_DATA_PATH) as f:
            _oui_table = json.load(f)
    except (OSError, json.JSONDecodeError):
        _oui_table = {}

    return _oui_table


def lookup_manufacturer(mac: str) -> str:
    """Look up the manufacturer for a given MAC address using OUI prefix.

    Args:
        mac: MAC address in "AA:BB:CC:DD:EE:FF" or "AA-BB-CC-DD-EE-FF" format.

    Returns:
        Manufacturer name, or "Unknown" if not found.
    """
    table = _load_oui_table()
    normalized = mac.upper().replace("-", ":")
    parts = normalized.split(":")

    if len(parts) >= 3:
        prefix = ":".join(parts[:3])
        return table.get(prefix, "Unknown")

    return "Unknown"


def format_rssi(rssi: Optional[int]) -> str:
    """Format RSSI value with signal strength indicator.

    Args:
        rssi: RSSI value in dBm, or None.

    Returns:
        Formatted string like "-45 dBm (Good)" or "N/A".
    """
    if rssi is None:
        return "N/A"

    if rssi >= -50:
        quality = "Excellent"
    elif rssi >= -60:
        quality = "Good"
    elif rssi >= -70:
        quality = "Fair"
    elif rssi >= -80:
        quality = "Weak"
    else:
        quality = "Very Weak"

    return f"{rssi} dBm ({quality})"


def format_mac(mac: str) -> str:
    """Normalize a MAC address to uppercase colon-separated format.

    Args:
        mac: MAC address in any common format.

    Returns:
        Normalized MAC address like "AA:BB:CC:DD:EE:FF".
    """
    return mac.upper().replace("-", ":")


def is_random_mac(mac: str) -> bool:
    """Check if a MAC address is a randomized (locally administered) address.

    A locally administered MAC has the second-least-significant bit of the
    first octet set to 1. Many BLE devices use randomized MACs for privacy.

    Args:
        mac: MAC address string.

    Returns:
        True if the MAC appears to be locally administered / randomized.
    """
    normalized = mac.upper().replace("-", ":").split(":")
    if not normalized:
        return False

    try:
        first_octet = int(normalized[0], 16)
        return bool(first_octet & 0x02)
    except (ValueError, IndexError):
        return False
