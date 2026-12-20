# How it works

Firefox 161 and 162 contain both designs. One setting picks between them, for the stylesheets and for the code:

```css
@media -moz-pref("browser.nova.enabled") { /* Nova */ }
@media not -moz-pref("browser.nova.enabled") { /* old design */ }
```

| Version | Default in `firefox.js` | Effect |
|---|---|---|
| 161.0.1 | `pref("browser.nova.enabled", true);` | Can be switched off in `about:config` |
| 162.0.1 | `pref("browser.nova.enabled", true, locked);` | `about:config` and `user.js` are ignored |

## Part 1: switch Nova off

AutoConfig is Firefox's own way for admins to set preferences for a whole PC. It is read after the built-in defaults and may replace locked values.

```mermaid
flowchart LR
    A[firefox.js<br>nova = true, locked] --> B[autoconfig.js<br>points to firefox.cfg]
    B --> C[firefox.cfg<br>lockPref nova = false]
    C --> D[Firefox draws<br>the old design]
```

`firefox.cfg` also sets `toolkit.legacyUserProfileCustomizations.stylesheets` to `true`, so Firefox loads `userChrome.css`.

If the PC already has an AutoConfig file, the installer adds its two lines there. If that file is encoded, it stops and changes nothing.

## Part 2: sharp corners

`userChrome.css` in the Firefox profile styles the browser UI, not web pages. The rules work on two levels:

- **Variables** such as `--border-radius-medium` are set to `0px`. They also reach into web components, where normal selectors cannot go. It has to be `0px`, because some of them are used inside `calc()`.
- **`border-radius: 0`** on all elements catches everything with a fixed value.

The same block makes tab group labels as high as the focused tab. It uses Firefox's own `--tab-min-height`, so it fits every density. Vertical tabs keep their labels.

## Why not an extension

| Needed | Extension |
|---|---|
| Change a locked preference | Not possible |
| Style tabs, menus and the address bar | Not possible, only web pages and its own pages |
| Write to the Firefox or profile folder | Not possible |

A theme can change colors and images, but no shapes.

## Good to know

- **Admin rights:** only the Firefox folder needs them. The profile part runs as the normal user, so it lands in the right profile.
- **Updates:** Firefox prepares an update in the folder `updated` and swaps it in on the next start. The installer writes to that folder too, otherwise a waiting update would drop the files.
- **Admin window:** for the Firefox folder the script starts itself a second time in a visible window, after the UAC prompt, with the same execution policy it was started with.
