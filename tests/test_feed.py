from pathlib import Path

import pytest

from forgehub import github as gh_mod
from forgehub.github import GitHub, parse_expanded_assets, parse_feed

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/" xml:lang="en-US">
  <id>tag:github.com,2008:https://github.com/LibexiL/StarGazer/releases</id>
  <link type="text/html" rel="alternate" href="https://github.com/LibexiL/StarGazer/releases"/>
  <link type="application/atom+xml" rel="self" href="https://github.com/LibexiL/StarGazer/releases.atom"/>
  <title>Release notes from StarGazer</title>
  <updated>2026-12-31T20:00:00-05:00</updated>
  <entry>
    <id>tag:github.com,2008:Repository/111/v0.3.0-beta1</id>
    <updated>2027-01-01T01:00:00Z</updated>
    <link rel="alternate" type="text/html" href="https://github.com/LibexiL/StarGazer/releases/tag/v0.3.0-beta1"/>
    <title>StarGazer 0.3.0 beta 1</title>
    <content type="html">&lt;p&gt;Testing&lt;/p&gt;</content>
    <author><name>LibexiL</name></author>
  </entry>
  <entry>
    <id>tag:github.com,2008:Repository/111/v0.2.0</id>
    <updated>2026-12-31T22:00:00Z</updated>
    <link rel="alternate" type="text/html" href="https://github.com/LibexiL/StarGazer/releases/tag/v0.2.0"/>
    <title>0.2.0: StarForge is now StarGazer</title>
    <content type="html">&lt;h2&gt;New look&lt;/h2&gt;&lt;ul&gt;&lt;li&gt;New icon&lt;/li&gt;&lt;/ul&gt;</content>
    <author><name>LibexiL</name></author>
  </entry>
  <entry>
    <id>tag:github.com,2008:Repository/111/v0.1.0</id>
    <updated>2026-12-20T22:00:00Z</updated>
    <link rel="alternate" type="text/html" href="https://github.com/LibexiL/StarGazer/releases/tag/v0.1.0"/>
    <title>v0.1.0</title>
    <content type="html">&lt;p&gt;No content.&lt;/p&gt;</content>
  </entry>
</feed>"""

ASSETS = (Path(__file__).parent / "data" / "expanded_assets_stargazer.html").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGEHUB_HOME", str(tmp_path / "home"))


def test_parse_feed():
    rels = parse_feed(FEED)
    assert [r.tag for r in rels] == ["v0.3.0-beta1", "v0.2.0", "v0.1.0"]
    assert rels[0].prerelease and not rels[1].prerelease
    assert rels[1].name.startswith("0.2.0") and "<h2>New look</h2>" in rels[1].body_html
    assert rels[1].html_url.endswith("/releases/tag/v0.2.0")
    assert rels[2].body_html == ""


def test_parse_expanded_assets_real_page():
    assets = parse_expanded_assets(ASSETS, "LibexiL/StarGazer", "v0.2.0")
    names = [a.name for a in assets]
    assert names == ["StarForge-0.2.0.apk", "StarForge-Setup-v0.2.0.exe", "StarForge-v0.2.0-win64.zip"]
    assert assets[1].url == "https://github.com/LibexiL/StarGazer/releases/download/v0.2.0/StarForge-Setup-v0.2.0.exe"


def test_releases_use_feed_without_token(monkeypatch):
    gh = GitHub()
    pages = {"https://github.com/LibexiL/StarGazer/releases.atom": FEED,
             "https://github.com/LibexiL/StarGazer/releases/expanded_assets/v0.2.0": ASSETS}
    monkeypatch.setattr(gh, "get_text", lambda url, timeout=15: pages[url])
    monkeypatch.setattr(gh, "get_json", lambda *a, **k: pytest.fail("the API shouldn't be used"))
    rels = gh.releases("LibexiL/StarGazer")
    assert [r.tag for r in rels] == ["v0.2.0", "v0.1.0"]  # beta skipped
    assert len(rels[0].assets) == 3 and rels[1].assets == []
    assert [r.tag for r in gh.releases("LibexiL/StarGazer", include_prereleases=False)][0] == "v0.2.0"


def test_releases_fall_back_to_api(monkeypatch):
    gh = GitHub()

    def broken(url, timeout=15):
        raise gh_mod.GitHubError("feed unavailable")
    monkeypatch.setattr(gh, "get_text", broken)
    api = [{"tag_name": "v0.2.0", "name": "0.2.0", "body": "- x", "published_at": "2026-12-31T22:00:00Z",
            "prerelease": False, "draft": False, "html_url": "h", "assets": []}]
    monkeypatch.setattr(gh, "get_json", lambda url, timeout=15: api)
    assert gh.releases("LibexiL/StarGazer")[0].tag == "v0.2.0"


def test_token_uses_api(monkeypatch):
    gh = GitHub("abc")
    monkeypatch.setattr(gh, "get_text", lambda *a, **k: pytest.fail("feed shouldn't be used with a token"))
    monkeypatch.setattr(gh, "get_json", lambda url, timeout=15: [])
    assert gh.releases("a/b") == []
