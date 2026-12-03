# The Line and the Hand

A side game, and one game: **the campaign**. Darrow and the company move on a small map; each fight is played as a hand of cards. Its missions retell the Chronicle, scene by scene; its road is a run of three battles with the cards he has found.

**It is not the Chronicle.** Nothing here is canon, nothing here reads `real/`, and nothing here writes to `saga/`. On the road the foes are a hired company made up for the game. Nothing won here goes on the sheet: an Art, a rank or a point of Might only ever comes from the Ledger.

**Played at https://bro2jo.github.io/leyenda/play/** (public, on the Chronicle's site, linked from none of its pages): the game alone, the whole screen of a phone, on the home screen if he puts it there, playable without signal. See "The game as an app" below.

The page with the notes, the cards, the sounds and the picture prompts is published (private) at https://claude.ai/artifact/QwnxGFmj8i8erJ24qwTWrP. To update it, build, then publish `game/dist/campaign/campaign.html` to that URL with the files listed in `game/dist/campaign/files.json`.

**There was a second page once**: the playtest page, where the rules and the screen were found before there was a campaign. It is retired. Everything it could do is in the game now (Settings has a Playtest section; the game's page carries the sound list, the cards, the icons and every picture prompt). Its page survives only as `test/bench.html`, the bare page the screen's own tests run on: nobody plays it and it is never published.

## The campaign

**The Chronicle, played.** Thirteen missions, from the morning at Harrow Ford to the night on the mill bridge, each set in a scene the page has shown. The prologue is the tutorial: he has the Grace and the sealed Arts for one hand, and loses them. After that his reach on the board follows the Knots the page has tied (a step, or none, in the House of Menders), and his cards carry the rank each Art had in that chapter.

It is laid **over** the rules and the screen and changes neither: `src/engine.js`, `src/ui.js` and `src/style.css` do not know it exists, which is why the bench can test them alone. The campaign wraps the functions the rules export, builds each mission's board on a normal battle, and decides for itself when a mission is won or lost.

| Path | What it is |
|---|---|
| `src/campaign.js` | The campaign's rules, no screen: its cards (an Art at each rank), its foes and ordeals, how a mission's board is built, the objective check, the fire's pack and the difficulty step, and the wording (a river "pulls", Ysra Tal is "she", cover is whatever the place has). |
| `src/missions.js` | The missions: map, who is there and what each can do, the deck, the aim, the lines before and after. **Reader-safe:** every name, place and quoted line is on the page already. |
| `src/campaign_ui.js`, `src/campaign.css`, `src/campaign.html` | The title, the mission list, the place cards, the fire, the telling afterwards, the objective under the board, the grounds on the board and behind a clash, the page with its settings and picture prompts. |
| `build_campaign.py` | Builds `dist/campaign/campaign.html` with its pictures beside it. Faces and places come from the site's small copies; a foe with no picture gets a drawn token, and the page lists those. The sergeant wears the captain's picture, the boy with the horn the pitchfork boy's and the Confessor's men a grey cloak's (`ALIAS`; the page says so beside each) until their own are filed. |
| `test/campaign.test.js`, `test/campaign.ui.test.js` | Every mission is well formed and a simple player can finish it; the fire, the difficulty step and the wording; the real page in a browser, the prologue played through by taps, and the fire bought from and put back to. |

```
python3 game/build.py                 # -> game/dist/campaign/campaign.html (the game), and the bench for the screen's tests
node game/test/campaign.test.js -v    # the missions' rules, and how a simple player fares in each
node game/test/campaign.ui.test.js    # the page in a browser (after the build)
node game/test/campaign.play.js 80    # how each mission plays: a planned, a careless and an idle player, eighty times each
```

**Its rules with the story.** The campaign retells; it never tells. It reads nothing from `real/` and writes nothing to `saga/`; a mission's outcome changes nothing anywhere, and one that goes wrong is played again. A mission is written only after its chapter is closed, from the chapter's own prose, never from `_gm/`: nothing the page has not spoken. **People, places and things stay canon; the fights need not** (his word, 2026-11-18). Most missions play a scene as the page tells it, and where that scene has no blow (the ford, the hall, the Steps, the road above Coldmere) the river, the stair or the cold is fought as a clash. A mission marked `tall` is a full company battle the page does not have (the levy in the inn yard, the grey cloaks at the fold, the dark riders at the weir): it uses only people and places the page has shown, says on its card that the page tells it otherwise, and says in its last line how the page has it. To add one after a chapter closes: a `CP.add({...})` in `missions.js`, any new foe in `campaign.js`, then both campaign tests.

**What it takes from the game.** It reaches into the game's screen for three things and no more, all on `window.__LH`: the curtain (a mission begins behind it, and the telling comes up under it), the card drawing, and the icons. Nothing the rules or the screen do depends on the campaign.

- **The fire.** Every star is a star to spend. A camp card costs twice its price in spoils; up to three make the pack, and a card can be put back for its stars. The pack goes into Darrow's deck in the missions marked `tall` and nowhere else, so the page's own scenes keep the page's deck. Cards that only pay spoils are not offered (`CP.SHOP`).
- **The menu and its places** (`campaign_ui.js`): the title is a main menu (go on, the journey, the road, the fire, the cards, the company, settings); the journey draws the missions as a road with a spur for each `tall` one; the company lists everyone who has stood beside him and what each lends, from the missions open so far; settings are inside the game (the campaign's difficulty, and the game's own animation, music and sound switches).
- **The road** is a run of the game itself from the campaign's menu, open once `c4c` is told (the Steps behind him): `CP.road` holds his latest campaign deck plus the pack, and the wrapped `LH.newRun` hands it to the game as the run's deck. The campaign steps back for it (`data-cp` comes off the screen, so the game's own end panel and words stand) and only adds a way back to the menu and keeps his best Renown (`P.road`).
- **How the missions are judged** (`test/campaign.play.js`, with the test players in `test/campaign.bots.js`). Three players go through each mission: one follows a sensible plan, one walks the same plan but plays cards at random, one only ends turns. A mission is in good shape when the idle player never wins, the careless one wins far less often than the planned one, the planned one sometimes loses or misses stars, and turns and health at the end are not the same every time. Rules that came out of it, and hold for every mission: **doing nothing never wins** (a test plays three idle games of each); **a blow that lands on their turn can cost something** (`on.struck`); **no two plays open alike** (each foe starts at a different place in his answers, each a point heavier or lighter, by the seed; `vary:0` on the prologue, which is a script).
- **Growing is done with cards** (`GROW`, `LEVELS`, `variant()` in `campaign.js`). Hollis, Ash and Wren earn marks in fights (one a fight, one more for a foe sent off; kept on the board as `G.earn` so a suspended board keeps them, and banked by the screen when a mission or a battle on the road ends). Marks buy ranks; each rank is placed by him on one card of that fighter's hand, and every copy of it becomes its second or third rank (`hew_2`, `hew_3`: the same card as data, with its numbers raised). The picks live with the progress (`P.grow`) and are applied to a fighter's deck at the start of every mission and every battle on the road (`growAll`). Darrow's own Arts rise only as the page raises them.
- **Words between friends** (`BONDS`). Each fight with someone standing beside him counts toward a bond with them: at three, their lent card comes already risen (the engine's own rule for a card lent twice, granted from the start); at eight, he starts with block beside them. The words kept on the company screen are verbatim lines from the page, and a test checks each against `saga/chronicle/`.
- **Decks in two layers** (`KIT`). Hollis, Ash and Wren fight from nine cards with a hand of three: the shared basics (`b_strike`, `b_guard`) under three cards of their own, which are the ones that take ranks. The kit is set at the start of a mission (unless the mission gives that fighter a deck) and for every battle on the road.
- **Combos** (`COMBO`, `eff()`). A card with an entry there wants something first (block already up, a foe Open or Pinned, a blow already struck this hand); when it has it, the wrapped `LH.play` plays its stronger twin (`hew_c`) and puts the plain card back in the pile afterwards, and the wrapped `LH.cardText` shows the twin's numbers with the word Combo. The card's own text states the condition, so nothing is hidden. Measured by `campaign.bots.js` with `MODE.cards`: a combo should fire in roughly a third to a half of its plays (one that fires nine times in ten is only a bigger number).
- **Darrow's Arts by mission.** Book I's decks carry the ranks the page printed in each chapter. From Book II the page stops printing them, so a deck carries what the sheet held the week the mission retells: ask the engine read-only (`darrow.compute(cfg, rules, asof=darrow.d('<the Saturday>'))['sheet']['arts']`). An Art's card is `ranks('c_<name>', '<art picture>', …)` in `campaign.js`, one entry per rank; its picture is the site's small copy, listed in `build.py → SITE_ART`. Arts on his sheet that no retold day carries yet are `CP.NOW`: they go into his deck on the road (`roadDeck`) and count as found once the road is open, until the mission that first retells a day he had them lists them itself (then take them out of `NOW`). Now: Morning's Counsel I (19 November; card field `counsel`: the rest of the hand set aside and a fresh one drawn, lent cards kept, no Inspiration, once a battle) and The Wicket Gate I (18 November; deals 5 and marks). Both belong in Chapter 7's mission when it closes. Tell-Reading is now Insight and the Shadow-Step Footing: when they come, their cards are `t:'eye'` and `t:'foot'`.
- **The ground.** A map is seven rows of six letters, and the letters are only how it is stored; what a tile *is* comes from `LH.ground(G,x,y)`: a kind (`wall`, `deep`, `cover`, `slow`, `door`, `road`, `open`), a name and what it does. The engine knows the road's maps; `campaign.js → PLACE` names each mission's theme (in the hall `~` is the cots, in the court the wall, on the Steps the drop). The screen draws by kind (`ui.js → buildBoard`, `style.css → ground you can read`): a wall has a dark top and a lit face on its south side unless the wall goes on, and shades the tile below; deep ground has a rim where it meets land; cover wears a shield, a stretch of slow ground one 2. A mission's `labels` caption its named tiles (`[x, y, caption, full name, what it is]`). A tap on bare ground shows the name and the rule. A new theme needs a `PLACE` entry and, if its cover or doors should look their own, a rule in `campaign.css → each place's ground`.
- **A mission's own rule** lives in its hooks and its state `S`, and shows itself in two places: the top bar (`top`) and a chip under the bars where a hand is played (`chips`). *The Binding* counts weeks and the knee's swelling (a Step swells it, a week or the Mender's hand, hook `tended`, brings it down, a fourth floods it). *The Wicket* has two goals, both needed: the wicket shut by his hand of cards before those lending him a shoulder are all put down (one each turn it stands open, in the order `beside()` gives), and the bell rung before the two inside reach the stair. *Your Road* was retired: a puzzle with no cards in it; its line opens the Yard's card, and the fire card it gave comes at twelve stars now.
- **Luck.** Two places, both where he can see it coming. *The draw:* from the Wicket on, his deck is three plain cards deeper than the page's list (`DEEP`; the two commonest cards of his that are not Arts), so he no longer sees every card every second hand and a good one is luck. `campaign.play.js` prints each mission with luck held to one side (the pile put in best or worst order before each fight, the deck's cycle kept), and a test holds the line that bad draws lose more often than good ones. Three extra was the measure: with six, the missions were simply too hard. *A find:* what it holds is drawn from its `pool` by the seed when someone reaches it.
- **Things to reach** (`M.finds`, or `finds` inside a `world`). A marked tile gives whoever steps on it a card to the top of a pile, a little health or an Inspiration. Each is said aloud, shown in the telling, and worth a star at the fire once.
- **A map longer than the board** (`M.world`: the rows of the whole ground, and its finds). The engine's board stays six by seven; `march()` moves the view when the rearmost of the company has come on far enough, drops what is left behind, and sets down the foes and finds that come into sight. The Thousand Steps are the first: twenty-one rows.
- **Suspend and resume** (`lh-suspend` in the browser). Whenever it is his move and no clash is open, the screen saves the board as it stands; the menu offers to pick it up again, and the wrapped `LH.newRun` hands the saved board back to the game through the same door a new mission uses. A clash is not saved mid-hand: he comes back to the board before it.
- **Cards are found.** Each mission told leaves one card on the fire's shelf (`CP.GIFT`), shown on the telling afterwards; star totals open the last three (`CP.STARGIFT`). The cards screen is the collection: his own cards at their latest rank, the Grace's as sealed, what each friend lends, the shelf with a place for each card still to find, and the rules he has met.
- **He is told what is happening.** `CP.news(id)` works out what is new in a mission from the missions themselves (who is beside him, an Art new or risen, his body, a rule that begins, a foe and its habit), so it cannot drift from them; the place card lists it. Over the board the screen says who is with him, the story's beats (a mission's own `good` and `hurt` lines), and a rule the first time it matters (`CP.TIPS`, each once ever). A join is worded as "is with him here", never as joining the company: when someone joins is the page's to say.
- **The three larger fights have more than one kind of man,** all from things the page has: the levy's horn and the pitchfork in the yard, the grey cloaks' lymer and the list at the fold, a rider who gives the word and one in mail at the weir. One in each makes the others strike harder (`rally`), named for the mission (`M.rally`).
- **Difficulty** is the campaign's own switch on its page (`data-cplevel`, kept with the progress): a step either way on what a foe deals and how long a man stands. An ordeal's length is the page's and does not change. The game's own difficulty switch would start a run of the game, so the campaign page does not carry it.
- **Decks.** The Far Cast, learned in Chapter 3, is in his deck from the road on. Hammerfall and the Long Road join at the Far Bank (`c7`), the first mission told after his sheet held them.

Pictures for the campaign are filed like the game's, under the names on the campaign page: `sergeant`, `pitchfork`, `hornboy`, `greycloak`, `lymer`, `guest`, `darkcoat`, `rider`, `walker`, `brother`, `ysra-tal`.

**Still to do:** the three tales as side missions; the pictures above; progress that follows him from the phone to the computer (it is kept in one browser); a preparation step before the larger fights; a turn taken back whole; the balance, which so far only a test player has felt (it finishes the yard 23 times in 30 with the page's deck, 25 with a pack).

## Where things are

| Path | What it is |
|---|---|
| `src/engine.js` | The rules, with no screen: maps, foes, cards, the clash, the enemy's turn, the camp. Every card is data, and its text is generated from that data. The balance knobs are the `T` object at the top. |
| `src/ui.js` | The screen and the sound: the map, the card table, the camp, the animations, the curtains between scenes, the music. It only shows and paces what the engine decides. The list of sounds (`SFX`) and the one set of drawn icons (`IC`) are here. |
| `src/style.css` | The look. |
| `test/bench.html` | The bare page the screen's tests run on (once the playtest page; it still carries the early design notes and the research that shaped the rules). |
| `art/figures/`, `art/tokens/` | Pictures made for the game alone: a cut-out full figure for the clash and a square portrait for the map, one figure for a foe (its token is cut from it unless one is filed). `art/cards/`: a card's own picture, by the card's id. |
| `sfx/` | Sounds made for the game, one file a sound, named as the list names it. |
| `music/` | Background music: `map` plays under the map and the camp, `clash` at the card table. |
| `tools/file_art.py` | Files a picture (a clash figure, a map token, a card's picture), a sound or a music track under its proper name. |
| `tools/prompts.py`, `art/PROMPTS.md` | Every picture the game still wants, as a prompt that stands by itself, in order of how much he will notice it. The table is in the script; it writes the file and the prompts section of the game's page, and refuses a prompt over 150 words or one that uses a word an image model may not know. |
| `art/cards/` | Pictures for cards, 4:3, one a card, named by the card's id. |
| `build.py` | Puts it together into `dist/` (not kept in git). |
| `test/` | `engine.test.js` (the rules), `ui.test.js` (the real page in a browser), `flicker.js` (counts what is rebuilt on screen: it should be nothing), `playtest.js` (a test player that looks ahead, and its report), `worth.js` (what each camp card is worth to that player, on every core), `try.js` (one balance setting, one line), `bots.js` and `sweep.js` (balance). |

Pictures of Darrow, the company and the Arts are not copied here: the build takes the small copies the site already keeps in `saga/art/thumbs/`. The game's foes never go in `saga/art/`, which is for what the Chronicle has shown.

## Build, play, test

```
python3 game/build.py                 # the game (dist/campaign/), the app (play/ and dist/play/) and the bench (dist/bench/)
node game/test/play.ui.test.js        # the app on phone screens: fills the screen, no button out of reach, opens with no signal
node game/test/engine.test.js         # the rules: every card does what it says, 4,000 random games, the bots
node game/test/ui.test.js             # the screen: needs the build first, and Playwright
node game/test/playtest.js            # a look-ahead player plays 300 runs and reports how hands and battles went
node game/test/worth.js 150 1         # what each camp card is worth to that player: runs each, level (1 is Hard)
node game/test/try.js '{"pressUp":3}' 80 3   # one setting of T, measured: runs, rounds a clash
node game/test/sweep.js               # try balance settings against both test players
node game/test/flicker.js             # after a build: what a tap or a card play rebuilds on screen (should be nothing)
```

Open `game/dist/campaign/campaign.html` in a browser to play the build. Settings, inside the game, has the Playtest section: every mission open, every card at the fire, ten stars, a rank for each fighter, the road with every camp card or with clashes of three rounds.

## The game as an app

`build_campaign.py → play()` writes the same game a second way: **`game/play/`**, one page with nothing on it but the game, kept in git. `engine/build_site.py` copies it to the site's `/play/` and lays `music/` and `sfx/` beside it, and passes every line a player can read through the site's two walls first (real-world terms, the GM blocklist); `ship` runs `game/build.py` whenever anything under `game/` changed. `game/dist/play/` is the same thing with its sounds, to open and test.

| File | What it is |
|---|---|
| `src/play.css` | The phone's layout, only on that page (`html.app`): the game is the whole screen, the page never scrolls, the notch and the home bar are left clear. The board is always whole and what he can do stays at the bottom; in a clash the stage gives way on a short phone and the hand and tray stay put; a mission's card, the telling afterwards and the road's camp keep their main button under the thumb. Music, sound and the way out are three round buttons at the top right. The mission's rule folds to a line and a tap opens it. |
| `src/app.js` | What a phone needs and the game does not know: keeps the page for when there is no signal (registers `sw.js`), offers the home screen or the full screen from the menu (`window.__APP`), keeps the screen awake, stops the long-press menu and the two-finger zoom. |
| `play/manifest.webmanifest`, `play/icon-*.png`, `play/apple-touch-icon.png` | Written by the build: standalone, upright, its own icon (him in the high guard). |
| `play/sw.js` | Written by the build, stamped with what it holds: the page newest-first, pictures and sounds from the kept copy, the music fetched in the background and served in the pieces a player asks for. |

On an iPhone, full screen means the home screen (Safari → Share → Add to Home Screen): the menu says so and shows the steps. The home-screen copy keeps its own progress, apart from Safari's. On Android the menu offers the phone's own install, or plain full screen. On the phone nothing he taps is under 34 px (the top buttons, the Settings switches, the links, the reach switch), a note over the board has one place per screen (`campaign_ui.js → pump`), and held sideways the page asks to be turned upright. Leaving a mission takes two taps everywhere now: the first asks. When a foe breaks the phone gives one short buzz (`ui.js → buzz`, Settings → Vibration; Android's browsers only, an iPhone's has no way to).

## When he sends a picture or a sound

```
python3 game/tools/file_art.py figure pikeman  PICTURE [--preview DIR]   # chroma screen keyed out the Wardrobe's way, 2:3
python3 game/tools/file_art.py token  pikeman  PICTURE                   # square, for the map: only for what has no figure, or to outrank the head the build cuts from one
python3 game/tools/file_art.py card   b_strike PICTURE                   # a card's picture, cut to 4:3; every rank and combo of the card wears it
python3 game/tools/file_art.py sound  battle_won FILE                    # by its name in the game's list
python3 game/tools/file_art.py music  map FILE                           # map (the map and the camp) or clash (the card table)
```

A picture's name is who it shows: `pikeman`, `swordsman`, `crossbowman`, `skirmisher`, `shieldbearer`, `bannerman`, `captain`, or `hollis`, `ash`, `wren` for the company's clash figures. A sound's name is one of the names in the page's "Sounds to make" table; the tool refuses any other. Then build, run both tests, publish, and ship. The page marks what is made and what is still to make by itself.

A figure is one picture: the build cuts its map token from its head (`build.py → head`), and a token filed by hand outranks that. After filing, `python3 game/tools/prompts.py` drops the picture from the list of what is still to make.

Made so far: every picture in `art/figures/`, `art/tokens/` and `art/cards/` (`python3 game/tools/prompts.py` names them and lists what is left), the sounds `battle_won` and `run_won`, and both music tracks.

## The game in one page

- **The map.** Six by seven. Wood and fords cost two steps; wood gives cover. Footing beats Blade beats Cast beats Footing. One of the company with a friend right behind him can fall back through that friend to the open tile beyond: straight back, one friend, the whole move. The foes cannot.
- **The company.** Darrow's deck is the sheet: one card for each Art, plus Strikes and Guards. Hollis, Ash and Wren have small decks of their own. Rae does not fight: three times a battle she tends a friend beside her, and a fighter beside her is lent her hand (its strength follows the Tether's stage).
- **A clash.** One hand, played on that fighter's breath; then the foe answers once. Start a fight against the tree yours beats, land a hit, and he is Broken: his answer is halved. From two tiles Darrow throws on one less breath, and most foes cannot answer at all. Friends placed to help lend a card. Block left over stays as guard through the enemy's turn, and guard that holds a blow strikes back.
- **The foes.** Each has one habit: the pikeman braces, the shieldbearer is Tough, the skirmisher answers in a flurry, the crossbowman's bolt leaves a Wound, the bannerman makes the others strike harder, the captain enrages at half health and holds his ground until someone comes near.
- **The clock.** The captain holds his ground until someone comes near, his men are thinned, or turn 8. A battle not won by turn 30 is lost at nightfall.
- **Between scenes.** A curtain crosses the screen with the name of what comes; a tap sends it on. Measured at full speed: about 1.2 s from Engage to a hand you can play, 0.9 s a card, 1.6 s for his answer and the way back to the map, 1.3 s to the next ground; Quick halves all of it.
- **The camp.** Every man felled pays a spoil, one more if Darrow's own hand felled him. Between battles: five cards on offer from a pool of eighteen, one of each; mend; hone a Strike or a Guard; leave a card behind. Spoils kept count toward Renown, as does each turn under 10 in a battle won.

## Balance, as last measured

Three test players on Standard, one hand a clash: the one that looks ahead (`playtest.js`) wins about 93% of runs; the sensible but careless one (`bots.js`, "fair") about 40%; the one that only chases the captain about 35%. Most losses are on the third ground. With three rounds a clash the look-ahead player wins about 60% and the careless one about 28%. Gentle and Hard move every foe's strength: the look-ahead player wins about 77% on Hard.

What the look-ahead player taught, and what was changed for it: a free throw from two tiles was worth 39 points of win rate (now one a battle); Broken used to cancel the answer (now halves it); unlimited tending rewarded stalling (now three a battle); fleeing could draw a battle out for ever (now nightfall on turn 30); no camp card was clearly worth buying and Hammerfall was dead weight (the pool is eighteen stronger cards; taking Hammerfall out now costs 6 points on Hard). Falling back through a friend changed nothing on Standard and was worth about 8 points on Hard, so Hard's foes strike 2 harder than Standard's (`T.levelAtk`); `T.fallBack: 0` switches the rule off for measuring.

`worth.js` cannot see the worth of a card that pays spoils or mends: it plays with no camp. These are bots, not him: the numbers that matter are in `T`, and `try.js` and `sweep.js` show what moving them does.
