"""CLI entry point for book2kindle."""

from __future__ import annotations

import sys

import click

from . import config as cfg
from . import searcher, sender


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mask(value: str) -> str:
    """Return a masked version of *value* for display (e.g. ab***ef)."""
    if len(value) <= 4:
        return "****"
    return value[:2] + "****" + value[-2:]


def _require_config(keys: list[str]) -> dict[str, str]:
    """Load config and abort with a helpful message if keys are missing."""
    loaded = cfg.load()
    missing = [k for k in keys if not loaded.get(k)]
    if missing:
        click.echo(
            f"Error: Missing config keys: {', '.join(missing)}\n"
            "Run `book2kindle config` to set them up.",
            err=True,
        )
        sys.exit(1)
    return loaded


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------


@click.group()
@click.version_option()
def cli() -> None:
    """book2kindle — find a book on Z-Library and send it to your Kindle."""


# ---------------------------------------------------------------------------
# config command
# ---------------------------------------------------------------------------


@cli.command("config")
def config_cmd() -> None:
    """Interactive setup wizard — saves credentials to ~/.config/book2kindle/.env."""
    click.echo(f"Config file: {cfg.CONFIG_FILE}\n")
    current = cfg.load()

    for key in cfg.REQUIRED_KEYS:
        label = cfg.KEY_PROMPTS[key]
        existing = current.get(key, "")
        hint = f" [{_mask(existing)}]" if existing else ""
        is_secret = "password" in key.lower() or "code" in key.lower()

        value = click.prompt(
            f"{label}{hint}",
            default=existing or "",
            hide_input=is_secret,
            show_default=False,
        ).strip()

        if value:
            cfg.save(key, value)

    click.echo(f"\nConfig saved to {cfg.CONFIG_FILE}")
    click.echo(
        "\nReminder: make sure your 163 address is whitelisted in\n"
        "Amazon → Manage Your Content and Devices → Personal Document Settings."
    )


# ---------------------------------------------------------------------------
# search command
# ---------------------------------------------------------------------------


@cli.command("search")
@click.argument("query")
def search_cmd(query: str) -> None:
    """Search Z-Library for QUERY and list EPUB results."""
    loaded = _require_config(["ZLIB_EMAIL", "ZLIB_PASSWORD"])

    click.echo(f'🔍 Searching Z-Library for "{query}"...')
    try:
        results = searcher.search_books(
            loaded["ZLIB_EMAIL"], loaded["ZLIB_PASSWORD"], query,
            zlib_url=loaded["ZLIB_URL"],
        )
    except RuntimeError as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    if not results:
        click.echo(
            f'Error: No EPUB found for "{query}". '
            "Try a different title or author name.",
            err=True,
        )
        sys.exit(1)

    click.echo(f"   Found {len(results)} EPUB result(s)\n")
    for i, book in enumerate(results, 1):
        click.echo(f"  [{i}] {book.title}")
        if book.author:
            click.echo(f"       Author: {book.author}")
        if book.size:
            click.echo(f"       Size:   {book.size}")
        click.echo()


# ---------------------------------------------------------------------------
# send command
# ---------------------------------------------------------------------------


@cli.command("send")
@click.argument("query")
@click.option(
    "--pick",
    "pick",
    default=None,
    type=int,
    metavar="N",
    help="Send the Nth search result instead of the best match.",
)
def send_cmd(query: str, pick: int | None) -> None:
    """Search Z-Library for QUERY, download the EPUB, and send it to Kindle."""
    loaded = _require_config(cfg.REQUIRED_KEYS)

    pick_idx = (pick - 1) if pick is not None else 0

    # --- Search + Download (single async session) ---
    click.echo(f'🔍 Searching Z-Library for "{query}"...')
    try:
        results, book, epub_path = searcher.download_and_get(
            loaded["ZLIB_EMAIL"],
            loaded["ZLIB_PASSWORD"],
            query,
            zlib_url=loaded["ZLIB_URL"],
            pick=pick_idx,
        )
    except RuntimeError as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    if results is None or not results:
        click.echo(
            f'Error: No EPUB found for "{query}". '
            "Try a different title or author name.",
            err=True,
        )
        sys.exit(1)

    click.echo(f"   Found {len(results)} EPUB result(s)\n")

    if pick is not None and (pick < 1 or pick > len(results)):
        click.echo(
            f"Error: --pick {pick} is out of range (1–{len(results)}).", err=True
        )
        sys.exit(1)

    if book is None:
        click.echo(
            f'Error: No EPUB found for "{query}". '
            "Try a different title or author name.",
            err=True,
        )
        sys.exit(1)

    click.echo("📖 Best match:" if pick is None else f"📖 Selected result #{pick}:")
    click.echo(f"   Title:  {book.title}")
    if book.author:
        click.echo(f"   Author: {book.author}")
    size_str = book.size or "unknown"
    click.echo(f"   Format: EPUB  |  Size: {size_str}\n")

    if epub_path is None:
        click.echo(
            "Error: Download failed. Z-Library may be temporarily unavailable.",
            err=True,
        )
        sys.exit(1)

    click.echo("⬇️  Downloaded.\n")

    # --- Send ---
    kindle_addr = loaded["KINDLE_EMAIL"]
    click.echo(f"📧 Sending to {kindle_addr} via 163 SMTP...", nl=False)
    try:
        sender.send(
            epub_path=epub_path,
            subject=book.title,
            email_163=loaded["EMAIL_163"],
            auth_code=loaded["EMAIL_163_AUTH_CODE"],
            kindle_email=kindle_addr,
        )
    except RuntimeError as exc:
        click.echo("")
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)
    finally:
        try:
            epub_path.unlink(missing_ok=True)
            epub_path.parent.rmdir()
        except OSError:
            pass
    click.echo("  done\n")

    click.echo("✅ Success! Check your Kindle in a few minutes.")
    click.echo(
        f"\n   Title:   {book.title}\n"
        f"   Sent to: {kindle_addr}\n"
    )
    click.echo(
        f"   ⚠️  Make sure {loaded['EMAIL_163']} is in your Kindle approved senders list."
    )
