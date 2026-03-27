"""Rich display components for Sikika scan output."""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .models import DeviceType, ScanResult
from .utils import format_rssi, is_random_mac

console = Console()


def print_banner() -> None:
    """Print the Sikika ASCII banner."""
    banner = Text()
    banner.append("  ____  _ _    _ _         \n", style="bold cyan")
    banner.append(" / ___|(_) | _(_) | ____ _ \n", style="bold cyan")
    banner.append(" \\___ \\| | |/ / | |/ / _` |\n", style="bold cyan")
    banner.append("  ___) | |   <| |   < (_| |\n", style="bold cyan")
    banner.append(" |____/|_|_|\\_\\_|_|\\_\\__,_|\n", style="bold cyan")
    banner.append("\n Bluetooth Security Scanner", style="bold white")

    console.print(
        Panel(
            banner,
            border_style="cyan",
            padding=(0, 2),
        )
    )


def print_device_table(result: ScanResult) -> None:
    """Print a Rich table of discovered Bluetooth devices.

    Args:
        result: The scan result containing discovered devices.
    """
    if not result.devices:
        console.print(
            Panel(
                "[yellow]No Bluetooth devices discovered.[/yellow]\n"
                "[dim]Ensure Bluetooth is enabled and try increasing the scan duration.[/dim]",
                title="[bold yellow]No Devices Found[/bold yellow]",
                border_style="yellow",
            )
        )
        return

    table = Table(
        title="Discovered Bluetooth Devices",
        title_style="bold cyan",
        border_style="cyan",
        show_lines=True,
    )

    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Name", style="bold white", min_width=15)
    table.add_column("MAC Address", style="cyan", width=18)
    table.add_column("Type", width=8, justify="center")
    table.add_column("RSSI", width=22)
    table.add_column("Manufacturer", style="green", min_width=12)

    # Sort by RSSI (strongest signal first), None values last
    sorted_devices = sorted(
        result.devices,
        key=lambda d: d.rssi if d.rssi is not None else -999,
        reverse=True,
    )

    for idx, device in enumerate(sorted_devices, 1):
        # Color-code device type
        if device.device_type == DeviceType.BLE:
            type_str = "[blue]BLE[/blue]"
        elif device.device_type == DeviceType.CLASSIC:
            type_str = "[magenta]Classic[/magenta]"
        else:
            type_str = "[yellow]Dual[/yellow]"

        # Format RSSI with color
        rssi_str = _colorize_rssi(device.rssi)

        # Mark randomized MACs
        mac_str = device.mac
        if is_random_mac(device.mac):
            mac_str = f"{device.mac} [dim](rand)[/dim]"

        table.add_row(
            str(idx),
            device.display_name,
            mac_str,
            type_str,
            rssi_str,
            device.manufacturer,
        )

    console.print(table)


def print_scan_summary(result: ScanResult) -> None:
    """Print a summary panel of the scan results.

    Args:
        result: The scan result to summarize.
    """
    # Build summary text
    lines = []
    lines.append(f"[bold]Total Devices:[/bold] [cyan]{result.total_devices}[/cyan]")

    if result.ble_count > 0:
        lines.append(f"  [blue]BLE:[/blue]     {result.ble_count}")
    if result.classic_count > 0:
        lines.append(f"  [magenta]Classic:[/magenta] {result.classic_count}")

    # Count randomized MACs
    random_count = sum(1 for d in result.devices if is_random_mac(d.mac))
    if random_count > 0:
        lines.append(f"  [dim]Randomized MACs:[/dim] {random_count}")

    # Count devices with known manufacturer
    known_mfr = sum(1 for d in result.devices if d.manufacturer != "Unknown")
    lines.append(f"  [dim]Known Manufacturers:[/dim] {known_mfr}")

    lines.append("")
    lines.append(f"[bold]Scan Duration:[/bold] [cyan]{result.scan_duration:.1f}s[/cyan]")
    lines.append(f"[bold]Scan Type:[/bold]     [cyan]{result.scan_type}[/cyan]")

    if result.error:
        lines.append(f"\n[bold red]Error:[/bold red] {result.error}")

    summary_text = "\n".join(lines)

    console.print(
        Panel(
            summary_text,
            title="[bold cyan]Scan Summary[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )


def _colorize_rssi(rssi: int | None) -> str:
    """Return an RSSI string with Rich color markup based on signal strength.

    Args:
        rssi: RSSI value in dBm, or None.

    Returns:
        Rich-formatted RSSI string.
    """
    if rssi is None:
        return "[dim]N/A[/dim]"

    formatted = format_rssi(rssi)

    if rssi >= -50:
        return f"[bold green]{formatted}[/bold green]"
    elif rssi >= -60:
        return f"[green]{formatted}[/green]"
    elif rssi >= -70:
        return f"[yellow]{formatted}[/yellow]"
    elif rssi >= -80:
        return f"[red]{formatted}[/red]"
    else:
        return f"[bold red]{formatted}[/bold red]"
