"""Small GitHub client: releases with ETag caching, plus streaming downloads.

Unauthenticated GitHub API calls are limited to 60 an hour. Every request here
is conditional (If-None-Match), and a 304 answer does not count against that
limit, so routine checks are nearly free.
"""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote, unquote
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import requests

from . import __version__
from .config import cache_dir, read_json, write_json

API = "https://api.github.com"
WEB = "https://github.com"
ATOM = "{http://www.w3.org/2005/Atom}"


def parse_feed(xml_text: str) -> list[Release]:
    """Releases from a repo's releases.atom feed (newest first)."""
    root = ET.fromstring(xml_text)
    out = []
    for entry in root.findall(f"{ATOM}entry"):
        link = entry.find(f"{ATOM}link")
        href = link.get("href", "") if link is not None else ""
        if "/releases/tag/" in href:
            tag = unquote(href.rsplit("/releases/tag/", 1)[1])
        else:  # fall back to the entry id: tag:github.com,2008:Repository/123/v1.0.0
            tag = (entry.findtext(f"{ATOM}id") or "").rsplit("/", 1)[-1]
        if not tag:
            continue
        title = (entry.findtext(f"{ATOM}title") or tag).strip()
        html = entry.findtext(f"{ATOM}content") or ""
        if re.fullmatch(r"\s*(<p>)?\s*No content\.?\s*(</p>)?\s*", html, re.I):
            html = ""
        out.append(Release(tag=tag, name=title, body="", published_at=entry.findtext(f"{ATOM}updated") or "",
                           prerelease=looks_like_prerelease(tag), html_url=href, assets=[], body_html=html.strip()))
    return out


def parse_expanded_assets(page: str, repo: str, tag: str) -> list[Asset]:
    """File names from a release's asset list page (github.com/OWNER/REPO/releases/expanded_assets/TAG)."""
    names, seen = [], set()
    for m in re.finditer(r'href="(/[^"]+?/releases/download/[^"/]+/([^"/]+))"', page):
        name = unquote(m.group(2))
        if name not in seen:
            seen.add(name)
            names.append(name)
    return [Asset(n, f"{WEB}/{repo}/releases/download/{quote(tag, safe='')}/{quote(n)}", 0) for n in names]


def looks_like_prerelease(tag: str) -> bool:
    return bool(re.search(r"(alpha|beta|[-._]rc\d*|[-._]pre|preview|nightly|dev)", tag, re.I))


class GitHubError(Exception):
    pass


class RateLimited(GitHubError):
    def __init__(self, reset_at: float):
        self.reset_at = reset_at
        mins = max(1, int((reset_at - time.time()) / 60) + 1)
        super().__init__(f"GitHub rate limit reached, resets in about {mins} min. "
                         "Add a GitHub token in Settings to raise the limit.")


@dataclass
class Asset:
    name: str
    url: str
    size: int
    digest: str = ""  # "sha256:<hex>" when GitHub provides it

    @classmethod
    def from_api(cls, a: dict) -> "Asset":
        return cls(a["name"], a["browser_download_url"], int(a.get("size") or 0), a.get("digest") or "")


@dataclass
class Release:
    tag: str
    name: str
    body: str
    published_at: str
    prerelease: bool
    html_url: str
    assets: list[Asset] = field(default_factory=list)
    body_html: str = ""  # release notes as HTML (from the release feed) when there's no markdown body

    @classmethod
    def from_api(cls, r: dict) -> "Release":
        return cls(
            tag=r.get("tag_name") or "",
            name=r.get("name") or r.get("tag_name") or "",
            body=r.get("body") or "",
            published_at=r.get("published_at") or "",
            prerelease=bool(r.get("prerelease")),
            html_url=r.get("html_url") or "",
            assets=[Asset.from_api(a) for a in r.get("assets", [])],
        )


class GitHub:
    def __init__(self, token: str = ""):
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"ForgeHub/{__version__}",
        })
        self.set_token(token)
        self._cache_path = cache_dir() / "http_cache.json"
        self._cache: dict = read_json(self._cache_path, {})
        self._lock = threading.Lock()

    def set_token(self, token: str) -> None:
        token = (token or "").strip()
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"
        else:
            self.session.headers.pop("Authorization", None)

    @property
    def has_token(self) -> bool:
        return "Authorization" in self.session.headers

    # -- cached GET ---------------------------------------------------------
    def get_json(self, url: str, timeout: float = 15):
        return self._get(url, timeout, web=False)

    def get_text(self, url: str, timeout: float = 15) -> str:
        """A github.com web page or feed (not the API, so not counted in the API's hourly limit)."""
        return self._get(url, timeout, web=True)

    def _get(self, url: str, timeout: float, web: bool):
        with self._lock:
            cached = self._cache.get(url)
        headers = {}
        if cached and cached.get("etag"):
            headers["If-None-Match"] = cached["etag"]
        try:
            if web:
                headers["User-Agent"] = self.session.headers["User-Agent"]
                resp = requests.get(url, headers=headers, timeout=timeout)
            else:
                resp = self.session.get(url, headers=headers, timeout=timeout)
        except requests.RequestException as e:
            if cached:
                return cached["data"]
            raise GitHubError(f"Network error: {e}") from e

        if resp.status_code == 304 and cached:
            return cached["data"]
        if resp.status_code in (403, 429) and resp.headers.get("X-RateLimit-Remaining") == "0":
            if cached:
                return cached["data"]
            raise RateLimited(float(resp.headers.get("X-RateLimit-Reset", time.time() + 3600)))
        if resp.status_code == 404:
            raise GitHubError(f"Not found: {url}")
        if not resp.ok:
            if cached:
                return cached["data"]
            raise GitHubError(f"GitHub answered {resp.status_code} for {url}")

        data = resp.text if web else resp.json()
        etag = resp.headers.get("ETag")
        if etag:
            with self._lock:
                self._cache[url] = {"etag": etag, "data": data}
                write_json(self._cache_path, self._cache)
        return data

    def releases(self, repo: str, include_prereleases: bool = False, limit: int = 10) -> list[Release]:
        """Recent releases, newest first.

        Without a token, BexHub reads the repo's public release feed and asset list on github.com.
        Those aren't part of the API, so they don't use up the 60 requests an hour GitHub allows
        each internet connection without a token (which other apps on the PC share). With a token,
        or if the feed can't be read, it uses the API, which also gives file checksums.
        """
        if not self.has_token:
            try:
                return self._releases_from_feed(repo, include_prereleases, limit)
            except Exception:
                pass
        return self._releases_from_api(repo, include_prereleases, limit)

    def _releases_from_feed(self, repo: str, include_prereleases: bool, limit: int) -> list[Release]:
        rels = parse_feed(self.get_text(f"{WEB}/{repo}/releases.atom"))
        if not include_prereleases:
            rels = [r for r in rels if not looks_like_prerelease(r.tag)]
        rels = rels[:limit]
        if rels:  # only the newest release gets installed, so only it needs its file list
            page = self.get_text(f"{WEB}/{repo}/releases/expanded_assets/{quote(rels[0].tag, safe='')}")
            rels[0].assets = parse_expanded_assets(page, repo, rels[0].tag)
        return rels

    def _releases_from_api(self, repo: str, include_prereleases: bool, limit: int) -> list[Release]:
        data = self.get_json(f"{API}/repos/{repo}/releases?per_page={limit}")
        out = [Release.from_api(r) for r in data if not r.get("draft")]
        if not include_prereleases:
            out = [r for r in out if not r.prerelease]
        return out

    # -- downloads ----------------------------------------------------------
    def download(self, asset: Asset, dest: Path,
                 progress: Callable[[int, int], None] | None = None,
                 cancelled: Callable[[], bool] | None = None) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_suffix(dest.suffix + ".part")
        sha = hashlib.sha256()
        done = 0
        # Asset downloads go to a CDN that rejects the API's Authorization header on redirect,
        # so use a plain request here.
        with requests.get(asset.url, stream=True, timeout=30,
                          headers={"User-Agent": f"ForgeHub/{__version__}"}) as resp:
            if not resp.ok:
                raise GitHubError(f"Download failed ({resp.status_code}) for {asset.name}")
            total = int(resp.headers.get("Content-Length") or asset.size or 0)
            with open(part, "wb") as f:
                for chunk in resp.iter_content(chunk_size=256 * 1024):
                    if cancelled and cancelled():
                        f.close()
                        part.unlink(missing_ok=True)
                        raise GitHubError("Download cancelled")
                    f.write(chunk)
                    sha.update(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)

        if asset.size and done != asset.size:
            part.unlink(missing_ok=True)
            raise GitHubError(f"{asset.name} downloaded incompletely ({done} of {asset.size} bytes)")
        if asset.digest.startswith("sha256:") and sha.hexdigest() != asset.digest.split(":", 1)[1].lower():
            part.unlink(missing_ok=True)
            raise GitHubError(f"{asset.name} failed its checksum check, so it was not installed")
        part.replace(dest)
        return dest

    def fetch_text(self, url: str, timeout: float = 15) -> str:
        resp = self.session.get(url, timeout=timeout)
        resp.raise_for_status()
        return resp.text
