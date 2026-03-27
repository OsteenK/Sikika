"""Sikika CLI — Typer entry point."""

from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .consent import confirm_authorization
from .display import print_banner, print_device_table, print_scan_summary
from .scanner import SCAN_PROFILES, run_scan

app = typer.Typer(
    name="sikika",
    help="Bluetooth security scanner — discover nearby devices.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def version_callback(value: bool) -> None:
    if value:
        console.print(f"Sikika v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-V",
        help="Show version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
) -> None:
    """Sikika — Bluetooth Security Scanner."""


@app.command()
def scan(
    duration: int = typer.Option(
        10, "-d", "--duration", help="Scan duration in seconds"
    ),
    profile: str = typer.Option(
        "standard", "-P", "--profile", help="Scan profile: quick, standard, thorough"
    ),
    ble_only: bool = typer.Option(
        False, "--ble-only", help="Scan for BLE devices only"
    ),
    classic_only: bool = typer.Option(
        False, "--classic-only", help="Scan for Classic Bluetooth devices only"
    ),
    deep: bool = typer.Option(
        False, "--deep", help="Deep scan with service enumeration (Phase 2)"
    ),
    accept_responsibility: bool = typer.Option(
        False,
        "--accept-responsibility",
        help="Accept legal responsibility without interactive prompt (for automation)",
    ),
) -> None:
    """Discover nearby Bluetooth and BLE devices."""
    print_banner()

    # Deep scan placeholder
    if deep:
        console.print(
            "\n[bold yellow]Deep scan (service enumeration & vulnerability detection) "
            "is coming in Phase 2.[/bold yellow]\n"
            "[dim]For now, use the standard scan to discover devices.[/dim]\n"
        )
        raise typer.Exit()

    # Consent gate
    if not confirm_authorization("bluetooth_scan", accept_responsibility):
        raise typer.Exit(1)

    # Determine scan mode
    if ble_only and classic_only:
        console.print("[red]Cannot use --ble-only and --classic-only together.[/red]")
        raise typer.Exit(1)

    if ble_only:
        do_ble = True
        do_classic = False
    elif classic_only:
        do_ble = False
        do_classic = True
    else:
        # Use profile defaults
        do_ble = True
        do_classic = True

    # Override duration if it differs from the profile default
    use_profile = profile if not (ble_only or classic_only) else None

    console.print(f"[dim]Scanning for Bluetooth devices ({duration}s)...[/dim]\n")

    result = run_scan(
        duration=float(duration),
        ble=do_ble,
        classic=do_classic,
        profile=use_profile,
    )

    # Display results
    console.print()
    print_device_table(result)
    console.print()
    print_scan_summary(result)


@app.command()
def profiles() -> None:
    """List available scan profiles."""
    table = Table(
        title="Scan Profiles",
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
    )

    table.add_column("Profile", style="bold green")
    table.add_column("Description")
    table.add_column("Duration", style="cyan", justify="right")
    table.add_column("BLE", justify="center")
    table.add_column("Classic", justify="center")

    for name, cfg in SCAN_PROFILES.items():
        ble_str = "[green]Yes[/green]" if cfg["ble"] else "[dim]No[/dim]"
        classic_str = "[green]Yes[/green]" if cfg["classic"] else "[dim]No[/dim]"
        table.add_row(
            name,
            cfg["description"],
            f"{cfg['duration']}s",
            ble_str,
            classic_str,
        )

    console.print(table)


if __name__ == "__main__":
    app()
