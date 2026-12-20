# Manual install

Does the same as `Anti-Nova.ps1`, with the files from [manual/](../manual). Good for a PC where scripts are blocked: it runs no code.

## Sharp corners only, no admin rights

This part works even on a locked-down PC, Nova stays on:

1. In `about:config`, set `toolkit.legacyUserProfileCustomizations.stylesheets` to `true`.
2. Follow "Sharp corners" below.

On a work PC, check first that changing the Firefox configuration is allowed. Switching Nova off needs the Firefox program folder, so ask IT for that part.

## Switch Nova off

1. If Firefox shows a waiting update, restart it first.
2. Copy into the Firefox folder, usually `C:\Program Files\Mozilla Firefox` (needs admin rights):

| File | Target |
|---|---|
| `manual\firefox.cfg` | `firefox.cfg` |
| `manual\defaults\pref\autoconfig.js` | `defaults\pref\autoconfig.js` |

Stop if one of these files already exists and is not from here. Then the PC has its own AutoConfig setup.

## Sharp corners (optional)

1. Open `about:support` and click "Open Folder" next to "Profile Folder".
2. Create the folder `chrome` there if it is missing.
3. Copy `manual\userChrome.css` into it. If there already is one, add the content at its end.

Restart Firefox.

## Undo

Delete the files again, or take the added part out of your own `userChrome.css`. `Anti-Nova.ps1 -Uninstall` also cleans up a manual install.
