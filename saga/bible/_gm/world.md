# THE UNKNEELING — World Bible

> *What is given can be taken. What is built is yours.*
> — the First Precept of the Emberwardens, carved over a door no one uses anymore

This file is canon. Anything invented during play that recurs goes into `saga/state/codex.md`, and wins over memory. Spoilers live in `arc.md` beside this file. This file is **GM reference, not reader content**: it names things the reader has not met yet, so the site build never renders it and no reader-safe file (`saga/` outside `_gm/`, `docs/`, `CLAUDE.md`, `README.md`, the skills) may repeat a name from it that the Chronicle has not spoken. The site's map is drawn from `saga/state/places.json`, which holds only places the page has named; the rest wait in §4a.

---

## 1. The premise in one breath

For three hundred years every knight of the Vaelmark has knelt at an Oathstone, sworn to the Crown, and risen with **the Grace**: strength past mortal limits, granted on the spot. At the Battle of Harrow Ford the Grace went out of every sworn knight on the field at once, for three heartbeats. Two hundred knights died in those heartbeats. Ser Darrow, Knight-Captain of the Ninth Lance, was turning to cover his flank when his left knee gave way under him. No blade touched him.

The Crown says the Grace left because the knights were faithless. The survivors are being rounded up to kneel again. Darrow was carried up the Thousand Steps to the House of Menders, where a surgeon rebuilt his knee with a strand of his own sinew and a thread of something older than the Crown.

Now he cannot kneel. And a knight who cannot kneel cannot be sworn, which means, for the first time in his life, he cannot be bound.

---

## 2. The two powers

### The Grace (given)
- Received by kneeling at an **Oathstone** and swearing the Oath of the Bended Knee. Every Oathstone answers to **the First Stone** in the Oathspire at Calden.
- Grants the **Oathsworn** immediate, enormous strength, speed and endurance. A squire sworn this morning can fight like a veteran by nightfall.
- It feels like warmth poured in from outside. Knights speak of being "full of Grace", of "the Crown's hand on my back."
- It can be withdrawn. Every knight knows this in the way people know they will die: true, and not to be thought about.
- Grace-sworn knights cannot see the Reckoning (below). There is nothing of their own to count.

### The Ember (built)
- The old power, from before the Crown. It is kindled by the body's own work, fed by what sustains it, and kept by discipline. It grows slowly and is never granted. Once built, no one can take it back.
- Its practitioners were **the Emberwardens**, a small order of knights and healers. One Warden was worth ten men, but a Warden took ten years to make.
- Three centuries ago King Aurel raised the Oathstones, and a thousand Oathsworn outmatched a hundred Wardens. The Wardens were declared heretics in **the Quenching**: their halls were burned, their script outlawed, their name made a curse ("ember-mad" still means a fanatic in the lowlands).
- One who has kindled the Ember can see **the Reckoning**, a script of pale light that shows the measure of a person: their Might, Vigor, Finesse and Resolve, the state of their Ember, the Arts they have earned. The Reckoning cannot be flattered and does not lie. (In story terms this is the LitRPG status screen. It is diegetic.)
- The Wardens' maxim, still spoken by Menders who don't know where it comes from: ***Time makes it possible. Proof makes it permitted.***

The tension of the whole saga lives in the gap between the two powers. The Grace is fast and borrowed; the Ember is slow and owned. Every shortcut in this world is real and tempting, and each one has a price that comes due later.

---

## 3. The Binding

Darrow's knee was not healed by Grace. **Maelis Vorne** took a strand from the sinew below his kneecap and wove it into the ruined joint with **emberthread**, a Warden art outlawed for three hundred years.

- *"It is made of you now. It will be exactly as strong as you make it, and not one hair stronger."*
- The Binding passes through a **soft season**. The thread loosens before it sets, and it is weakest at the very time the knee begins to feel strong. Knights who trusted the quiet have torn their Bindings and never walked right again. Maelis has seen it happen.
- The Binding is secured by **Seven Knots**. A knot is not tied by time; it is tied when the knee proves it. Each tied knot opens a new part of the world to Darrow (see `saga/bible/mechanics.md`).

| Knot | Name | What it proves |
|---|---|---|
| I | The Knot of Straightening | the leg can be made straight |
| II | The Knot of Walking | the stride is true again |
| III | The Knot of Standing | the leg bears load; the descent of the Thousand Steps |
| IV | The Knot of the Road | it can run |
| V | The Knot of Lightning | it can leap, land, sprint and stop |
| VI | The Knot of Turning | it can turn at speed: the movement that broke it |
| VII | The Knot of the Field | it is whole for battle |

When the saga opens, Knots I and II are tied.

---

## 4. Geography of the Vaelmark

```
              GREYWATER PEAKS
         Saint Ysolde's (House of Menders)
               │  the Thousand Steps
   SALTREACH ── THE LOWMARCH ─────── the river Wend ──► HARROW FORD ──► THE THORNWILD
   (coast)      (farms, mills,          │                                (forest clans)
                 Holloway road)         │       THE ASHEN FIELDS
                                        │       (grey waste where
                                     CALDEN      the Hollowed drift)
                                 (the Oathspire)
```

- **Saint Ysolde's, the House of Menders.** A hospice cut into a mountain shoulder above the cloud line: bell towers, hot grey springs, a cloister gallery, an infirmary hall with forty cots, a winch-cage for supplies, and below it all an undercroft older than the House. Reached only by **the Thousand Steps**, a switchback stair cut into the cliff (there are actually 1,117; Wren has counted). By ancient right, **no blade may climb the Steps while the sanctuary bell is rung.**
- **The Lowmarch.** River farmland, mill towns, grey stone villages, the **Holloway** road to the capital. The heart of the realm's grain and its levies.
- **The river Wend.** Cold and fast. It comes down out of the north (ch 10: upstream is north, Haskel lies downriver), past the marsh and its ring, with the Thornwild on its east bank (the clans' river line, then Harrow Ford), turns west across the Lowmarch with the river road on its north bank, passes the Wend landing (where the Holloway crosses it by a bridge on its way to Calden) and goes out west to a far coast the page has only mentioned. The site's map is laid out to the page's own travel times, 62 of its units to a day by ox-cart (`engine/atlas.py`): place new country by its journey.
- **Harrow Ford.** A broad shallow crossing of the Wend at the edge of the Thornwild. Standing stones on both banks. Where it broke.
- **The Thornwild.** Old forest beyond the Wend, home to the **clans** (Corrach, Haskel, the Nine Rivers and others). The Crown calls them raiders and witches.
- **The Ashen Fields.** A wide grey waste between the Wend and the hills, where nothing grows well and the **Hollowed** wander. The Crown says clan witchery made it so.
- **Calden.** The capital, white stone, a hundred bells. At its center the **Oathspire**, a tower of black glass and iron where the First Stone sits and King Aurel holds court.
- **Saltreach.** A coastal city of fog and smugglers, home to the **Lantern Market**, where anything can be bought, including names, writs and Warden script.

The realm's season follows the real one. The saga opens in autumn, with first snow on the Steps.

### 4a. Map to come (places not yet named on the page)

`saga/state/places.json` holds only places the Chronicle has named, because the site draws its map from it. These were removed from it until the page says their names; their map positions (the site's 400×300 map) are kept here so they go back exactly where they were. When the page names one, restore it to `places.json` with `on_page: true`, a `first_seen`, and a description the prose supports.

| id | name | kind | x | y | region |
|---|---|---|---|---|---|
| `saltreach` | Saltreach | city | 60 | 178 | `saltreach` |
| `ashen-fields` | The Ashen Fields | waste | 354 | 254 | `ashen-fields` |

### 4b. Beyond the map (open)

The Vaelmark is not the whole world; it is the whole world its people think about. Past its edges there are other lands and other folk, and this section is left open on purpose: nothing below is canon until the page says it, and any of it may be changed, grown or dropped as the story needs. Fill a heading in when a scene reaches for it, not ahead of time.

**Fixed, whatever gets filled in:**
- Received, not revealed, and no new plot (the Annals' doctrine): far lands are trade, travellers, words, goods, songs and weather, never a faction with an agenda, an invasion, a prophecy or an object of power.
- The realm has fought nobody but the clans in three hundred years (`age.peace`), so no land beyond the map has warred with it in living or written memory.
- Nothing east of the Wend: that side of the map is the arc's, and so is every region in §4. Before a far land touches a scene, check `saga.py arc pacing` and the beats it would sit near; the arc wins every conflict.
- Names from the palette, or a new palette line here when a far people first speaks on the page.

**Seeds (directions, not facts; use, change or ignore):**
- **Over the peaks.** Something behind the Greywater: a pass that closes with the first snow, and folk from the far side who come down now and then, to the autumn fair or to the Steps, with goods and little Vaelish.
- **Over the sea.** A land past the coast that the Vaelmark trades with and has never fought: a strange coin in a ledger, a sailors' word in the Lowmarch mouth.
- **South of Calden.** Country with its own accent, its own jokes about the north, and wine.
- **Where things come from.** A trade map for the loads on the Holloway: salt and oil from the coast, greys from Edgemoor, wool from the hills, and whatever else a scene finds a home for.

**How it grows:** when the page touches one of these, the touch becomes a `common` entry in `lore.md` (the usual pace: a tenth, and only when a scene needs it), a named place goes into `saga/state/places.json` (the build requires a map position: a far land goes at the edge of the site's map, toward where it lies), and the seed here is rewritten to say what is now true and what is still open.

---

## 5. Peoples and factions

| Faction | What they want | Where they stand at the start |
|---|---|---|
| **The Crown** (King Aurel the Evergreen, the Oathspire) | order; continuity; that nothing change | distant, absolute; the king has not been seen in public for nine years |
| **The Confessors** (Knight-Confessor Ser Aldric Vane) | to bring the "Faithless of Harrow Ford" back to kneel | hunting survivors; sending writs up the Steps |
| **The Menders of Saint Ysolde** (Mother Ione, Maelis Vorne) | to heal anyone who climbs the Steps; to keep sanctuary | sheltering the wounded; quietly afraid |
| **The Faithless** (the Harrow survivors) | the truth about the Three Heartbeats; to not be taken | scattered, wounded, frightened, angry |
| **The Thornwild clans** (Corrach and others) | to survive something the Vaelmark won't name | blamed for Harrow Ford |
| **The Lantern Market** (Saltreach) | profit; information | sells to everyone |
| **The Stonewrights** | — | long gone; they made the Oathstones; their ruins remain |

### 5a. The Lantern Market, from the inside (GM)

Saltreach's market is a fog with a price list. **The lamps** are its factors, one to a town along every road that matters, keeping an inn or a chandlery or a toll: they buy and sell, and they listen (the lamp at Coldmere is the innkeeper Hale, Rae Thorne's uncle; the taproom where the Confessors' list was read is the Market's ear on the Holloway). **The wicks** are its carriers: the ones who move what the lamps sell and see what the lamps cannot, under a true trade held for years, a carter, a bargeman, a drover. The best of them *keep the long road*: one route, decades, never a load lost. The Market's leash is debt, held by the lamp: a cart, a barge, a flock, paid for once and owed forever. Its rule is *a wick carries, never keeps*: never opens a load, never keeps a thing carried, never keeps a person; a wick who does is *a lamp left burning*, and the Market calls it home. Its trade: names (who is where, which the Confessors buy and the Faithless buy back), writs and seals true and false, Warden script (any scrap of the old strokes-and-dots, bought for a generation at prices that say somebody wants it badly ⟪gm: the Order buys to burn it; others buy to read it; a lay brother of Saint Ysolde's sold a page thirty years ago, from T8's hall⟫), and lately **cold crates**: iron-bound boxes that frost a cart-bed in midsummer, moving out from Calden's lower door and now up the Holloway toward the mountain houses ⟪gm: Oathstone shards; T1; the clerk in grey's shard under the House, b1.3⟫. The Market does not know what they are; it knows what they fetch, and it wants to know who is buying. The Crown tolerates the Market because the Confessors are its best customer; the Market sells to everyone because that is what a market is. Its elite is not a guild and has no sign: a wick is known to her lamp and to the wick who taught her, and to no one else. Rae Thorne is one (`_gm/characters.md`, thread 18): posted six years to the Steps, sent since midsummer for what the Order carries up them.

**The Confessors' list.** The list names the Faithless of Harrow Ford who have not knelt anew, captains first whatever their legs (the far cots, who can neither kneel nor answer, are not named); Benedek knelt anew before a Confessor's field-stone at the bell-house below the Steps on the road up, the heralds' mercy taken early, and says his oath at every bell, so the Order counts him sworn and he is not on it, which is why Marrant can Hollow him with no name on paper (b1.2).

---

## 6. Customs and texture

- **Kneeling is everything.** Knights are sworn kneeling, marry kneeling, are knighted kneeling, die (it is hoped) kneeling. "To bend the knee" is the common phrase for loyalty. "Stiff-kneed" is an insult meaning proud or traitorous. A knight who cannot kneel is a joke, a scandal, or a threat, depending on who is watching.
- **Lances.** Companies of sixty knights and their squires, numbered. The Ninth Lance was Darrow's. Nineteen of its sixty came back from the ford.
- **Bells.** The Vaelmark tells time, mourning and law by bells. The House of Menders rings the hours; the **sanctuary bell** (called *Old Mercy*) is rung only when the House claims protection.
- **The Hollowed.** Knights who have lost not just their Grace but their selves: breathing, walking, obeying simple commands, gone behind the eyes. Families are told that the Hollowed are victims of clan witchcraft. Many end their days in houses like Saint Ysolde's, on the far cots, where the novices are sent to feed them.
  - **How they behave (set 2026-11-17 with the reader's choice of 'hands and cold', confirmed the same day; every scene keeps to it).** *By daylight, or in good light,* a Hollowed only walks or stands: it drifts east, stops when something is in its way, does a plain thing it is told, and harms nobody (the far cots; the walker in the turnip field at noon). *In the dark* it turns toward living warmth and goes to it, around whatever is between, and when it reaches a person it takes hold and keeps hold. One alone in the dark is slow and three people can prise it off. Many together are a **Tide**, and a Tide in the dark drags down whatever it closes on. *The grip is cold:* flesh under the fingers goes white and dead-feeling, frost in the print of the hand, and comes back slowly or in part (kin to the frost the stones leave, never explained on the page before T4). A person pulled under a Tide dies of cold and weight. *It is never catching:* nobody becomes Hollowed by a touch; only the stones do that. *Light holds them:* a flame draws every face near it and they stand and stare as they stand by day, which is the truth under 'a lamp keeps it off', the lamp never let go out at the far cots, the clans' lamps at every door and the palisade fires. But a small flame gutters and dies in the cold that comes off many of them, so a lamp buys breaths and only a great fire holds a Tide, for as long as it burns. *Water:* they do not enter it; a river is a line, and a bridge or a ford's stones are the only ways over (why the clans ran for the ford). The Grace-sworn draw them first (planted in Book III as planned). Dawn ends it: with the light they are walkers again and drift on.
- **Warden script.** An angular script of strokes and dots, outlawed. Old doors and lintels in the House still carry it under the plaster.
- **Oaths and names.** Knights are "Ser" (all genders). Menders are "Sister/Brother"; the senior surgeon is "Mender". Clan people use given name plus clan ("Ilse of Corrach").
- **Swearing.** Common oaths: "Stone and Crown", "Bells take it", "Wend-cold" (meaning terrible), "kneel to that" (agreement, ironic among the Faithless).

---

## 7. (moved)

The table of what the common folk believe against what is true gave the twists away. It now lives in `arc.md` under `## beliefs`. Reader-facing material never comes from this file.

---

## 8. Tone

Grounded, northern, cold-weather fantasy: weathered stone, wet wool, bells, hot springs steaming in snow. Somber with real warmth and real jokes; the people in it are funny the way soldiers and nurses are funny. Magic is rare, costly and physical. Violence is fast, frightening and has consequences. Think the companions and moral weight of *Baldur's Gate 3*, the grit of *The First Law*, the patience and intimacy of *The Curse of Chalion*, the visible stats and progression of LitRPG, and the hard-won body of a sports comeback story that never once says "sports."

**The register moves by Book and by moment.** The baseline above holds for the whole saga; each Book sets its own register in `arc.md → bookN.tone` (printed in every brief), and each planned slot names a tone for what happens in it. Book I's hush belonged to the House, a sickroom under siege; it is not the saga's default. Joy, comedy and wonder are as much the realm as cold and dread, and a chapter that moves through three or four registers reads truer than one held at a single pitch.
