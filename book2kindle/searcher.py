"""Z-Library search and download via the zlibrary package (async API)."""

from __future__ import annotations

import asyncio
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import aiohttp
import zlibrary
from bs4 import BeautifulSoup
from zlibrary.util import GET_request, HEAD, TIMEOUT



@dataclass
class BookResult:
    title: str
    author: str
    size: str
    extension: str
    _raw: object = field(repr=False)  # underlying BookItem dict


def _make_lib(zlib_url: str) -> zlibrary.AsyncZlib:
    """Create an AsyncZlib instance pointed at the given mirror."""
    zlib_url = zlib_url.rstrip("/")
    login_url = f"{zlib_url}/rpc.php"

    # Patch the module-level constant so login() sets self.mirror correctly
    import zlibrary.libasync as _la
    _la.ZLIB_DOMAIN = zlib_url + "/"

    lib = zlibrary.AsyncZlib()
    lib.login_domain = login_url
    lib.domain = zlib_url
    return lib


def search_books(
    email: str, password: str, query: str, zlib_url: str, count: int = 10
) -> list[BookResult]:
    """Login, search Z-Library for *query*, return EPUB results."""

    async def _run():
        lib = _make_lib(zlib_url)
        await lib.login(email, password)
        paginator = await lib.search(q=query, extensions=["epub"], count=count)
        raw = await paginator.next()
        return lib, raw

    try:
        lib, raw_results = asyncio.run(_run())
    except zlibrary.exception.LoginFailed as exc:
        raise RuntimeError(
            "Z-Library login failed. Check ZLIB_EMAIL / ZLIB_PASSWORD in config."
        ) from exc
    except Exception as exc:
        msg = str(exc)
        if "login" in msg.lower():
            raise RuntimeError(
                "Z-Library login failed. Check ZLIB_EMAIL / ZLIB_PASSWORD in config."
            ) from exc
        raise RuntimeError(
            "Search failed. Z-Library may be temporarily unavailable."
        ) from exc

    results: list[BookResult] = []
    for item in raw_results:
        authors = item.get("authors", [])
        if isinstance(authors, list):
            author_str = ", ".join(str(a) for a in authors)
        else:
            author_str = str(authors)
        results.append(
            BookResult(
                title=item.get("name", "") or "",
                author=author_str,
                size=item.get("size", "") or "",
                extension=item.get("extension", "epub") or "epub",
                _raw=item,
            )
        )
    return results


def download_and_get(
    email: str, password: str, query: str, zlib_url: str, pick: int = 0, count: int = 10
) -> tuple[BookResult, Path]:
    """Login, search, pick a result, fetch its detail page, download the EPUB.

    Returns (results, book, epub_path).  *pick* is 0-indexed.
    """

    async def _run():
        lib = _make_lib(zlib_url)
        await lib.login(email, password)

        # Search
        paginator = await lib.search(q=query, extensions=["epub"], count=count)
        raw = await paginator.next()
        if not raw:
            return None, None, None

        # Build BookResult list
        results: list[BookResult] = []
        for item in raw:
            authors = item.get("authors", [])
            if isinstance(authors, list):
                author_str = ", ".join(str(a) for a in authors)
            else:
                author_str = str(authors)
            results.append(
                BookResult(
                    title=item.get("name", "") or "",
                    author=author_str,
                    size=item.get("size", "") or "",
                    extension=item.get("extension", "epub") or "epub",
                    _raw=item,
                )
            )

        if pick >= len(results):
            return results, None, None

        book = results[pick]
        # Scrape the book detail page to find the download link.
        # We bypass BookItem.fetch() because the library's HTML parser
        # doesn't match the current zh.z-lib.fm page structure.
        book_url = book._raw.get("url", "")
        if not book_url:
            return results, book, None

        html = await GET_request(book_url, cookies=lib.cookies)
        soup = BeautifulSoup(html, "lxml")
        dl_btn = soup.find("a", class_="btn btn-default addDownloadedBook")
        if not dl_btn or not dl_btn.get("href"):
            return results, book, None
        dl_href = dl_btn["href"]
        if dl_href.startswith("/"):
            download_url = f"{lib.mirror}{dl_href}"
        else:
            download_url = dl_href

        # Download file
        tmp_dir = tempfile.mkdtemp(prefix="book2kindle_")
        filename = f"{book.title[:80]}.epub".replace("/", "_").replace("\\", "_")
        out_path = Path(tmp_dir) / filename

        async with aiohttp.ClientSession(
            headers=HEAD,
            cookie_jar=aiohttp.CookieJar(unsafe=True),
            cookies=lib.cookies,
            timeout=TIMEOUT,
        ) as sess:
            async with sess.get(download_url) as resp:
                if resp.status != 200:
                    return results, book, None
                out_path.write_bytes(await resp.read())

        return results, book, out_path

    try:
        result = asyncio.run(_run())
    except zlibrary.exception.LoginFailed as exc:
        raise RuntimeError(
            "Z-Library login failed. Check ZLIB_EMAIL / ZLIB_PASSWORD in config."
        ) from exc
    except Exception as exc:
        msg = str(exc)
        if "login" in msg.lower():
            raise RuntimeError(
                "Z-Library login failed. Check ZLIB_EMAIL / ZLIB_PASSWORD in config."
            ) from exc
        raise RuntimeError(
            "Download failed. Z-Library may be temporarily unavailable."
        ) from exc

    return result
