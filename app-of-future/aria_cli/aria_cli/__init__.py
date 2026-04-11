"""ARIA CLI - Command Line Interface for ARIA Phone Agent"""

import click
import sys
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint
from rich.tree import Tree
from rich.progress import Progress, SpinnerColumn, TextColumn
import requests

from aria_client import AriaClient, AriaConnectionError, Contact, Call, Message

console = Console()


def get_client() -> AriaClient:
    """Get ARIA client instance"""
    return AriaClient()


def print_status(status: dict):
    """Print formatted status"""
    agent_enabled = status.get("agent_enabled", False)
    mode = status.get("mode", "UNKNOWN")
    stats = status.get("stats", {})

    color = "green" if agent_enabled else "red"
    status_text = f"[{color}]{'ON' if agent_enabled else 'OFF'}[/{color}]"

    panel = Panel(
        f"[bold]Agent Status:[/bold] {status_text}\n"
        f"[bold]Mode:[/bold] {mode}\n"
        f"[bold]Calls:[/bold] {stats.get('calls_total', 0)} | "
        f"[bold]Messages:[/bold] {stats.get('messages_total', 0)} | "
        f"[bold]Contacts:[/bold] {stats.get('contacts_total', 0)}\n"
        f"[bold]Blocked:[/bold] {stats.get('blocked_calls', 0)} calls, "
        f"{stats.get('blocked_messages', 0)} messages",
        title="ARIA Status",
        border_style="blue",
    )
    console.print(panel)


def print_contacts_table(contacts: list):
    """Print contacts in a table"""
    table = Table(title="Contacts", show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=4)
    table.add_column("Name", style="green")
    table.add_column("Phone", style="yellow")
    table.add_column("Category", style="blue")
    table.add_column("Notes", style="white")

    for contact in contacts:
        table.add_row(
            str(contact.id),
            contact.name,
            contact.phone,
            contact.category,
            contact.notes[:30] if contact.notes else "-",
        )
    console.print(table)


def print_calls_table(calls: list):
    """Print calls in a table"""
    table = Table(title="Recent Calls", show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=4)
    table.add_column("Caller", style="green")
    table.add_column("Name", style="yellow")
    table.add_column("Status", style="blue")
    table.add_column("Summary", style="white")

    for call in calls:
        status = call.status
        if call.blocked:
            status = "[red]BLOCKED[/red]"
        elif call.emergency:
            status = "[yellow]EMERGENCY[/yellow]"

        table.add_row(
            str(call.id),
            call.caller_number,
            call.caller_name or "-",
            status,
            call.ai_summary[:40] if call.ai_summary else "-",
        )
    console.print(table)


def print_messages_table(messages: list):
    """Print messages in a table"""
    table = Table(title="Recent Messages", show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=4)
    table.add_column("From", style="green")
    table.add_column("Name", style="yellow")
    table.add_column("Message", style="white")
    table.add_column("Reply", style="blue")
    table.add_column("Class", style="magenta")

    for msg in messages:
        classification = msg.classification
        if msg.blocked:
            classification = "[red]BLOCKED[/red]"
        elif msg.emergency:
            classification = "[yellow]URGENT[/yellow]"

        table.add_row(
            str(msg.id),
            msg.sender_number,
            msg.sender_name or "-",
            msg.body[:30] + "..." if len(msg.body) > 30 else msg.body,
            msg.ai_reply[:20] if msg.ai_reply else "-",
            classification,
        )
    console.print(table)


@click.group()
@click.option("--url", default="http://localhost:5000", help="ARIA server URL")
@click.pass_context
def cli(ctx, url):
    """ARIA CLI - Control your ARIA Phone Agent"""
    ctx.ensure_object(dict)
    ctx.obj["client"] = AriaClient(base_url=url)


@cli.command()
@click.pass_context
def status(ctx):
    """Show agent status"""
    try:
        client: AriaClient = ctx.obj["client"]
        if not client.health_check():
            console.print("[red]Error: Cannot connect to ARIA server[/red]")
            console.print(f"Make sure ARIA is running at {client.base_url}")
            sys.exit(1)

        status_data = client.get_status()
        print_status(status_data)

        ai = status_data.get("ai", {})
        console.print(f"\n[bold]AI Provider:[/bold] {ai.get('provider', 'unknown')}")
        console.print(
            f"[bold]AI Reachable:[/bold] {'[green]Yes[/green]' if ai.get('reachable') else '[red]No[/red]'}"
        )

    except AriaConnectionError:
        console.print("[red]Error: Cannot connect to ARIA server[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("action", type=click.Choice(["on", "off", "toggle"]))
@click.pass_context
def toggle(ctx, action):
    """Toggle agent on/off"""
    try:
        client: AriaClient = ctx.obj["client"]

        if action == "on":
            result = client.toggle_agent(True)
        elif action == "off":
            result = client.toggle_agent(False)
        else:
            current = client.get_status()
            result = client.toggle_agent(not current.get("agent_enabled", False))

        enabled = result.get("agent_enabled", False)
        color = "green" if enabled else "red"
        console.print(f"[{color}]ARIA is now {'ON' if enabled else 'OFF'}[/{color}]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command("list-contacts")
@click.option("--limit", default=50, help="Number of contacts to show")
@click.pass_context
def list_contacts(ctx, limit):
    """List all contacts"""
    try:
        client: AriaClient = ctx.obj["client"]
        contacts = client.get_contacts()

        if not contacts:
            console.print("[yellow]No contacts found[/yellow]")
            return

        console.print(f"\n[bold]Total Contacts:[/bold] {len(contacts)}\n")
        print_contacts_table(contacts)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("name")
@click.argument("phone")
@click.option("--category", default="known", help="Contact category")
@click.option("--notes", default="", help="Contact notes")
@click.pass_context
def add_contact(ctx, name, phone, category, notes):
    """Add a new contact (NAME PHONE)"""
    try:
        client: AriaClient = ctx.obj["client"]
        result = client.add_contact(name, phone, category, notes)

        if result.get("success"):
            console.print(f"[green]Contact '{name}' added successfully[/green]")
        else:
            console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("contact_id", type=int)
@click.pass_context
def delete_contact(ctx, contact_id):
    """Delete a contact by ID"""
    try:
        client: AriaClient = ctx.obj["client"]
        result = client.delete_contact(contact_id)

        if result.get("success"):
            console.print(f"[green]Contact #{contact_id} deleted[/green]")
        else:
            console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command("list-calls")
@click.option("--limit", default=20, help="Number of calls to show")
@click.pass_context
def list_calls(ctx, limit):
    """List recent calls"""
    try:
        client: AriaClient = ctx.obj["client"]
        calls = client.get_calls(limit=limit)

        if not calls:
            console.print("[yellow]No calls found[/yellow]")
            return

        console.print(f"\n[bold]Recent Calls:[/bold] {len(calls)}\n")
        print_calls_table(calls)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command("list-messages")
@click.option("--limit", default=20, help="Number of messages to show")
@click.pass_context
def list_messages(ctx, limit):
    """List recent messages"""
    try:
        client: AriaClient = ctx.obj["client"]
        messages = client.get_messages(limit=limit)

        if not messages:
            console.print("[yellow]No messages found[/yellow]")
            return

        console.print(f"\n[bold]Recent Messages:[/bold] {len(messages)}\n")
        print_messages_table(messages)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("message")
@click.option("--type", "msg_type", default="command", help="Interaction type")
@click.pass_context
def ask(ctx, message, msg_type):
    """Ask AI a question or test it"""
    try:
        client: AriaClient = ctx.obj["client"]

        with console.status("[bold green]Processing..."):
            result = client.test_ai(message, interaction_type=msg_type)

        if result.get("success"):
            ai_result = result.get("result", {})
            console.print(f"\n[bold cyan]AI Response:[/bold cyan]")
            console.print(ai_result.get("reply", "No response"))

            console.print(
                f"\n[bold]Classification:[/bold] {ai_result.get('classification', 'unknown')}"
            )
            console.print(f"[bold]Action:[/bold] {ai_result.get('action', 'unknown')}")
            console.print(
                f"[bold]Provider:[/bold] {ai_result.get('provider', 'unknown')}"
            )

            if ai_result.get("summary"):
                console.print(f"[bold]Summary:[/bold] {ai_result.get('summary')}")
        else:
            console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("command")
@click.pass_context
def command(ctx, command):
    """Send a command to ARIA"""
    try:
        client: AriaClient = ctx.obj["client"]

        with console.status("[bold green]Processing command..."):
            result = client.send_command(command)

        if result.get("success"):
            response = result.get("response", {})
            console.print(f"\n[bold cyan]Response:[/bold cyan]")
            console.print(response.get("reply", "No response"))

            if response.get("summary"):
                console.print(f"\n[dim]Summary: {response.get('summary')}[/dim]")
        else:
            console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def webhooks(ctx):
    """Show webhook URLs"""
    try:
        client: AriaClient = ctx.obj["client"]
        webhooks = client.get_webhook_urls()

        console.print("\n[bold cyan]Webhook URLs:[/bold cyan]")
        console.print(
            f"  Incoming Call: {webhooks.get('incoming_call', 'Not configured')}"
        )
        console.print(
            f"  Incoming SMS: {webhooks.get('incoming_sms', 'Not configured')}"
        )
        console.print(f"  Call Status: {webhooks.get('call_status', 'Not configured')}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option("--format", "fmt", default="csv", type=click.Choice(["csv", "json"]))
@click.option(
    "--output", "-o", default="aria_export", help="Output file name (without extension)"
)
@click.option(
    "--type",
    "export_type",
    default="all",
    type=click.Choice(["all", "calls", "messages"]),
)
@click.pass_context
def export(ctx, fmt, output, export_type):
    """Export calls and messages to CSV or JSON"""
    try:
        client: AriaClient = ctx.obj["client"]

        if export_type in ("all", "calls"):
            if fmt == "csv":
                client.export_calls_csv(f"{output}_calls.csv")
                console.print(f"[green]Exported calls to {output}_calls.csv[/green]")
            else:
                calls = client.get_calls(limit=1000)
                with open(f"{output}_calls.json", "w", encoding="utf-8") as f:
                    json.dump([c.__dict__ for c in calls], f, indent=2, default=str)
                console.print(f"[green]Exported calls to {output}_calls.json[/green]")

        if export_type in ("all", "messages"):
            if fmt == "csv":
                client.export_messages_csv(f"{output}_messages.csv")
                console.print(
                    f"[green]Exported messages to {output}_messages.csv[/green]"
                )
            else:
                messages = client.get_messages(limit=1000)
                with open(f"{output}_messages.json", "w", encoding="utf-8") as f:
                    json.dump([m.__dict__ for m in messages], f, indent=2, default=str)
                console.print(
                    f"[green]Exported messages to {output}_messages.json[/green]"
                )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def logs(ctx):
    """Show recent events/logs"""
    try:
        client: AriaClient = ctx.obj["client"]
        events = client.get_events(limit=50)

        if not events:
            console.print("[yellow]No events found[/yellow]")
            return

        tree = Tree("[bold cyan]Recent Events[/bold cyan]")

        for event in events[:20]:
            level = event.get("level", "info")
            event_type = event.get("event_type", "unknown")
            message = event.get("message", "")
            created_at = event.get("created_at", "")

            level_color = (
                "green"
                if level == "info"
                else "yellow"
                if level == "warning"
                else "red"
            )
            tree.add(
                f"[{level_color}]{level.upper()}[/{level_color}] {event_type}: {message}"
            )

        console.print(tree)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_context
def settings(ctx):
    """Show current settings"""
    try:
        client: AriaClient = ctx.obj["client"]
        settings = client.get_settings()

        console.print("\n[bold cyan]ARIA Settings:[/bold cyan]")
        console.print(f"  Agent Name: {settings.agent_name}")
        console.print(f"  User Name: {settings.user_name}")
        console.print(f"  Language: {settings.language}")
        console.print(f"  Mode: {settings.mode}")
        console.print(f"  Agent Enabled: {'Yes' if settings.agent_enabled else 'No'}")
        console.print(
            f"  Block Unknown Callers: {'Yes' if settings.block_unknown_callers else 'No'}"
        )
        console.print(
            f"  Block Unknown SMS: {'Yes' if settings.block_unknown_sms else 'No'}"
        )
        console.print(f"  Auto Reply SMS: {'Yes' if settings.auto_reply_sms else 'No'}")
        console.print(f"  Screen Calls: {'Yes' if settings.screen_calls else 'No'}")
        console.print(
            f"  Save Recordings: {'Yes' if settings.save_recordings else 'No'}"
        )

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("key")
@click.argument("value")
@click.pass_context
def set_setting(ctx, key, value):
    """Update a setting (KEY VALUE)"""
    try:
        client: AriaClient = ctx.obj["client"]

        if value.lower() in ("true", "yes", "on"):
            value = True
        elif value.lower() in ("false", "no", "off"):
            value = False

        result = client.update_settings(**{key: value})

        if result.get("success"):
            console.print(f"[green]Updated {key} = {value}[/green]")
        else:
            console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def main():
    cli(obj={})


if __name__ == "__main__":
    main()
