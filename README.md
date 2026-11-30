# Home dashboard

The Home Assistant dashboard for the spare iPad (5th gen, iOS 16.7) that hangs in the kitchen by the
mantel. The look is Atelier's Bureau Métrique design (atelier PR #17, rounds 4 and 5): the house drawn as
an architect's first sketch, each room lit in crimson pencil when its lights are on, the readings beside
it in Source Serif 4 and IBM Plex Mono. Stock cards and a theme only: no HACS.

Home Assistant runs as a container on the Folio Raspberry Pi 5 at `http://folio.local:8123`
(Core 2026.11.3). Its `/config` lives on the Pi outside Git; this repository holds what we add to it.

## What is here

| Path | What |
|---|---|
| `config/themes/bureau.yaml` | Themes **Bureau Day** (ink on paper) and **Bureau Night** (paper on ink). Crimson only for a lit light. |
| `config/www/bureau/` | Drawings (day and night sets per view), fonts (OFL) and `fonts.css`, the house mark. Copied from Atelier; see `PROVENANCE.json`. |
| `config/packages/bureau.yaml` | `binary_sensor.bureau_night` (sun below horizon) and the automation that switches the theme. |
| `config/dashboards/house.yaml` | The dashboard: Home and White Room views. **Generated**: edit `entities.yaml` or `scripts/build.py`, not this file. |
| `config/configuration.snippet.yaml` | Keys to merge into the Pi's `configuration.yaml` (packages, themes, the dashboard and the font resource). |
| `config/packages-pending/ipad_charging.yaml` | Keeps the iPad between 30 % and 80 % through a smart plug. Not installed until the plug exists. |
| `entities.yaml` | Every entity id the dashboard uses, with whether it has been checked against the live Home Assistant. |
| `design/` | Atelier's picture-elements sketches, the source of the overlay placements. |
| `tests/` | A throwaway Home Assistant with stand-in entities, and a script that screenshots the dashboard at iPad size. |

## Change it

```sh
python3 scripts/build.py     # regenerate config/dashboards/house.yaml after editing entities.yaml
python3 scripts/check.py     # offline checks (also run in CI)
```

Render on a local Home Assistant (needs `pip install homeassistant==2026.11.3` and Playwright):

```sh
python3 tests/render.py "$(which hass)" render/   # screenshots of both views, day and night, lit and unlit
```

## Install on the Pi

1. Read the real entity ids and set them in `entities.yaml` (status `checked`), then `python3 scripts/build.py`.
2. In Home Assistant, create the light groups the dashboard expects (Settings > Devices > Helpers >
   Group > Light group): `light.white_room` (every White Room light), `light.white_room_filament` (the five
   Hue filament bulbs), `light.kitchen` (the seven spots). The bookshelf plugs stay switches.
3. Copy `config/themes`, `config/packages`, `config/dashboards` and `config/www/bureau` into the Pi's
   `HA_CONFIG_DIR`, merge `config/configuration.snippet.yaml` into its `configuration.yaml`, run the
   configuration check, and restart Home Assistant.
4. Make a non-admin user for the iPad (fewer header buttons), with its theme set to "Backend-selected", so
   the night automation drives it.
5. On the iPad: open `http://folio.local:8123/dashboard-house/home` in the companion app (or Safari, added
   to the Home Screen), auto-lock off, Guided Access on.

## Rules

- No HACS unless Loïc adds it. No AI image stands in for a drawing.
- Crimson `#9c2839` marks a lit light and nothing else (`scripts/check.py` enforces it in the themes).
- Room views follow the house rule only: no room colour wash (Loïc, 30 Nov 2026).
- Drawings are Atelier's masters, copied unchanged with their hash. A new drawing is a new Atelier round.
- Never commit tokens, `secrets.yaml` or the Pi's `/config`.

## Known gaps

See the open issue for the current list. In short: the entity ids are assumed; nothing has run on the
iPad or Safari 16 yet; the Home drawing's room labels ("ON 8/8") are baked into the lit overlays, so they
show the full count whenever a room's group is on; the Sonos tile features did not render with the
stand-in player and need checking on the real one; the Home sidebar runs a little below the fold.
