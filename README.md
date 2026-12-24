# Mise en Code

Recipes modelled as algorithms. Mise en Code is a single-file React app with flowcharts, a timeline, a cooking mode with timers, a Modernist-style card view, a week planner and a shopping list. It syncs through Google Apps Script, and Import Pro (on Railway) parses pasted recipes.

Live: https://jorcalde84.github.io/mise-en-code/

## Files

| File | What it is |
|---|---|
| `index.src.html` | **The app. Edit this one.** It opens on its own too, but slowly, because it compiles in the browser. |
| `index.html` | The fast build that visitors load. It's generated from `index.src.html`, so don't edit it by hand. |
| `build.mjs` | Builds `index.html` with the same Babel version and settings the browser used, so behaviour is identical. |
| `photos/`, `photos.py` | The recipe photos, and the script that prepares them. |
| `manifest.webmanifest`, `sw.js`, `icons/` | Let the app be added to the home screen and start even when the network is slow. |
| `CHANGES.md` | What changed in each release. |

## Publishing

GitHub Pages serves the `main` branch as it is, so the `index.html` in this repo is the live site. A push shows up there within a few minutes. No settings need to change.

## Making a change

- Edit `index.src.html`, by hand or with Claude. Never edit `index.html`, because the next build replaces it.
- Build it (Node 18 or newer), then commit and push both files together:
  ```sh
  npm install --no-save @babel/standalone@7.26.2   # once
  node build.mjs                                     # index.src.html → index.html
  ```
- For a quick check without building, open `index.src.html` directly. It behaves the same, but it starts slowly.

## Adding a recipe photo

Name the picture like the recipe, such as `Cola de Mono de la Pao.jpg`. Accents and punctuation don't matter. For more photos of a dish, add 2, 3 and so on after the name. Shorter names work too if you add them to the first list in `photos.py`. Then:

```sh
pip install pillow                      # once
python3 photos.py "folder of pictures"  # writes photos/ and the table in index.src.html
node build.mjs
```

The script frames a new picture on its centre. If the dish sits elsewhere, say where in the second list in `photos.py`, which can also crop a picture or leave it out. For a picture of people, give the area around their heads there, and the app frames them first.

If the recipe isn't written yet, add its word to `WAITING` in `photos.py`. The photo then appears by itself on the first recipe with that word in its name.

This repo and the site are public, and a picture stays in the repo's history even after it is removed. Only add pictures you took or are allowed to publish, and check who is in them.

## How sync works now

- **Every device saves to itself first**, instantly. Nothing is lost if the network drops.
- **Only the admin writes to the cloud.** A device writes only after it has read the cloud copy successfully, and it merges the two copies rather than overwriting:
  - Recipes merge one by one, and the newest edit wins.
  - A deletion is remembered for a year, so an old copy can't bring the recipe back.
  - The week plan, saved plans, cards, custom libraries and favourites each come whole from whichever side changed them last.
- A device also merges when it comes back online and when you switch back to the tab.
- **Guests** can browse, plan and build a shopping list, but their changes stay on their own device.
- **Status:** the dot on the menu button, top right, shows whether the device is synced, saving, offline or rejected. Hover over it, or open **Sync and settings**, to read the status.
- **Brand-new, empty cloud:** a device won't write to a cloud it can't read yet. Open **Sync and settings** and choose **Replace the cloud copy** once to fill it.
- **"Recipes set aside":** the first time a device syncs after this update, any recipe that exists only in that device's older saved copy isn't put back into the cloud. Usually that's because it was deleted on another device; the old version of the app dropped these too. The app keeps a copy, and **Sync and settings** shows **Put back** and **Discard** for it.

## What stays on each device

These are never sent to the cloud: running timers and your place in a recipe, the bin (30 days), recently used items, what you told Tidy up to leave, the language, light or dark, spoon sizes and the write key. "Cooked" entries are part of the week plan, so they do sync.

## Design rules, for anyone changing the look

The colours, sizes and spacing live in the `:root` block at the top of `index.src.html`.

- **Colour means heat.** Blue is cold (10 °C and below), yellow is gentle (40–95 °C, low to medium-low), orange is hot (96–189 °C, medium to medium-high) and red is fierce (190 °C and above, high). Green is for buttons and for what is selected, amber marks something missing or unsaved, and red text means delete.
- **One typeface, nine sizes.** Archivo at 12, 13, 14, 16, 18, 22, 28, 36 and 44 px. What you cook or shop from is 16 px or larger, dropping to 14 px only when many lanes share a narrow screen. 12 to 14 px is otherwise for labels.
- **Amounts are shown as you wrote them.** A converted weight always carries "≈". A pinch, a dash and "to taste" never become grams. An unknown weight is left blank, never 0.
- **One drawing.** The recipe page and the builder draw the same algorithm with the same code (`MecGraph`), so what you build is what you cook from.

## After publishing

1. Open the app once on each device you use, so each one merges its saved copy with the cloud.
2. Open **New → Paste a recipe**. The first line says whether the import service is online. If it isn't, check the Railway service, or enter the right address under **Sync and settings → Import service**.
3. Set your spoons under **Sync and settings → Spoons and cups**. The app starts at a 15 ml tablespoon and a 240 ml cup, as before. Australian spoons hold 20 ml.
