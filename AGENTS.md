# firefox-anti-nova: rules for agents

One-file installer that switches Firefox back from Nova to the old design. Read `docs/how-it-works.md` first.

- `Anti-Nova.ps1` must stay a single plain file, ASCII only, with CRLF line endings, and run in Windows PowerShell 5.1.
- Keep it readable for security scanners and IT: no encoded commands, hidden windows, temp copies, downloads or `-ExecutionPolicy Bypass`. The test checks this.
- Its CSS and AutoConfig text also exist in `manual/`. Change both; the test compares them.
- Keep the text of `$AutoConfigJs` and `$CfgLines` stable. Uninstall finds old installs by it.
- Test with `python tests/test_installer.py`. Never test on the real Firefox folder or profile.
- Files in `resources/firefox-*` are originals from Mozilla: never edit them.
- `raw/` holds the full Firefox archives. It is git-ignored and the only copy: do not delete it.
- Screenshots only from `tools/screenshots.py`, never from a real profile (personal data).
- User-visible change: update README, the matching file in `docs/` and `CHANGELOG.md`.
