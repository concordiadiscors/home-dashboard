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
2. The five White Room filament bulbs and the seven kitchen spots are already grouped as Hue rooms:
   `light.white_room_white_room` and `light.kitchen_kitchen` (read from the live Home Assistant on 3 Dec
   2026, house#29). Create only `light.white_room` (every White Room light) in Settings > Devices >
   Helpers > Group > Light group. The bookshelf plugs stay switches.
3. Copy `config/themes`, `config/packages`, `config/dashboards` and `config/www/bureau` into the Pi's
   `HA_CONFIG_DIR`, merge `config/configuration.snippet.yaml` into its `configuration.yaml`, run the
   configuration check, and restart Home Assistant.
4. Set up the wall iPad as below.

## Wall panel (kiosk) on the spare iPad

The spare iPad is a 5th-generation iPad (iPad6,11, 2017) on iOS 16.7, with the Home Assistant app installed.
It stays on the dashboard all the time; nothing here needs HACS.

1. **A user of its own.** In Home Assistant, Settings > People > add "Wall iPad", login allowed, not an
   administrator. Log the app in as that user. A non-admin sees no settings, so a guest cannot change anything
   from the panel.
2. **Only this dashboard.** Logged in as that user on the iPad, open the profile page: set the default
   dashboard to "House", the sidebar to "Always hidden", and the theme to "Backend-selected", so the
   sunset automation switches day and night.
3. **Always on.** iPad Settings > Display & Brightness > Auto-Lock > Never. Turn off notifications and
   Night Shift for the panel; keep True Tone off so the paper colour stays paper.
4. **Locked to the app.** Settings > Accessibility > Guided Access on, with a passcode. Open the Home
   Assistant app and triple-click the top button to start it. The iPad then stays in the app until the passcode
   is entered. The mount hides the home button, so the top button is the only way out.
5. **Power.** The charger runs through a smart plug; `config/packages-pending/ipad_charging.yaml` keeps the
   battery between 30 and 80 % from the app's battery sensor. Install it once the plug is paired.

What stock Home Assistant cannot hide: the thin header with the view tabs and the menu buttons. The tabs are
useful (Home, rooms); hiding the rest would need the kiosk-mode plugin from HACS, which is off the table unless
Loïc adds HACS.

## On the Mac and the iPhone

One dashboard serves every screen. The sidebar views reflow on their own: on the Mac the drawing grows beside
the readings; on an iPhone (under about 600 px wide) the readings stack under the drawing. Phones get a
portrait version of each drawing (Atelier round 6), shown with a stock `screen` visibility condition, so the
lettering and tap targets stay large enough. Checked in Chromium at 390 x 664 and 1440 x 820 with the
landscape drawings (2 Dec 2026); not yet on a real iPhone or Mac Safari.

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
