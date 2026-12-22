/* The photograph of the live map's opening view (python3 engine/atlas.py --still): the scene map.js draws, without names,
   road or snowfall, at the end of the seasons places.json gives, saved as the still the site's map stands on.
   Needs Node with Playwright and its Chromium, a tool for whoever sculpts; the site and the build never run this.
   node engine/site/still.js OUT.webp [WIDTH] [HEIGHT] [JSON: {cam, hour, cold}] */
const http = require("http"), fs = require("fs"), path = require("path"), {chromium} = require("playwright");
const root = path.resolve(__dirname, "..", ".."), maps = path.join(root, "saga", "art", "maps");
const [out, w = 1600, h = 1200, how = "{}"] = process.argv.slice(2), opt = JSON.parse(how);
const read = f => JSON.parse(fs.readFileSync(f, "utf8")), pl = read(path.join(root, "saga", "state", "places.json"));
const TERRAIN = ["region", "forest", "waste", "mountains", "river", "road", "hills", "stair"];
const data = {files: {land: "country.bin", ground: "ground.webp", grain: "grain.webp"}, atlas: read(path.join(maps, "atlas.json")), legs: [], here: null, seasons: pl.seasons,
  places: pl.places.map(p => ({id: p.id, label: "", kind: p.kind, x: p.x, y: p.y, draw: p.draw === false ? 0 : 1, lies: p.lies, marker: TERRAIN.includes(p.kind) ? 0 : 1})),
  sights: (pl.sights || []).map(p => ({id: p.id, name: "", kind: p.kind, x: p.x, y: p.y, small: p.small}))};
const page = `<!doctype html><style>body{margin:0}.map-view,.map-stage{width:400px;height:300px}</style><div class="map-view"></div>
<script type="application/json" id="map-data">${JSON.stringify(data)}</script><script src="map.js"></script>`;
const server = http.createServer((q, r) => { const u = q.url.split("?")[0].slice(1); if (!u) { r.setHeader("content-type", "text/html"); r.end(page); return; }
  const f = u === "map.js" ? path.join(__dirname, "map.js") : path.join(maps, path.basename(u)); if (!fs.existsSync(f)) { r.statusCode = 404; r.end(); return; } r.end(fs.readFileSync(f)); });
server.listen(0, "127.0.0.1", async () => {
  const b = await chromium.launch(), p = await b.newPage({viewport: {width: 420, height: 320}, reducedMotion: "reduce"});
  p.on("console", m => { if (m.type() !== "log") { console.error(m.text()); } }); p.on("pageerror", e => console.error(e.message));
  try {
    await p.goto(`http://127.0.0.1:${server.address().port}/`);
    await p.waitForFunction(() => { const v = document.querySelector(".map-view").unkneeling; return v && v.ready; }, null, {timeout: 60000});
    const o = Object.assign({cold: pl.seasons[pl.seasons.length - 1][2], type: "image/webp"}, opt);
    const u = await p.evaluate(([w, h, o]) => { const v = document.querySelector(".map-view").unkneeling, c = document.createElement("canvas"), i = new Image();
      /* drawn at twice the size and brought down: the far trees come out smooth */
      const k = w * 2 <= 4096 ? 2 : 1; i.src = v.still(w * k, h * k, Object.assign({}, o, {type: "image/png"}));
      return i.decode().then(() => { c.width = w; c.height = h; const g = c.getContext("2d"); g.imageSmoothingQuality = "high"; g.drawImage(i, 0, 0, w, h); return c.toDataURL(o.type, .84); }); }, [+w, +h, o]);
    fs.writeFileSync(out, Buffer.from(u.split(",")[1], "base64")); console.log(`${out}: ${w} x ${h}, ${Math.round(fs.statSync(out).size / 1024)} KB`);
  } catch (e) { console.error(e.message); process.exitCode = 1; }
  await b.close(); server.close();
});
