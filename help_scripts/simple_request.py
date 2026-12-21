import json
import os
from pathlib import Path

import httpx
import questionary
from dotenv import load_dotenv
from httpx_sse import connect_sse
from rich.console import Console
from rich.json import JSON
from rich.panel import Panel
from rich.status import Status

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

BASE_URL = os.getenv("NDM_API_URL", "https://api.ndm-cli.dev").rstrip("/")
REQUEST_TIMEOUT = 30
SSE_TIMEOUT = 120

console = Console()


def get_api_key() -> str | None:
    configured_key = os.getenv("NDM_API_KEY", "").strip()

    choices = [
        questionary.Choice("Use configured API key", value="configured"),
        questionary.Choice("Enter API key manually", value="custom"),
        questionary.Choice("Continue without API key", value="none"),
    ]

    if not configured_key:
        choices = choices[1:]

    choice = questionary.select(
        "API authentication:",
        choices=choices,
    ).ask()

    if choice == "configured":
        return configured_key

    if choice == "custom":
        key = questionary.password("API key:").ask()
        return key.strip() if key else None

    return None


def display_result(result: dict | list | str) -> None:
    content = (
        JSON.from_data(result)
        if isinstance(result, (dict, list))
        else str(result)
    )

    console.print(
        Panel(
            content,
            title="[bold green]Analysis Result[/bold green]",
            border_style="green",
            padding=(1, 2),
        )
    )


def analyze_start(
    package: str,
    version: str | None,
    api_key: str | None,
) -> dict:
    headers = {"X-API-Key": api_key} if api_key else {}

    response = httpx.post(
        f"{BASE_URL}/api/v1/analyze/",
        json={"package": package, "version": version or None},
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )

    try:
        body = response.json()
    except ValueError:
        body = response.text

    return {
        "status_code": response.status_code,
        "body": body,
        "job_id": body.get("job_id") if isinstance(body, dict) else None,
    }


def analyze_status(job_id: str) -> None:
    url = f"{BASE_URL}/api/v1/status/{job_id}/"

    console.print(f"\n[dim]Job ID: {job_id}[/dim]")

    try:
        with httpx.Client(timeout=SSE_TIMEOUT) as client:
            with connect_sse(client, "GET", url) as events:
                with Status(
                    "[cyan]Waiting for analysis...[/cyan]",
                    console=console,
                    spinner="dots",
                ) as status:

                    for event in events.iter_sse():
                        if not event.data:
                            continue

                        try:
                            data = json.loads(event.data)
                        except json.JSONDecodeError:
                            console.print(f"[yellow]{event.data}[/yellow]")
                            continue

                        if not isinstance(data, dict):
                            continue

                        event_name = event.event or "status"

                        # Normal status updates
                        if event_name == "status":
                            current = data.get("status", {})
                            current = (
                                current.get("status", "unknown")
                                if isinstance(current, dict)
                                else current
                            )

                            status.update(
                                f"[cyan]Analysis: {current}[/cyan]"
                            )

                            # Do NOT stop on "complete" here!
                            # The actual result arrives in the completed event.
                            if current in {"timeout", "failed_to_complete", "failed"}:
                                console.print(
                                    f"\n[bold red]Analysis ended: {current}[/bold red]"
                                )
                                return

                        # Final event containing the actual analysis result
                        elif event_name in {"completed", "complete"}:
                            status.update("[green]Analysis completed![/green]")

                            result = data.get("result")

                            if result is not None:
                                console.print()
                                display_result(result)
                            else:
                                console.print(
                                    Panel(
                                        JSON.from_data(data),
                                        title="[yellow]Completed without result[/yellow]",
                                        border_style="yellow",
                                    )
                                )

                            return

                        else:
                            status.update(f"[cyan]Event: {event_name}[/cyan]")

    except httpx.HTTPError as error:
        console.print(
            Panel(
                str(error),
                title="[bold red]Connection error[/bold red]",
                border_style="red",
            )
        )


def main() -> None:
    console.print(
        Panel(
            "[bold cyan]NDM Package Analyzer[/bold cyan]\n"
            "[dim]Analyze npm packages using the NDM API.[/dim]",
            border_style="cyan",
        )
    )

    package = questionary.text(
        "Package:",
        validate=lambda value: bool(value.strip()) or "Package cannot be empty.",
    ).ask()

    if package is None:
        return

    version = questionary.text(
        "Version (empty = latest):",
    ).ask()

    if version is None:
        return

    api_key = get_api_key()

    if api_key is None:
        console.print("[yellow]Authentication: disabled[/yellow]")
    else:
        console.print("[green]Authentication: enabled[/green]")

    if not questionary.confirm("Start analysis?", default=True).ask():
        return

    try:
        with console.status("[cyan]Starting analysis...[/cyan]", spinner="dots"):
            response = analyze_start(package.strip(), version.strip(), api_key)

    except httpx.HTTPError as error:
        console.print(f"[bold red]Request failed:[/bold red] {error}")
        return

    if response["status_code"] == 200:
        console.print("[green]Using cached analysis.[/green]\n")
        display_result(response["body"])

    elif response["status_code"] == 202:
        if response["job_id"]:
            analyze_status(response["job_id"])
        else:
            console.print("[bold red]Server returned no job ID.[/bold red]")

    else:
        console.print(
            Panel(
                JSON.from_data(response["body"])
                if isinstance(response["body"], (dict, list))
                else str(response["body"]),
                title=f"[bold red]HTTP {response['status_code']}[/bold red]",
                border_style="red",
            )
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/yellow]")