#!/usr/bin/env python3
"""Render the dashboard on a throwaway Home Assistant and screenshot it at the iPad's size.

usage: tests/render.py <hass executable> <out dir>

Assembles a config dir from tests/fixture plus config/{themes,packages,dashboards,www}, starts Home
Assistant on port 8123, onboards a test user, adds a local to-do list named "Shopping list", then
drives Chromium at 1024 x 748 (2x; the iPad's 768 less its 20 px status bar) through day and night, lights on and off. Evidence is a local run
on stand-in entities, in Chromium: not Safari 16, not the real entities, not the iPad.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8123"
CLIENT = BASE + "/"


def req(method, path, body=None, token=None, form=False):
    data = None
    headers = {}
    if body is not None:
        if form:
            data = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in body.items()).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(r, timeout=30) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else None


def wait_up():
    for _ in range(240):
        try:
            urllib.request.urlopen(BASE + "/manifest.json", timeout=2)
            return
        except Exception:
            time.sleep(1)
    sys.exit("Home Assistant did not start")


def main():
    import urllib.parse  # noqa: F401
    hass, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    cfg = pathlib.Path(tempfile.mkdtemp(prefix="ha-fixture-"))
    shutil.copytree(ROOT / "tests" / "fixture", cfg, dirs_exist_ok=True)
    for sub in ("themes", "packages", "dashboards", "www"):
        shutil.copytree(ROOT / "config" / sub, cfg / sub, dirs_exist_ok=True)

    check = subprocess.run([hass, "--script", "check_config", "-c", str(cfg)], capture_output=True, text=True)
    (out / "check_config.txt").write_text(check.stdout + check.stderr)
    print("check_config exit", check.returncode)

    log = open(out / "hass.log", "w")
    proc = subprocess.Popen([hass, "-c", str(cfg)], stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_up()
        import urllib.parse
        r = req("POST", "/api/onboarding/users", {"client_id": CLIENT, "name": "Test", "username": "test",
                                                  "password": "test-only-fixture", "language": "en"})
        tok = req("POST", "/auth/token", {"grant_type": "authorization_code", "code": r["auth_code"],
                                          "client_id": CLIENT}, form=True)
        access = tok["access_token"]
        for step in ("core_config", "analytics", "integration"):
            try:
                req("POST", f"/api/onboarding/{step}", {"client_id": CLIENT, "redirect_uri": CLIENT}
                    if step == "integration" else {}, token=access)
            except Exception as e:
                print("onboarding", step, e)
        # Onboarding adds Met.no; drop it so only the stand-in weather remains.
        for entry in req("GET", "/api/config/config_entries/entry", token=access):
            if entry["domain"] == "met":
                req("DELETE", f"/api/config/config_entries/entry/{entry['entry_id']}", token=access)
        flow = req("POST", "/api/config/config_entries/flow", {"handler": "local_todo"}, token=access)
        req("POST", f"/api/config/config_entries/flow/{flow['flow_id']}", {"todo_list_name": "Shopping list"}, token=access)
        time.sleep(2)
        for item in ("Milk", "Lemons", "Coffee", "Bread", "Eggs", "Olive oil"):
            req("POST", "/api/services/todo/add_item", {"entity_id": "todo.shopping_list", "item": item}, token=access)
        req("POST", "/api/services/automation/turn_off", {"entity_id": "automation.bureau_theme_follows_night"}, token=access)
        time.sleep(15)  # let the start-up toasts clear
        shoot(access, tok, out)
    finally:
        proc.terminate()
        proc.wait(timeout=60)
        log.close()


def set_mode(token, night):
    req("POST", "/api/states/binary_sensor.bureau_night", {"state": "on" if night else "off"}, token=token)
    req("POST", "/api/services/frontend/set_theme", {"name": "Bureau Night" if night else "Bureau Day"}, token=token)


def set_lights(token, on):
    for b in ("wr_filament", "wr_reading", "wr_shelf_left", "kitchen"):
        req("POST", f"/api/services/input_boolean/turn_{'on' if on else 'off'}", {"entity_id": f"input_boolean.{b}"}, token=token)


def shoot(access, tok, out):
    from playwright.sync_api import sync_playwright
    tokens = {"access_token": access, "token_type": "Bearer", "expires_in": tok["expires_in"],
              "refresh_token": tok["refresh_token"], "hassUrl": BASE, "clientId": CLIENT,
              "expires": int(time.time() * 1000) + tok["expires_in"] * 1000}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome") if pathlib.Path("/opt/pw-browsers/chromium-1243/chrome-linux64/chrome").exists() else p.chromium.launch()
        import os
        w, h = (int(x) for x in os.environ.get("VIEWPORT", "1024x748").split("x"))
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2)
        ctx.add_init_script(f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(tokens))});"
                            "localStorage.setItem('dockedSidebar', JSON.stringify('always_hidden'));")
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type in ("error", "warning") else None)
        page.on("requestfailed", lambda r: errors.append("FAILED " + r.url))
        for night in (False, True):
            set_mode(access, night)
            for on in (True, False):
                set_lights(access, on)
                for view in ("home", "white-room"):
                    page.goto(f"{BASE}/dashboard-house/{view}")
                    page.wait_for_load_state("networkidle")
                    page.evaluate("document.fonts.ready")
                    time.sleep(2.5)
                    name = f"{view}-{'night' if night else 'day'}-{'lit' if on else 'unlit'}.png"
                    page.screenshot(path=str(out / name), full_page=os.environ.get("FULL") == "1")
                    print("shot", name)
        # Fonts actually in use, from the page.
        fonts = page.evaluate("Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight)")
        (out / "browser.txt").write_text("fonts loaded: " + json.dumps(fonts) + "\n" + "\n".join(errors))
        browser.close()


if __name__ == "__main__":
    main()
