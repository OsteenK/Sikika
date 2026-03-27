# Sikika

**Bluetooth Security Scanner** — discover nearby Bluetooth and BLE devices, identify manufacturers, and assess security posture.

*Sikika* means "be heard" or "be detected" in Swahili.

## Installation

```bash
git clone git@github.com:OsteenK/Sikika.git
cd Sikika
pip install -e .
```

### System Requirements

- Python >= 3.10
- Linux with BlueZ (for Classic BT scanning via `bluetoothctl`/`hcitool`)
- Bluetooth adapter (built-in or USB dongle)

## Usage

```bash
# Discover all nearby BT + BLE devices (10s scan)
sikika scan

# BLE devices only
sikika scan --ble-only

# Classic Bluetooth only
sikika scan --classic-only

# Custom scan duration
sikika scan --duration 20

# Use a specific profile
sikika scan --profile thorough

# Skip interactive consent prompt (for automation)
sikika scan --accept-responsibility

# List available scan profiles
sikika profiles

# Show version
sikika --version
```

## Scan Profiles

| Profile   | Duration | BLE | Classic | Description                        |
|-----------|----------|-----|---------|------------------------------------|
| quick     | 5s       | Yes | No      | BLE only, fast scan                |
| standard  | 10s      | Yes | Yes     | BLE + Classic, balanced            |
| thorough  | 20s      | Yes | Yes     | Extended scan, more devices found  |

## Roadmap

| Phase | Feature           | Status  |
|-------|-------------------|---------|
| 1     | Device Discovery  | Current |
| 2     | Service Enumeration | Planned |
| 3     | Vulnerability Detection | Planned |
| 4     | Remediation Advice | Planned |
| 5     | Continuous Monitoring | Planned |

## Legal Disclaimer

Sikika is intended **ONLY** for authorized security testing. Unauthorized Bluetooth scanning is illegal under:

- **Kenya** — Computer Misuse and Cybercrimes Act 2018, Data Protection Act 2019
- **USA** — Computer Fraud and Abuse Act (CFAA)
- **EU** — Directive 2013/40/EU
- **UK** — Computer Misuse Act 1990

You are solely responsible for ensuring you have proper authorization before scanning any devices.

## License

MIT
