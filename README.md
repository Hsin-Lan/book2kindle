# book2kindle

Find a book on Z-Library and send it to your Kindle — in one command.

```bash
book2kindle send "三体"
```

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

## Setup

Run the interactive config wizard:

```bash
book2kindle config
```

This saves credentials to `~/.config/book2kindle/.env`. You'll need:

| Key | Description |
|-----|-------------|
| `ZLIB_EMAIL` | Z-Library account email |
| `ZLIB_PASSWORD` | Z-Library account password |
| `EMAIL_163` | Your 163.com email address |
| `EMAIL_163_AUTH_CODE` | 163 SMTP auth code (not your login password) |
| `KINDLE_EMAIL` | Your Kindle email address |

### Prerequisites

1. **163 SMTP auth code**: Log in to mail.163.com → Settings → POP3/SMTP/IMAP → Enable SMTP → Get Auth Code.
2. **Whitelist sender on Amazon**: Amazon → Manage Your Content and Devices → Preferences → Personal Document Settings → Approved Personal Document E-mail List → Add your `@163.com` address.

## Usage

```bash
# Search Z-Library for a book
book2kindle search "昨日的世界"

# Send the best match to your Kindle
book2kindle send "三体"

# Send a specific search result
book2kindle send "三体" --pick 2
```

### Claude Code Integration

A custom skill is included. With Claude Code, use:

```
/book2kindle search "三体"
/book2kindle send "三体" --pick 1
```

## Roadmap

| Version | Feature |
|---------|---------|
| **v0.1** | Core CLI: config, search, send |
| v0.2 | MCP Server wrapper |
| v0.3 | Anna's Archive as fallback source |
| v0.4 | Batch send, history log |
