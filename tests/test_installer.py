"""End-to-end test of Anti-Nova.ps1 on a copied Firefox. Needs Windows, Firefox and Python 3.8+.

python tests/test_installer.py
"""
import shutil
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from firefox_sandbox import INSTALLER, ROOT, Browser, copy_firefox, make_profiles, run_installer

SHARP = (ROOT / "manual" / "userChrome.css").read_bytes().replace(b"\r\n", b"\n")
OWN = b"\xef\xbb\xbf/* my rules */\r\n.tab-icon-image { opacity: 1 !important; } /* \xc3\xa4 */"
STATE = """const q = s => { const e = document.querySelector(s); return e && getComputedStyle(e).borderTopLeftRadius; };
return {nova: Services.prefs.getBoolPref("browser.nova.enabled"), tab: q(".tab-background"),
  urlbar: q(".urlbar-background"), button: q("#back-button .toolbarbutton-icon")};"""
# Opens menus and the urlbar dropdown, then lists everything that still has a round corner.
ROUND = """const t = gBrowser.addTrustedTab("about:blank"); gBrowser.addTabGroup([t], {label: "group", color: "green"});
const found = new Set(), opened = [];
const walk = root => { for (const e of root.querySelectorAll("*")) {
  const r = getComputedStyle(e).borderTopLeftRadius;
  if (r && r !== "0px") found.add(`${e.localName}#${e.id}.${e.classList} ${r}`);
  if (e.openOrClosedShadowRoot) walk(e.openOrClosedShadowRoot); } };
const open = async (name, popup, show) => {
  const p = new Promise(r => popup().addEventListener("popupshown", r, {once: true}));
  await show(); await Promise.race([p, new Promise(r => setTimeout(r, 5000))]);
  if (popup().state === "open") opened.push(name); walk(document); popup().hidePopup(); };
PanelUI.ensureReady && await PanelUI.ensureReady();
await open("app menu", () => PanelUI.panel, () => PanelUI.show());
for (const id of ["tabContextMenu", "toolbar-context-menu"])
  await open(id, () => document.getElementById(id), () => document.getElementById(id).openPopup(gBrowser.selectedTab, "after_start", 0, 0, true));
gURLBar.focus(); gURLBar.value = "about"; gURLBar.startQuery({searchString: "about"}); await gURLBar.lastQueryContextPromise;
if (gURLBar.view.isOpen) opened.push("urlbar"); walk(document);
return {opened, found: [...found]};"""

# Label position relative to the focused tab, open and collapsed, in all three densities.
GROUP = """const t = gBrowser.addTrustedTab("about:blank"); const g = gBrowser.addTabGroup([t], {label: "group", color: "green"});
const out = {};
for (const [density, value] of [["normal", 0], ["compact", 1], ["touch", 2]]) {
  Services.prefs.setIntPref("browser.uidensity", value);
  for (const collapsed of [false, true]) {
    g.collapsed = collapsed;
    await new Promise(r => setTimeout(r, 400));
    const tab = gBrowser.selectedTab.querySelector(".tab-background").getBoundingClientRect();
    const label = g.querySelector(".tab-group-label").getBoundingClientRect();
    out[`${density} ${collapsed ? "collapsed" : "open"}`] = [label.top - tab.top, label.bottom - tab.bottom, tab.height];
  } }
return out;"""


def read(path):
    return path.read_bytes() if path.exists() else None


class InstallerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="anti-nova-test-"))
        cls.addClassCleanup(shutil.rmtree, cls.tmp, ignore_errors=True)
        cls.firefox = copy_firefox(cls.tmp / "Fire fox's")

    def setUp(self):
        self.app = self.firefox
        self.js = self.app / "defaults" / "pref" / "autoconfig.js"
        self.cfg = self.app / "firefox.cfg"
        for f in (self.js, self.cfg):
            f.unlink(missing_ok=True)
        self.roaming = self.tmp / self._testMethodName
        self.profiles = make_profiles(self.roaming, ["empty", "own"], 'user_pref("browser.uidensity", 1);\n')
        self.css = {n: p / "chrome" / "userChrome.css" for n, p in self.profiles.items()}
        self.css["own"].parent.mkdir()
        self.css["own"].write_bytes(OWN)

    def install(self, *args, code=0, **kw):
        r = run_installer(self.app, self.roaming, *args, **kw)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def files(self):
        return [read(p) for p in (self.js, self.cfg, *self.css.values())]

    def state(self):
        def one(profile):
            with Browser(self.app, profile) as b:
                return b.script(STATE)
        with ThreadPoolExecutor() as ex:
            return list(ex.map(one, self.profiles.values()))

    def test_install_run_uninstall(self):
        self.install()
        self.assertTrue(read(self.css["own"]).startswith(OWN))
        self.assertEqual(read(self.css["own"].with_name("userChrome.css.anti-nova-backup")), OWN)
        before = self.files()
        self.assertIn("nothing to change", self.install())
        self.assertEqual(self.files(), before, "second run must change nothing")
        for s in self.state():
            self.assertEqual(s, {"nova": False, "tab": "0px", "urlbar": "0px", "button": "0px"})
        with Browser(self.app, self.profiles["empty"]) as b:
            r = b.script(ROUND)
        self.assertEqual(r["opened"], ["app menu", "tabContextMenu", "toolbar-context-menu", "urlbar"])
        self.assertEqual(r["found"], [], "round corners left")
        with Browser(self.app, self.profiles["empty"]) as b:
            for name, (top, bottom, height) in b.script(GROUP).items():
                with self.subTest(group_label=name):
                    self.assertAlmostEqual(top, 0, delta=0.5, msg=f"top edge, tab {height}px")
                    self.assertAlmostEqual(bottom, 0, delta=0.5, msg=f"bottom edge, tab {height}px")

        self.install("-Uninstall")
        self.assertEqual(self.files(), [None, None, None, OWN])
        self.assertFalse(self.css["empty"].parent.exists())
        self.assertTrue(all(s["nova"] and s["tab"] != "0px" for s in self.state()))

    def test_round_corners(self):
        self.install()
        self.install("-RoundCorners")
        self.assertEqual(read(self.css["own"]), OWN)
        self.assertIsNotNone(read(self.cfg))
        for s in self.state():
            self.assertFalse(s["nova"])
            self.assertNotEqual(s["tab"], "0px")

    def test_manual_files_match_and_are_taken_over(self):
        self.install()
        self.assertEqual(read(self.js), read(ROOT / "manual/defaults/pref/autoconfig.js").replace(b"\r\n", b"\n"))
        self.assertEqual(read(self.cfg), read(ROOT / "manual/firefox.cfg").replace(b"\r\n", b"\n"))
        self.css["own"].write_bytes(OWN + b"\r\n\r\n" + SHARP)
        self.install()
        self.assertEqual(read(self.css["own"]).replace(b"\r\n", b"\n").count(SHARP.rstrip()), 1)
        self.install("-Uninstall")
        self.assertEqual(read(self.css["own"]), OWN)

    def test_foreign_autoconfig_survives(self):
        self.js.write_text('pref("general.config.filename", "company.cfg");\npref("general.config.obscure_value", 0);\n')
        company = self.app / "company.cfg"
        self.addCleanup(company.unlink)
        company.write_bytes(b'// company\nlockPref("company.setting", 1);\n')
        self.install()
        self.assertIn(b"nova", read(company))
        self.install("-Uninstall")
        self.assertEqual(read(company), b'// company\nlockPref("company.setting", 1);\n')
        self.assertIsNotNone(read(self.js))

    def test_encoded_autoconfig_is_refused(self):
        self.js.write_text('pref("general.config.filename", "company.cfg");\n')
        self.assertIn("encoded AutoConfig", self.install(code=1))
        self.assertIsNone(read(self.cfg))

    def test_admin_step(self):
        # The same second window as with UAC, only without the prompt. The folder name has a space and a '.
        admin = {"ANTINOVA_TEST_ADMIN_STEP": "1"}
        self.install(env=admin)
        self.assertEqual(read(self.cfg), read(ROOT / "manual/firefox.cfg").replace(b"\r\n", b"\n"))
        self.install("-Uninstall", env=admin)
        self.assertIsNone(read(self.cfg))
        self.assertIsNone(read(self.js))

    def test_nothing_that_looks_like_malware(self):
        text = INSTALLER.read_bytes().decode("ascii")
        for pattern in ("EncodedCommand", "Base64", "WindowStyle", "$env:TEMP", "scriptblock", "Invoke-Expression",
                        "DownloadString", "WebClient", "Invoke-WebRequest", "http://", "https://", "Bypass"):
            self.assertNotIn(pattern.lower(), text.lower())
        self.assertEqual(text.count("\n"), text.count("\r\n"), "the repo copy must be CRLF")


if __name__ == "__main__":
    unittest.main(verbosity=2)
