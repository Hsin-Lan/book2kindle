# book2kindle — Product Specification

**Version**: 0.1.0
**Status**: Draft
**Last Updated**: 2026-03-16

---

## 1. Overview

`book2kindle` is a command-line tool that lets users find a book by title, automatically download its EPUB from Z-Library, and deliver it to their Kindle device via email — in a single command.

```bash
book2kindle send "三体"
```

---

## 2. Goals

| Goal | Description |
|------|-------------|
| Simple UX | One command to go from book title to Kindle |
| Reliable delivery | Use 163 SMTP → Kindle Personal Documents |
| Secure config | Credentials stored locally, never hardcoded |
| Extensible | CLI-first; MCP Server wrapper planned for Phase 2 |

---

## 3. Non-Goals (v0.1)

- No web UI or GUI
- No batch/bulk sending
- No support for formats other than EPUB
- No MCP Server integration (planned for v0.2)
- No automatic Z-Library account registration

---

## 4. User Flow

```
User runs:  book2kindle send "三体"

  Step 1 │ Load config from ~/.config/book2kindle/.env
  Step 2 │ Login to Z-Library with stored credentials
  Step 3 │ Search Z-Library, filter results to EPUB only
  Step 4 │ Auto-select best match (or prompt if ambiguous)
  Step 5 │ Download EPUB to system temp directory
  Step 6 │ Send EPUB as email attachment via 163 SMTP
  Step 7 │ Delete temp file
  Step 8 │ Print confirmation: title, file size, Kindle address
```

---

## 5. CLI Interface

### 5.1 Commands

```bash
# Primary: search + download + send in one step
book2kindle send "<query>"
book2kindle send "<query>" --pick <n>   # choose the Nth search result

# Search only (list results, no send)
book2kindle search "<query>"

# First-time setup wizard (interactive)
book2kindle config
```

### 5.2 Example Output

```
$ book2kindle send "三体"

🔍 Searching Z-Library for "三体"...
   Found 8 EPUB results

📖 Best match:
   Title:  三体 (The Three-Body Problem)
   Author: 刘慈欣
   Format: EPUB  |  Size: 1.2 MB

⬇️  Downloading...  done
📧 Sending to your_kindle@kindle.com via 163 SMTP...  done

✅ Success! Check your Kindle in a few minutes.
```

### 5.3 Error Messages

| Scenario | Message |
|----------|---------|
| Z-Library login fails | `Error: Z-Library login failed. Check ZLIB_EMAIL / ZLIB_PASSWORD in config.` |
| No EPUB results | `Error: No EPUB found for "<query>". Try a different title or author name.` |
| Download fails | `Error: Download failed. Z-Library may be temporarily unavailable.` |
| SMTP auth fails | `Error: 163 SMTP auth failed. Check EMAIL_163_AUTH_CODE in config.` |
| Kindle not whitelisted | `Warning: Email sent, but make sure <your@163.com> is in your Kindle approved senders list.` |

---

## 6. Configuration

### 6.1 Config File Location

```
~/.config/book2kindle/.env
```

### 6.2 Config Keys

```env
# Z-Library account
ZLIB_EMAIL=your@email.com
ZLIB_PASSWORD=your_password

# 163 email (sender)
EMAIL_163=your@163.com
EMAIL_163_AUTH_CODE=your_auth_code    # NOT your login password — see §8.1

# Kindle email (recipient)
KINDLE_EMAIL=your@kindle.com
```

### 6.3 Config Command Walkthrough

Running `book2kindle config` prompts for each value interactively and writes to the config file. Existing values are shown masked for reference.

---

## 7. Technical Design

### 7.1 Project Structure

```
book.to.kindle/
├── book2kindle/
│   ├── __init__.py
│   ├── cli.py          # click entry point, command definitions
│   ├── searcher.py     # Z-Library login, search, download
│   ├── sender.py       # 163 SMTP composition & delivery
│   └── config.py       # load/save .env config
├── pyproject.toml
├── .env.example        # template (no real secrets)
└── SPEC.md             # this document
```

### 7.2 Dependencies

| Package | Purpose |
|---------|---------|
| `click` | CLI argument parsing and UX |
| `zlibrary` | Unofficial Z-Library API (search + download) |
| `python-dotenv` | Load .env config file |
| `smtplib` (stdlib) | SMTP email sending |
| `email` (stdlib) | MIME multipart email with attachment |
| `tempfile` (stdlib) | Temporary download directory |

Install: `pip install click zlibrary python-dotenv`

### 7.3 Z-Library Integration (searcher.py)

```python
import zlibrary

lib = zlibrary.ZLib()
lib.login(email, password)

results = lib.search(query, extensions=["epub"], count=10)
# Pick best result, call result.download()
```

### 7.4 163 SMTP Integration (sender.py)

```python
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

SMTP_HOST = "smtp.163.com"
SMTP_PORT = 465  # SSL

with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as server:
    server.login(email_163, auth_code)  # auth_code, NOT login password
    server.send_message(msg)
```

Email subject = book title (shows as source tag on Kindle).
Attachment = EPUB file.

### 7.5 File Size Constraint

Kindle Personal Documents accept attachments up to **50 MB**.
EPUB files are typically 1–5 MB — no conversion or splitting needed.

---

## 8. Prerequisites (One-Time Manual Setup)

### 8.1 Enable 163 SMTP & Get Auth Code

1. Log in to mail.163.com
2. Settings → POP3/SMTP/IMAP → Enable SMTP service
3. Click "Get Auth Code" and save it (used as `EMAIL_163_AUTH_CODE`)

> ⚠️ Use the **auth code**, not your 163 login password.

### 8.2 Whitelist Sender in Amazon Kindle Settings

1. Log in to Amazon → Manage Your Content and Devices
2. Preferences → Personal Document Settings
3. Approved Personal Document E-mail List → Add `your@163.com`

> Without this step, Amazon will silently reject the email.

---

## 9. Testing Plan

| Test | Command | Expected Result |
|------|---------|----------------|
| Config setup | `book2kindle config` | Creates `~/.config/book2kindle/.env` |
| Search works | `book2kindle search "三体"` | Lists ≥1 EPUB results with title/author/size |
| End-to-end send | `book2kindle send "三体"` | EPUB appears in Kindle within ~5 minutes |
| Pick specific result | `book2kindle send "三体" --pick 2` | Sends the 2nd search result |
| Bad credentials | Wrong ZLIB_PASSWORD | Clear error message, no crash |
| No EPUB available | Rare/obscure title | Graceful "not found" message |

---

## 10. Roadmap

| Version | Feature |
|---------|---------|
| **v0.1** | Core CLI: config, search, send (this spec) |
| v0.2 | MCP Server wrapper → Claude Code integration |
| v0.3 | Anna's Archive as fallback search source |
| v0.4 | Batch send, history log |
