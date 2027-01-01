"""Builds the real window offscreen with sample data, so CI catches UI crashes."""

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("FORGEHUB_HOME", str(tmp_path / "home"))


def test_main_window_states(qapp, tmp_path):
    from forgehub.config import Settings
    from forgehub.github import Asset, Release
    from forgehub.hub import BUSY, INSTALLED, NOT_INSTALLED, UNAVAILABLE, UPDATE, Hub, Job
    from forgehub.installer import Installed
    from forgehub.ui import theme
    from forgehub.ui.main_window import MainWindow
    from forgehub.ui.settings_dialog import SettingsDialog

    qapp.setStyleSheet(theme.stylesheet())
    from forgehub.manifest import AppEntry

    hub = Hub(Settings())
    assert hub.apps, "bundled apps.json should load"
    hub.apps = [AppEntry(id=f"app{i}", name=f"Test App {i}", repo=f"LibexiL/App{i}", tagline="Tagline", category="Tools")
                for i in range(5)]
    hub.system = {}
    hub.discover = [AppEntry(id="plugin1", name="Some Plugin", repo="LibexiL/Plugin", label="Vencord plugin")]

    def rel(tag):
        return Release(tag, tag, "## Added\n- Thing\n\n## Fixed\n- Other", "2026-12-10T15:00:00Z", False, "",
                       [Asset("App-win64.zip", "https://example.invalid/a.zip", 1)])

    ids = [a.id for a in hub.apps]
    html_rel = Release("v3.0.0", "Three", "", "2026-12-31T22:00:00Z", False, "", [], body_html="<h2>Big</h2><ul><li>Item</li></ul>")
    hub.releases = {ids[0]: [rel("v1.1.0"), rel("v1.0.0")], ids[1]: [rel("v2.0.0")], ids[2]: [rel("v0.3.0")], ids[3]: [rel("v1.0")], "plugin1": [html_rel]}
    for app_id, tag in ((ids[0], "v1.0.0"), (ids[1], "v2.0.0")):
        path = tmp_path / app_id
        path.mkdir()
        hub.state.put(app_id, Installed(tag, str(path), "", "zip", "a", time.time()))

    hub.jobs[ids[3]] = Job(None, "Downloading", 5, 10)
    assert hub.status(ids[0]) == UPDATE
    assert hub.status(ids[1]) == INSTALLED
    assert hub.status(ids[2]) == NOT_INSTALLED
    assert hub.status(ids[3]) == BUSY
    assert hub.status(ids[4]) == UNAVAILABLE

    win = MainWindow(hub)
    win.show()
    qapp.processEvents()
    for key in ("installed", "updates", "all"):
        win.set_filter(key)
        qapp.processEvents()
    win.search.setText("zzz-no-match")
    qapp.processEvents()
    win.search.clear()
    for app_id in ids:
        win.select(app_id)
        qapp.processEvents()
    assert win.tabs["updates"].text().startswith("Updates  1")
    from forgehub.hub import DISCOVER
    assert hub.status("plugin1") == DISCOVER and hub.get_url("plugin1") == "https://github.com/LibexiL/Plugin"
    win.set_filter("discover")
    qapp.processEvents()
    assert [c.app_id for c in win.grid.cards] == ["plugin1"] and win.selected == "plugin1"
    assert win.details.primary.text() == "Get it on GitHub"
    win.set_filter("all")
    win.on_hub_update(rel("v9.9.9"))
    win.update_footer()

    dlg = SettingsDialog(hub.settings, win)
    dlg.apply()
    win.quit()
