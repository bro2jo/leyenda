// The pieces the figure can wear, by category (poses are the page's: poses.json).
import {WEAR, BUILDS} from './pieces.js';
import {FACE} from './rig.js';
export const has = {build: Object.keys(BUILDS), clothing: Object.keys(WEAR.clothing), cloak: ['none', ...Object.keys(WEAR.cloak)], hair: ['tousled', 'cropped', 'tied', 'long'], beard: ['stubble', 'shaven', 'short', 'full'], expression: Object.keys(FACE).filter(k => k !== 'calm'), feet: ['barefoot', ...Object.keys(WEAR.feet)], hand: ['none', ...Object.keys(WEAR.hand || {})], extra: ['none', ...Object.keys(WEAR.extra || {})], side: ['none', ...Object.keys(WEAR.side || {})]};
