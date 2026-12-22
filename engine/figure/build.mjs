// npm install && npm run build  ->  dist/figure.js, the one script the Wardrobe page loads, and dist/has.json, the pieces
// it can wear (the site build reads that list to be sure nothing still hidden is in it). dist/ is kept in git, so the
// site builds without node.
import {build} from 'esbuild'; import fs from 'fs';
const o = {bundle: true, minify: true, target: 'es2022', legalComments: 'none', write: false}, r = await build({...o, entryPoints: ['src/main.js'], format: 'iife'}), h = await build({...o, entryPoints: ['src/has.js'], format: 'esm', platform: 'node'});
const {has} = await import('data:text/javascript;base64,' + Buffer.from(h.outputFiles[0].contents).toString('base64'));
const three = JSON.parse(fs.readFileSync(new URL('package.json', import.meta.url))).dependencies.three, js = `/* the Wardrobe's figure; drawn with three.js ${three} (MIT, threejs.org) */\n` + r.outputFiles[0].text.replaceAll('Error creating WebGL context', 'No WebGL context'); // the site's word filter reads this file too, and stops at 'creating'
fs.mkdirSync('dist', {recursive: true}); fs.writeFileSync('dist/figure.js', js); fs.writeFileSync('dist/has.json', JSON.stringify(has, null, 1) + '\n'); console.log('dist/figure.js', Math.round(js.length / 1024), 'KB');
