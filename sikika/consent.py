"""Legal disclaimer, consent gate, and audit logging for Sikika."""

import os
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

console = Console()

DISCLAIMER = """[bold red]⚠  LEGAL DISCLAIMER  ⚠[/bold red]

Sikika is a Bluetooth security scanner intended [bold]ONLY[/bold] for:
  - Devices and networks you own
  - Devices and networks you have [bold]explicit written authorization[/bold] to test

[bold yellow]Unauthorized Bluetooth scanning/enumeration is illegal under:[/bold yellow]

  [cyan]Kenya[/cyan]  — Computer Misuse and Cybercrimes Act 2018
            Sections 14 (Unauthorized access), 15 (Access with intent
            to commit offence), 16 (Unauthorized interference)
            Penalty: Up to KES 5,000,000 fine and/or 3 years imprisonment

  [cyan]Kenya[/cyan]  — Data Protection Act 2019
            Collecting device identifiers (MAC addresses, device names)
            constitutes processing of personal data under the Act.

  [cyan]USA[/cyan]    — Computer Fraud and Abuse Act (CFAA), 18 U.S.C. § 1030
  [cyan]EU[/cyan]     — Directive 2013/40/EU on attacks against information systems
  [cyan]UK[/cyan]     — Computer Misuse Act 1990

[bold]You are solely responsible for ensuring you have proper authorization
before scanning any Bluetooth devices in your vicinity.[/bold]"""

CONSENT_DIR = Path.home() / ".sikika"
CONSENT_LOG = CONSENT_DIR / "consent.log"


def _ensure_consent_dir() -> None:
    """Create the ~/.sikika directory if it doesn't exist."""
    CONSENT_DIR.mkdir(parents=True, exist_ok=True)


def log_consent(action: str, accepted: bool, automated: bool = False) -> None:
    """Log a consent event to the audit log.

    Args:
        action: Description of the action being consented to.
        accepted: Whether consent was given.
        automated: Whether consent was given via CLI flag (non-interactive).
    """
    _ensure_consent_dir()
    timestamp = datetime.now(timezone.utc).isoformat()
    mode = "automated" if automated else "interactive"
    status = "ACCEPTED" if accepted else "DECLINED"
    user = os.getenv("USER", "unknown")
    entry = f"[{timestamp}] {status} ({mode}) action={action} user={user}\n"
    with open(CONSENT_LOG, "a") as f:
        f.write(entry)


def confirm_authorization(
    action: str = "bluetooth_scan",
    accept_responsibility: bool = False,
) -> bool:
    """Show legal disclaimer and require explicit consent.

    Args:
        action: Description of the scan action for audit logging.
        accept_responsibility: If True, skip interactive prompt (for automation).

    Returns:
        True if user consents, False otherwise.
    """
    if accept_responsibility:
        log_consent(action, accepted=True, automated=True)
        console.print(
            "[dim]--accept-responsibility flag set. Consent logged.[/dim]\n"
        )
        return True

    console.print()
    console.print(
        Panel(
            DISCLAIMER,
            title="[bold red]SIKIKA[/bold red]",
            border_style="red",
            padding=(1, 2),
        )
    )
    console.print()
    console.print(f"  Action: [bold cyan]{action}[/bold cyan]")
    console.print()

    try:
        response = console.input(
            '  Type [bold yellow]I CONFIRM[/bold yellow] to accept responsibility and proceed: '
        )
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Scan cancelled.[/dim]")
        log_consent(action, accepted=False)
        return False

    if response.strip() == "I CONFIRM":
        log_consent(action, accepted=True)
        console.print("[green]  Consent recorded. Proceeding...[/green]\n")
        return True
    else:
        console.print("[red]  Consent not given. Scan aborted.[/red]")
        log_consent(action, accepted=False)
        return False
