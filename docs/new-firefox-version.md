# New Firefox versions

## Does it still work?

1. Update Firefox.
2. Run `python tests\test_installer.py`. It tests against the installed version.

| Result | Do this |
|---|---|
| All green | Set `$TestedMajor` in `Anti-Nova.ps1` and the version in the README |
| "round corners left" | Mozilla added new round parts. The test lists them, add them to the CSS |
| `nova` is `False`, but it looks like Nova | Mozilla removed the old design, see below |

The CSS is in two places: `Anti-Nova.ps1` and `manual\userChrome.css`. The test fails if they differ.

## Compare two versions

Firefox keeps its UI files in two archives, `omni.ja` and `browser\omni.ja`. Normal zip tools cannot open them, `tools\unjar.py` can:

```powershell
$ff = 'C:\Program Files\Mozilla Firefox'; $out = 'resources\firefox-163.0'
python -I tools\unjar.py "$ff\omni.ja" "$out\toolkit" --css
python -I tools\unjar.py "$ff\browser\omni.ja" "$out\browser" --css
git diff --no-index --stat resources\firefox-162.0.1 $out
```

Without `--css` it unpacks everything. Use a folder below `raw\` for that, it is git-ignored.

Is the old design still there? Count its rules:

```powershell
(Get-ChildItem $out -Recurse -Filter *.css | Select-String 'not \(?-moz-pref\("browser.nova').Count
```

If that is close to 0, the old design is gone.

## When the old design is gone

Then it has to be rebuilt on top of Nova with `userChrome.css`. Everything needed for that is in [resources](../resources/README.md):

1. Take the old rules from `firefox-161.0.1`.
2. Take the final sizes, colors and spacing from `computed-old-design-161.0.1.json`.
3. Map them to the new selectors and variables, starting with tabs, toolbar and address bar.
4. `userChrome-nova-162.css` already has tweaks that work on top of Nova.
