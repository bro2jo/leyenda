// What each piece is made of: its parts (files under parts/), and the cloth, leather and metal each part's slots are cut from.
const LINEN = {tex: 'linen', a: '#a3967d', b: '#cdc1a6', rough: .86, sheen: .25, tile: .055, bump: .9, wear: '#8b7a5e', wearAmt: .5, cav: .5};
const QUILT = {tex: 'linen', a: '#8d7f66', b: '#b9ab8d', rough: .9, sheen: .3, tile: .05, bump: .9, wear: '#6f6049', wearAmt: .8, cav: .5};
const HORN = {tex: 'leather', a: '#4a3826', b: '#7a6248', rough: .42, tile: .03, bump: .4};
const WOOL = {tex: 'wool', a: '#3a2a1c', b: '#5a4430', rough: .95, sheen: .5, tile: .07, bump: .9, wear: '#7d6547', wearAmt: .7};
const STRAP = {tex: 'leather', a: '#33200f', b: '#5a3a1f', rough: .5, tile: .10, bump: .8, wear: '#8a6238', wearAmt: .9};
const IRON = {tex: 'steel', a: '#6d665c', b: '#8c8578', rough: .42, metal: 1, tile: .05, bump: .5};
const STEEL = {tex: 'steel', a: '#9a9a9a', b: '#c3c2bd', rough: .26, metal: 1, tile: .14, bump: .55, wear: '#6d665e', wearAmt: .5, cav: .4};
const MAIL = {tex: 'mail', a: '#6f6c68', b: '#a5a19a', rough: .36, metal: 1, tile: .058, bump: 1.5, wear: '#5a4a3c', wearAmt: .4, cav: 1};
const JERKIN = {tex: 'leather', a: '#3a2312', b: '#6b4526', rough: .48, tile: .13, bump: 1, wear: '#a07446', wearAmt: 1};
const COAT = {tex: 'wool', a: '#4a321d', b: '#6e4d2e', rough: .96, sheen: .55, tile: .075, bump: 1.1, wear: '#8d6d48', wearAmt: .8};
const BOOT = [{tex: 'leather', a: '#38220f', b: '#6a4524', rough: .50, tile: .12, bump: 1, wear: '#9a7145', wearAmt: 1}, {tex: 'leather', a: '#4a2f18', b: '#7a5531', rough: .6, tile: .10, bump: 1, wear: '#a37c4d', wearAmt: 1}, {}, {tex: 'leather', a: '#1d130b', b: '#38261a', rough: .8, tile: .05, bump: .6}];
const BLACK = BOOT.map(s => ({...s, a: '#0d0c0c', b: '#221f1d', wear: '#4a443e'}));
const q = (m, ...r) => ({...m, quilt: r});
export const SLOTS_OF = {
  shirt: [LINEN, HORN], trousers: [WOOL], 'trousers-tucked': [WOOL], belt: [STRAP, IRON], 'boots-worn': BOOT, 'boots-shoes': BOOT, 'boots-riding': BLACK,
  jerkin: [JERKIN, {tex: 'leather', a: '#6d5232', b: '#947348', rough: .7, tile: .03, bump: .5}, {tex: 'steel', a: '#6b5535', b: '#927a50', rough: .45, metal: 1, tile: .05, bump: .4}],
  gambeson: [q(QUILT, 1, 26, .0062, -.02), q(QUILT, 2, 11, .0055, 0), HORN, QUILT], 'gambeson-skirt': [q(QUILT, 1, 26, .0062, -.02)], 'belt-gambeson': [STRAP, IRON],
  hauberk: [MAIL], 'hauberk-skirt': [MAIL], 'belt-hauberk': [STRAP, IRON],
  drover: [COAT, {tex: 'leather', a: '#5a4630', b: '#a08a66', rough: .4, tile: .03, bump: .4}, {tex: 'wool', a: '#5b4730', b: '#836a4b', rough: .95, sheen: .4, tile: .07, bump: .9}], 'drover-skirt': [COAT], 'drover-cape': [COAT, , , {tex: 'linen', a: '#b9a272', b: '#d9c698', rough: .6, tile: .02, bump: .3}],
  'cloak-blanket': [{tex: 'wool', a: '#5f5d58', b: '#8a8780', rough: .97, sheen: .5, tile: .10, bump: 1.25, wear: '#a19d94', wearAmt: .6}], 'cloak-blanket-top': [{tex: 'wool', a: '#5f5d58', b: '#8a8780', rough: .97, sheen: .5, tile: .10, bump: 1.25, wear: '#a19d94', wearAmt: .6}, {tex: 'wood', a: '#3b2817', b: '#6a4a2c', rough: .6, tile: .05, bump: .6}],
  'cloak-moss': [{tex: 'wool', a: '#262c1d', b: '#40472f', rough: .96, sheen: .6, tile: .075, bump: 1, wear: '#5a5f45', wearAmt: .6}], 'cloak-moss-top': [{tex: 'wool', a: '#262c1d', b: '#40472f', rough: .96, sheen: .6, tile: .075, bump: 1, wear: '#5a5f45', wearAmt: .6}, IRON],
  'cloak-fur': [{tex: 'wool', a: '#38261a', b: '#57402c', rough: .97, sheen: .6, tile: .085, bump: 1.1, wear: '#6f5640', wearAmt: .6}], 'cloak-fur-top': [{tex: 'wool', a: '#241810', b: '#3a2a1d', rough: 1, tile: .08, bump: 1}, IRON],
};
export const DYES = { // the same cut of cloak in other wools
  midnight: ['#10141f', '#222a3d', '#39425a', IRON], ember: ['#3a1410', '#5e231a', '#7a3a2a', {tex: 'steel', a: '#6e4e22', b: '#a57b3b', rough: .38, metal: 1, tile: .05, bump: .4}], mantle: ['#0e0e10', '#232327', '#3a3a3e', IRON],
};
for (const [k, [a, b, wear, pin]] of Object.entries(DYES)) { const w = {tex: 'wool', a, b, rough: .95, sheen: .65, tile: .07, bump: .95, wear, wearAmt: .5}, n = k === 'mantle' ? 'cloak-mantle' : 'cloak-plain'; SLOTS_OF[n + '~' + k] = [w]; SLOTS_OF[n + '-top~' + k] = [w, pin]; }
SLOTS_OF['cloak-blanket'].fringe = SLOTS_OF['cloak-blanket-top'].fringe = 1;
// clothing: parts in the order they are put on; `in` draws what is under a little closer to him, `thick` is how far the outermost layer stands off him
export const WEAR = {
  clothing: {
    linen: {parts: ['shirt', 'belt'], thick: .016},
    jerkin: {parts: ['shirt', 'jerkin'], inset: {shirt: .015}, thick: .034},
    gambeson: {parts: ['gambeson', 'gambeson-skirt', 'belt-gambeson'], inset: {'trousers-tucked': .006, trousers: .006}, thick: .036},
    ford: {parts: ['gambeson', 'hauberk', 'hauberk-skirt', 'belt-hauberk'], inset: {gambeson: .004, 'trousers-tucked': .010, trousers: .010}, thick: .050},
    drover: {parts: ['shirt', 'drover', 'drover-cape', 'drover-skirt'], inset: {shirt: .008, 'trousers-tucked': .006, trousers: .006}, cut: {shirt: [1.40, 9, .16]}, thick: .046},
  },
  cloak: {blanket: {parts: ['cloak-blanket', 'cloak-blanket-top']}, moss: {parts: ['cloak-moss', 'cloak-moss-top']}, fur: {parts: ['cloak-fur', 'cloak-fur-top', 'cloak-fur-collar']}, midnight: {parts: ['cloak-plain~midnight', 'cloak-plain-top~midnight']}, ember: {parts: ['cloak-plain~ember', 'cloak-plain-top~ember']}, mantle: {parts: ['cloak-mantle~mantle', 'cloak-mantle-top~mantle']}},
  feet: {worn: 'boots-worn', shoes: 'boots-shoes', riding: 'boots-riding'},
};
export const HAIR = {dark: {root: '#0b0807', tip: '#2b1d14'}, brows: {root: '#0d0907', tip: '#1b120d', solid: 1}, fur: {root: '#1c130c', tip: '#6e543a', shine: .35}, honey: {root: '#2a1608', tip: '#8a5a2c', shine: 1.2}, 'honey-brows': {root: '#3a2412', tip: '#5a3a1e', solid: 1}};
// a build is the same body, thickened bone by bone: [across, along]
const B = (widen, arm, fore, cap, chest, waist, neck, thigh, calf) => ({widen, s: {arm: [arm, 1], fore: [fore, 1], cap: [cap, 1], chest: [chest, 1], waist: [waist, 1], neck: [neck, 1], thigh: [thigh, 1], calf: [calf, 1]}});
export const BUILDS = {mending: B(-.004, .91, .95, .96, .975, .985, .97, .95, .97), hard: B(.002, 1.0, 1.0, 1.0, 1.0, .985, 1.0, 1.0, 1.0), broad: B(.012, 1.07, 1.05, 1.05, 1.035, 1.0, 1.05, 1.03, 1.02), fighter: B(.017, 1.13, 1.08, 1.08, 1.06, 1.02, 1.09, 1.07, 1.05), whole: B(.022, 1.17, 1.10, 1.10, 1.08, 1.02, 1.12, 1.09, 1.06)};
