"""Run a copied Firefox with throwaway profiles. The real install is only read."""
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALLER = ROOT / "Anti-Nova.ps1"
FIREFOX = Path(os.environ.get("FIREFOX_DIR", r"C:\Program Files\Mozilla Firefox"))


def copy_firefox(target):
    """Copy Firefox without any AutoConfig files and with updates switched off."""
    shutil.copytree(FIREFOX, target, ignore=shutil.ignore_patterns("updated", "autoconfig.js", "firefox.cfg"))
    policies = target / "distribution"
    policies.mkdir(exist_ok=True)
    (policies / "policies.json").write_text(json.dumps({"policies": {
        "DisableAppUpdate": True, "DisableTelemetry": True, "DontCheckDefaultBrowser": True}}))
    return target


def make_profiles(roaming, names, prefs=""):
    """Create a fake %APPDATA% with the given Firefox profiles."""
    base = roaming / "Mozilla" / "Firefox"
    ini, profiles = "", {}
    for i, name in enumerate(names):
        profiles[name] = base / "Profiles" / name
        profiles[name].mkdir(parents=True)
        (profiles[name] / "user.js").write_text(prefs)
        ini += f"[Profile{i}]\nName={name}\nIsRelative=1\nPath=Profiles/{name}\n\n"
    (base / "profiles.ini").write_text(ini)
    return profiles


def run_installer(app, roaming, *args, installer=INSTALLER, env=None):
    return subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(installer), "-FirefoxDir", str(app), *args],
        env={**os.environ, "APPDATA": str(roaming), **(env or {})}, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, errors="replace", timeout=180)


class Browser:
    """Headless Firefox, controlled through Marionette in the browser UI context."""

    def __init__(self, app, profile):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        with open(profile / "user.js", "a") as f:
            f.write(f'\nuser_pref("marionette.port", {port});\n')
        self.id = 0
        self.proc = subprocess.Popen(
            [str(app / "firefox.exe"), "-wait-for-browser", "-headless", "-no-remote", "-marionette",
             "-remote-allow-system-access", "-profile", str(profile)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={**os.environ, "MOZ_REMOTE_ALLOW_SYSTEM_ACCESS": "1"})
        try:
            self._connect(port)
            self.command("WebDriver:NewSession")
            self.command("Marionette:SetContext", value="chrome")
        except BaseException:
            self._stop()
            raise

    def _connect(self, port):
        end = time.time() + 90
        while True:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), 2)
                break
            except OSError:
                if time.time() > end:
                    raise RuntimeError("Firefox did not start")
                time.sleep(0.2)
        self.sock.settimeout(60)
        self._receive()

    def _receive(self):
        size = b""
        while (c := self.sock.recv(1)) != b":":
            if not c:
                raise EOFError("Firefox closed the connection")
            size += c
        data = b""
        while len(data) < int(size):
            chunk = self.sock.recv(int(size) - len(data))
            if not chunk:
                raise EOFError("Firefox closed the connection")
            data += chunk
        return json.loads(data)

    def command(self, name, **params):
        self.id += 1
        msg = json.dumps([0, self.id, name, params]).encode()
        self.sock.sendall(str(len(msg)).encode() + b":" + msg)
        answer = self._receive()
        if answer[2]:
            raise RuntimeError(f"{name}: {answer[2].get('message')}")
        return answer[3]

    def script(self, code, *args):
        """Run an async function body in the browser window and return its result."""
        wrapped = ("const done = arguments[arguments.length - 1], args = [...arguments].slice(0, -1);"
                   "(async () => {" + code + "})().then(value => done({value}), e => done({error: e + '\\n' + e.stack}));")
        result = self.command("WebDriver:ExecuteAsyncScript", script=wrapped, args=list(args))["value"]
        if "error" in result:
            raise RuntimeError(result["error"])
        return result.get("value")

    def _stop(self):
        try:
            self.proc.wait(20)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)], capture_output=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        try:
            self.command("Marionette:Quit", flags=["eForceQuit"])
        except (OSError, EOFError, RuntimeError):
            pass
        self.sock.close()
        self._stop()
