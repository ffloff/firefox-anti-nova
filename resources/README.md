# Resources

Reference material. The installer does not need any of it.

| Path | What |
|---|---|
| `firefox-161.0.1/` | Browser UI stylesheets of the last version with Nova optional |
| `firefox-162.0.1/` | The same for the first version with Nova locked on |
| `computed-old-design-161.0.1.json` | Final values of the old design, read from a running Firefox |
| `userChrome-nova-162.css` | Tweaks on top of Nova: square corners, tab separators, lower tab bar. Not used by Anti-Nova, made for Nova only |

## Stylesheets

Unchanged files from `omni.ja` (`toolkit/`) and `browser\omni.ja` (`browser/`), with their original paths. License: MPL-2.0, © Mozilla and contributors. The source code is at <https://hg.mozilla.org/releases/mozilla-release>.

| Topic | File below `browser/chrome/browser/skin/classic/browser/` |
|---|---|
| Tabs | `tabbrowser/tabs.css`, `tabbrowser/tab.tokens.css` |
| Toolbar, buttons | `browser-shared.css`, `toolbarbuttons.css` |
| Address bar | `urlbar.css`, `urlbar/` (`view-proton.css` = old, `view-nova.css` = Nova) |
| Menus, panels | `customizableui/panelUI-shared.css` |

The shared design variables are in `toolkit/chrome/toolkit/skin/classic/global/design-system/`.

## Computed values

Measured in Firefox 161.0.1 on Windows 11 with Nova off, compact density (`browser.uidensity = 1`) and a dark theme.

- `rootVars`: 858 CSS variables of the main window
- `elements`: all computed properties of 21 elements, such as tabs, tab group label, toolbar and address bar

Hover states are not included. `--avatar-image-url` was replaced with `removed`.
