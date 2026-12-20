# Anti-Nova

Revert modern slop out of Firefox, stabilizing its status as the best browser out there again.

Switches Firefox from the Nova design back to the old one and makes all corners in the browser UI sharp. One script, run once. Windows only, tested with Firefox 162.0.1.

| | |
|---|---|
| **Nova** (Firefox default) | ![Firefox with Nova](docs/screenshots/nova.png) |
| **Anti-Nova** | ![Old design with sharp corners](docs/screenshots/anti-nova.png) |
| **Anti-Nova** with `-RoundCorners` | ![Old design with its own round corners](docs/screenshots/anti-nova-round.png) |

<details>
<summary>Address bar dropdown</summary>

| Nova | Anti-Nova |
|---|---|
| ![Nova dropdown](docs/screenshots/nova-urlbar.png) | ![Anti-Nova dropdown](docs/screenshots/anti-nova-urlbar.png) |

</details>

## Install

1. Download [Anti-Nova.ps1](Anti-Nova.ps1). It is the only file you need.
2. Right-click it and pick "Run with PowerShell" (Windows 11: "Show more options" first). Do not run it as administrator: it asks for admin rights itself when needed.
3. Restart Firefox.

The script is plain, readable PowerShell. It downloads nothing and only changes the files listed below.

Running it again is safe. On a PC with several Windows users, each user runs it once. Only the first one needs admin rights.

Prefer to do it by hand? See [manual install](docs/manual-install.md).

## Options

From a PowerShell window in the script's folder:

| Command | Effect |
|---|---|
| `.\Anti-Nova.ps1` | Old design, sharp corners, tab group labels as high as the focused tab |
| `.\Anti-Nova.ps1 -RoundCorners` | Old design as Mozilla made it, without these changes |
| `.\Anti-Nova.ps1 -Uninstall` | Removes everything it added |
| `.\Anti-Nova.ps1 -FirefoxDir 'D:\Apps\Firefox'` | Only this Firefox folder (use single quotes) |

## What it changes

| Where | What |
|---|---|
| Firefox folder: `firefox.cfg`, `defaults\pref\autoconfig.js` | Locks `browser.nova.enabled` to `false` and allows `userChrome.css`, for all users of the PC |
| Each Firefox profile of the current user: `chrome\userChrome.css` | Adds a marked block. Your own rules stay, the original is saved as `userChrome.css.anti-nova-backup` |

Uninstall removes the block and the override for all users of the PC. Other users' sharp corners stay until they run the uninstall too.

Details: [how it works](docs/how-it-works.md).

## Limits

- Works only while Mozilla still ships the old design. Once it is removed from Firefox, the override does nothing. Plan for that day: [new Firefox versions](docs/new-firefox-version.md).
- The new tab page keeps its Nova look.
- The Microsoft Store version of Firefox is not supported.
- On a company PC, check first that changing the Firefox configuration is allowed.
- Windows may warn about the downloaded script, because it is not signed. On a work PC that blocks scripts, use the [manual install](docs/manual-install.md): the sharp corners need no script and no admin rights.

## What is in this repo

| Path | What |
|---|---|
| `.\Anti-Nova.ps1` | Installer and uninstaller |
| `manual/` | The same files for a manual install |
| `docs/` | Documentation and screenshots |
| `resources/` | Original Firefox stylesheets and measured values, see [resources](resources/README.md) |
| `tools/` | Unpack Firefox, make the screenshots |
| `tests/` | End-to-end test on a copied Firefox |

## Development

Setup per clone: install lefthook and gitleaks, then run `lefthook install`. Commits run gitleaks and shellcheck first.

```powershell
python tests\test_installer.py
python tools\screenshots.py
```

Both need Firefox and Python 3.8+, nothing else. They work on a temporary copy of Firefox, your own install and profile are not touched.

- `main` is protected: changes go through a pull request.
- Only krosch can push or merge to `main`.
- No secrets in git. Keep them in a local `.env` (git-ignored).

## License

[MPL-2.0](LICENSE). The stylesheets in `resources/` come from Firefox, © Mozilla and contributors, under the same license. This project is not affiliated with or endorsed by Mozilla. Firefox is a trademark of the Mozilla Foundation.
