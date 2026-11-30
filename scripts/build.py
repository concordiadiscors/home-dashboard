#!/usr/bin/env python3
"""Build config/dashboards/house.yaml from the Atelier overlay sketches and entities.yaml.

The overlay placements come unchanged from Atelier (design/*.yaml, copied from atelier PR #17); this
script only swaps in the entity ids from entities.yaml, points images at the day or night set under
/local/bureau/, adds a cache-busting ?v=<hash> to every image, and lays out the stock cards around
the drawing. Run it after changing entities.yaml or the drawings; the output is committed.
"""
import copy
import hashlib
import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
WWW = ROOT / "config" / "www"
OUT = ROOT / "config" / "dashboards" / "house.yaml"
DASH = "/dashboard-house"


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


ENT = load("entities.yaml")
H = {k: v["id"] for k, v in ENT["house"].items()}
WR = {k: v["id"] for k, v in ENT["rooms"]["white_room"].items()}
KIT = {k: v["id"] for k, v in ENT["rooms"]["kitchen"].items()}
NIGHT = ENT["night"]["id"]

# Atelier's assumed ids -> the ids in entities.yaml.
ATELIER_IDS = {
    "light.white_room": WR["group"],
    "light.kitchen": KIT["group"],
    "light.white_room_filament": WR["filament"],
    "light.white_room_reading_lamp": WR["reading_lamp"],
    "switch.white_room_shelf_left": WR["shelf_left"],
    "switch.white_room_shelf_right": WR["shelf_right"],
}


def local(url, view, mode):
    """/local/bureau/day/x.svg -> /local/bureau/<view>/<mode>/x.svg?v=<hash>."""
    name = url.rsplit("/", 1)[1]
    rel = f"bureau/{view}/{mode}/{name}"
    path = WWW / rel
    if not path.exists():
        sys.exit(f"missing drawing: {path}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
    return f"/local/{rel}?v={digest}"


def drawing(design_file, view, mode, retarget_nav):
    card = copy.deepcopy(load(design_file))
    card["image"] = local(card["image"], view, mode)
    for el in card["elements"]:
        el["entity"] = ATELIER_IDS[el["entity"]]
        el["image"] = local(el["image"], view, mode)
        el["state_image"] = {s: local(u, view, mode) for s, u in el["state_image"].items()}
        nav = el.get("tap_action", {}).get("navigation_path")
        if nav:
            el["tap_action"] = retarget_nav(el, nav)
    card["visibility"] = [{"condition": "state", "entity": NIGHT, "state": "on" if mode == "night" else "off"}]
    return card


def home_nav(el, nav):
    if nav.endswith("/white-room"):
        return {"action": "navigate", "navigation_path": f"{DASH}/white-room"}
    # No Kitchen view yet: a tap opens the kitchen lights' dialog rather than a missing page.
    return {"action": "more-info"}


def mark():
    return {
        "type": "markdown",
        "text_only": True,
        # The invisible spacer fixes the sidebar's width on every view: the sidebar view sizes the
        # sidebar from its content (up to 380 px), and the markdown card strips inline styles. A full
        # sidebar keeps the drawing beside it inside the iPad's 1024 x 768 without scrolling.
        "content": '<img src="/local/bureau/spacer.svg" width="340" height="1" alt=""><br>'
        '<img src="/local/bureau/marks/mark-32px-disc.svg" width="32" height="32" alt=""> &nbsp; '
        '<b>BUREAU MÉTRIQUE</b>',
    }


def tile(entity, name, **extra):
    card = {"type": "tile", "entity": entity, "name": name}
    card.update(extra)
    return card


def sidebar_view(title, path, main, column):
    """The drawing in the main column and the readings in the sidebar, as the Atelier sheets lay them out."""
    for card in column:
        card["view_layout"] = {"position": "sidebar"}
    return {"title": title, "path": path, "type": "sidebar", "cards": main + column}


def home_view():
    column = [
        {"type": "heading", "heading": "The House", "heading_style": "title"},
        {"type": "weather-forecast", "entity": H["weather"], "name": "Outside",
         "show_current": True, "show_forecast": True, "forecast_type": "daily"},
        tile(H["thermostat_downstairs"], "Downstairs",
             features=[{"type": "target-temperature"}], features_position="bottom"),
        tile(H["thermostat_upstairs"], "Upstairs",
             features=[{"type": "target-temperature"}], features_position="bottom"),
        tile(H["speaker"], "White Room · music",
             features=[{"type": "media-player-playback"}], features_position="bottom"),
        tile(H["shopping_list"], "Shopping list",
             tap_action={"action": "navigate", "navigation_path": f"/todo?entity_id={H['shopping_list']}"}),
        mark(),
    ]
    pictures = [drawing("design/home-picture-elements.yaml", "home", m, home_nav) for m in ("day", "night")]
    return sidebar_view("Home", "home", pictures, column)


def white_room_view():
    lights = [
        ("filament", "Filament bulbs"), ("reading_lamp", "Reading lamp"),
        ("shelf_left", "Shelf, left"), ("shelf_right", "Shelf, right"),
    ]
    column = [
        {"type": "heading", "heading": "Home", "icon": "mdi:chevron-left", "heading_style": "subtitle",
         "tap_action": {"action": "navigate", "navigation_path": f"{DASH}/home"}},
        {"type": "heading", "heading": "White Room", "heading_style": "title"},
        *[tile(WR[k], name, tap_action={"action": "toggle"}, icon_tap_action={"action": "toggle"})
          for k, name in lights],
        tile(WR["speaker"], "Sonos",
             features=[{"type": "media-player-playback"}, {"type": "media-player-volume-buttons"}],
             features_position="bottom"),
        {"type": "markdown", "content": "**Room temperature**  \n—.— &nbsp; no sensor here yet"},
        mark(),
    ]
    pictures = [drawing("design/white-room-picture-elements.yaml", "white-room", m, lambda e, n: e["tap_action"])
                for m in ("day", "night")]
    return sidebar_view("White Room", "white-room", pictures, column)


def main():
    dashboard = {"title": "The House", "views": [home_view(), white_room_view()]}
    header = ("# GENERATED by scripts/build.py from entities.yaml and design/*.yaml. Do not edit by hand.\n"
              "# Stock cards only (no HACS). Drawings: Atelier PR #17, rounds 4 and 5 (see PROVENANCE.json).\n")
    text = header + yaml.safe_dump(dashboard, sort_keys=False, allow_unicode=True, width=120)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text() != text:
            sys.exit("config/dashboards/house.yaml is out of date: run python3 scripts/build.py")
        print("house.yaml is current")
        return
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
