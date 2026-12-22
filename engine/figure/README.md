# The figure

Darrow, drawn live on the Wardrobe's stage (`darrow/wardrobe.html`) in the pieces chosen in the Forge. Everything on him is made by code: no picture and no model was drawn by hand or bought. The painted looks are still the finished pictures; the figure shows a choice before it is painted.

## The parts

| Where | What |
|---|---|
| `sculpt/` | Python that makes the parts: the body (`human.py`, `people.py`), the head and its painted skin (`head.py`), hair and beards (`hair.py`), clothes cut from the body and draped (`tailor.py`, `basics.py`, `coats.py`), boots (`limbs.py`), cloaks (`cloaks.py`) |
| `parts/` | what it makes: a gzipped mesh each (`.bin`) and three painted skins (`.webp`). Only the skin that shows is in them: nothing is made under the clothes |
| `src/` | what draws him in the browser (three.js): the skeleton and faces (`rig.js`), poses (`poses.js`), the materials (`mats.js`, `detail.js`), cloaks and skirts that move (`cloth.js`), the room, its lights and its lens (`stage.js`), what each piece wears (`pieces.js`), stools and posts (`props.js`), the whole (`figure.js`) |
| `poses.json` | how he stands, one entry per pose of the Wardrobe, by its id |
| `dist/` | the one script the page loads (`figure.js`) and the pieces it can wear (`has.json`). Kept in git, so the site builds without node |

`engine/build_site.py` publishes `dist/figure.js` and `parts/` under `figure/`, and puts the poses on the page. It stops if the figure can wear a piece the page does not show: **a pose, a face or a garment for a hidden piece never goes in here before the piece opens.** `engine/site/forge.js` fetches the figure once the page has settled, tells it what is chosen, and says in a line what he cannot wear yet. A browser without WebGL 2, or one saving data, keeps the paintings.

## What he can wear

`dist/has.json` is the list. Not made yet: most of what he holds, the small extras, Ash and Rae, the heavier armour, and the other poses. A piece he cannot wear is named under the stage, never left out in silence.

## Changing it

- **The script** (`src/`): copy `package.json`, `build.mjs` and `src/` to a folder outside the repo, `npm install && npm run build` there, and copy its `dist/` back.
- **A part** (`sculpt/`): Python 3.13 with `numpy scipy numba pillow bpy==5.3.1`, and the assets of the npm package `ara3d-data@1.4.0` (`npm pack`, unpack it, set `MH_ASSETS` to its `package/assets`). Then, from `sculpt/`: `head.py darrow|shaven|teeth`, `basics.py shirt|trousers|tucked`, `limbs.py shoes|riding`, `coats.py jerkin|gambeson|hauberk|drover`, `cloaks.py blanket|moss|fur|midnight|mantle`.
- **A new garment**: make its part, name its materials in `pieces.js → SLOTS_OF`, and add it to `WEAR` under its category and its id in `engine/wardrobe.json`. A new colour of a cloak he has is a line in `DYES`.
- **A new pose**: an entry in `poses.json` under the pose's id: where the hips are, where each hand and foot goes and which way it faces. The limbs find their own way there.
- Build the script, then `python3 engine/darrow.py ship -m "Wardrobe: …"`.

## Whose work it stands on

The body he is sculpted from is MakeHuman's base mesh, shapes and skeleton, released CC0 1.0 (public domain), taken from `ara3d-data@1.4.0`. (`makehuman-data` on npm is AGPL: never use it.) The script includes three.js 0.180.0 (MIT, © three.js authors).
