"""Make docs/screenshots from a copied Firefox with made-up tabs. No personal data.

python tools/screenshots.py
"""
import base64
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from firefox_sandbox import ROOT, Browser, copy_firefox, make_profiles, run_installer

OUT = ROOT / "docs" / "screenshots"
PREFS = """user_pref("browser.uidensity", 1);
user_pref("ui.systemUsesDarkTheme", 1);
user_pref("extensions.activeThemeID", "firefox-compact-dark@mozilla.org");
user_pref("intl.locale.requested", "en-US");
user_pref("layout.css.devPixelsPerPx", "1.5");
user_pref("browser.search.suggest.enabled", false);
user_pref("browser.urlbar.suggest.quicksuggest.sponsored", false);
user_pref("browser.startup.page", 0);
user_pref("browser.startup.homepage", "about:blank");
user_pref("browser.toolbars.bookmarks.visibility", "always");
user_pref("toolkit.cosmeticAnimations.enabled", false);
user_pref("ui.prefersReducedMotion", 1);
"""
SCENE = """document.documentElement.removeAttribute("remotecontrol");
const add = label => { const t = gBrowser.addTrustedTab("about:blank"); t.label = label; return t; };
const names = ["Inbox", "Calendar", "Documentation", "Release notes", "Music", "Weather"];
const tabs = names.map(add);
gBrowser.pinTab(tabs[0]); gBrowser.pinTab(tabs[1]);
gBrowser.addTabGroup([tabs[3], tabs[4]], {label: "work", color: "green"});
const first = gBrowser.selectedTab; gBrowser.selectedTab = tabs[2]; gBrowser.removeTab(first);
for (const title of ["Projects", "Music", "Reading list"])
  await PlacesUtils.bookmarks.insert({parentGuid: PlacesUtils.bookmarks.toolbarGuid, type: PlacesUtils.bookmarks.TYPE_FOLDER, title});
await new Promise(r => setTimeout(r, 1500));
tabs.forEach((t, i) => t.label = names[i]);
gURLBar.blur(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
return true;"""
DROPDOWN = """gURLBar.focus(); gURLBar.value = "mozilla"; gURLBar.startQuery({searchString: "mozilla"});
await gURLBar.lastQueryContextPromise; await new Promise(r => setTimeout(r, 500)); return gURLBar.view.isOpen;"""


def shoot(name, app, profile):
    with Browser(app, profile) as b:
        b.command("WebDriver:SetWindowRect", width=1000, height=340)
        b.script(SCENE)
        for suffix, code in (("", None), ("-urlbar", DROPDOWN)):
            if code and not b.script(code):
                raise RuntimeError("urlbar dropdown did not open")
            png = b.command("WebDriver:TakeScreenshot", full=True)["value"]
            (OUT / f"{name}{suffix}.png").write_bytes(base64.b64decode(png))


def variant(tmp, name, args):
    app = copy_firefox(tmp / name)
    roaming = tmp / f"{name}-roaming"
    profile = make_profiles(roaming, ["demo"], PREFS)["demo"]
    if args is not None:
        r = run_installer(app, roaming, *args)
        if r.returncode:
            raise RuntimeError(r.stdout + r.stderr)
    shoot(name, app, profile)
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="anti-nova-shots-"))
    try:
        with ThreadPoolExecutor(3) as ex:
            jobs = [ex.submit(variant, folder, n, a) for n, a in
                    (("nova", None), ("anti-nova", []), ("anti-nova-round", ["-RoundCorners"]))]
            for job in jobs:
                print("ok", job.result())
    finally:
        shutil.rmtree(folder, ignore_errors=True)
