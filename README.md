<p align="center"><img src="assets/forgehub.png" width="96" alt="BexHub icon"></p>
<h1 align="center">BexHub</h1>
<p align="center">One place to install, update and launch Bex's apps on Windows.</p>

> **BexHub used to be called ForgeHub.** It's the same app: installed copies update as usual and keep their settings. The repo and the download files still use the old name for now, so older versions can find the update.

BexHub keeps the apps in one library. It installs each one from its GitHub Releases, checks for updates in the background, shows the release notes, and launches the apps for you.

## Features
- **Discover tab** for projects that aren't Windows programs, like scripts and plugins
- **Install, update, uninstall** any app in one click, or **Update all** at once
- **Sees apps you already have**: reads Windows' Apps & features list, so apps installed before BexHub (or that updated themselves) show up with the right version. Portable copies can be added with **••• → Locate it**
- **Uses each app's own installer** (Inno Setup, NSIS, Velopack or MSI) silently, so apps keep their usual folder, shortcuts and built-in updater. Apps that only ship a zip or portable exe are installed into BexHub's folder instead
- **Verified downloads**: checks each file's size and SHA-256
- **Safe updates**: settings a portable app stores next to itself are carried over, and a failed update puts the old version back
- **What's new**: release notes for each app, newest first
- **Tray icon** with background update checks and notifications
- **Start with Windows** (optional), minimized to the tray
- **Self-updating** from this repo's releases
- **Online app list**: `apps.json` in this repo is the catalog, so adding an app needs no new BexHub build

## Install
1. Download `ForgeHub-vX.Y.Z-win64.zip` from [Releases](https://github.com/LibexiL/ForgeHub/releases/latest).
2. Extract the `BexHub` folder somewhere it can stay, such as `%LOCALAPPDATA%\Programs\ForgeHub`.
3. Run `ForgeHub.exe`. The build isn't code-signed yet, so Windows SmartScreen may ask you to confirm with **More info → Run anyway**.

Apps with installers go wherever their installer puts them (usually `%LOCALAPPDATA%\Programs`); zip and portable builds go to `%LOCALAPPDATA%\ForgeHub\apps`. Settings live in `%LOCALAPPDATA%\ForgeHub\settings.json`.

## Adding an app
Add an entry to [`apps.json`](apps.json) and push to `main`. Everyone's BexHub picks it up on its next check.

```json
{
  "id": "quakeforge",
  "name": "TremorTracker",
  "formerly": "QuakeForge",
  "repo": "LibexiL/QuakeForge",
  "category": "Weather",
  "tagline": "Real-time earthquake tracking and alerts",
  "description": "Longer text for the details panel.",
  "accent": "#ff7a2b"
}
```

| Field | Required | What it does |
|---|---|---|
| `id` | yes | Lowercase id, also the install folder name. Never change it, even when the app gets a new name |
| `name`, `repo` | yes | Display name and `owner/repo` on GitHub |
| `tagline`, `description`, `category`, `accent` | no | Card text, details text and label. `accent` colors the last letter of the drawn icon |
| `icon` | no | URL of a square PNG. To match the set, use a dark tile (`#232326`), a light shape (`#e8e6e1`) and one piece in the app's own accent color. Without it, BexHub draws a tile with the app's initials |
| `asset` | no | Glob(s) for the release file to install, e.g. `"*-win64.zip"`. Leave it out to let BexHub pick |
| `type` | no | `auto` (default), `zip`, `exe`, `installer` or `msi` |
| `exe` | no | Which exe to launch, e.g. `"MusicForge.exe"`. Leave it out to let BexHub find it |
| `installer_args` | no | Silent-install arguments. Defaults suit Inno Setup; NSIS/electron-builder uses `["/S", "/currentuser"]`, Velopack `["--silent"]`. `{dir}` forces BexHub's own folder |
| `registry` | no | The app's name in Apps & features, if it isn't `name` (a trailing version is ignored) |
| `formerly` | no | The app's earlier name(s), so copies installed under an old name are still recognised |
| `hidden` | no | `true` keeps an app out of the library |

### What an app's release needs
Attach a Windows build to each GitHub release. An installer that registers the app in Apps & features (Inno Setup, NSIS, Velopack or MSI) works best. A zip of the app folder (named with `win`, e.g. `RadarForge-v2.1.0-win64.zip`) or a single portable `.exe` work too. Linux, macOS and Android files in the same release are ignored.

Tags should be versions like `v1.2.0` so BexHub can tell which is newer.

## Discover tab
Projects that aren't installable Windows programs (scripts, plugins, tools) go in a `discover` list next to `apps` in `apps.json`. BexHub shows them in the **Discover** tab with their description, release notes and a **Get it** button.

```json
"discover": [
  {
    "id": "discordembedsender",
    "name": "Discord Embed Sender",
    "repo": "LibexiL/Discord-Embed-Sender",
    "label": "Vencord plugin",
    "category": "Discord",
    "tagline": "Send custom embeds in any channel you can manage webhooks in"
  }
]
```

**Get it** opens the latest release if it has files attached, otherwise the repo page. Set `link` to send it somewhere else. `label` says what the project is; `hidden`, `icon`, `accent` and `description` work as they do for apps.

## Releasing BexHub
1. Bump `__version__` in `forgehub/__init__.py`.
2. Optionally add `release-notes/vX.Y.Z.md`.
3. Push a tag (`git tag vX.Y.Z && git push origin vX.Y.Z`), or run the **Build** workflow from the Actions tab with **Publish a release** ticked.

GitHub Actions runs the tests on Windows, builds `ForgeHub.exe` with PyInstaller and publishes the release. Installed copies of BexHub then offer the update.

## Running from source
```
pip install -r requirements.txt
python run_forgehub.py
```
Run the tests with `pip install pytest` and `python -m pytest`.

## More apps
- [RadarForge](https://github.com/LibexiL/RadarForge): weather radar for Windows and Linux
- [RadarForge for Android](https://github.com/LibexiL/RadarForge-Android): weather radar on your phone
- [SPC Helper](https://github.com/LibexiL/SPCForge): storm outlooks and watches
- [TremorTracker](https://github.com/LibexiL/QuakeForge): earthquake alerts
- [StarGazer](https://github.com/LibexiL/StarForge): what's worth seeing in the sky
- [WetPaint](https://github.com/LibexiL/ThemeForge): one palette for your desktop
- [AndroHome](https://github.com/LibexiL/AndroForge): Android launcher

## License

MIT, see [LICENSE](LICENSE).
