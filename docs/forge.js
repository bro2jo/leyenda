/* THE UNKNEELING — the Forge (darrow/wardrobe.html). Build a look a step at a time from the pieces he has earned, see
   it on the stage if it has been painted, with its pieces and why each is his, and copy (or, on a phone, share) the
   prompt that paints it, with the Look line Claude files it by. Its data is the JSON in #forge-data, written by the
   build: the pieces in step order, each with its short reason (tag) and its reason in full (why, HTML), and the pairs
   that cannot be worn together (the build's wardrobe_clash). Each category is a picker in the page: a row that opens a
   tray of cards, or a row of chips; a tap on an open piece wears it, a tap on any piece shows why under the tray. Each
   step offers only what goes with the steps before it; when an earlier choice changes, a later piece that no longer
   goes with it falls back to his own look's, or the first that fits, and the Forge says so. The choice is remembered
   in this browser only. The stage also has the figure (engine/figure): Darrow drawn live in the pieces chosen, turned by a
   drag, a tap on what he wears opening its picker. wardrobe.html#piece-<category>-<piece> opens that piece's card (the Collection links there). */
(function(){
"use strict";
var dataEl = document.getElementById("forge-data");
if (!dataEl) { return; }
var D = JSON.parse(dataEl.textContent), SAVE = "unkneeling-forge", state = {}, peek = {}, refsNow = [], base;
var $ = function(id){ return document.getElementById(id); };
/* a jump on the page glides, unless the reader asks for less motion */
var glide = function(){ return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"; };
var each = function(list, fn){ Array.prototype.forEach.call(list, fn); };
var esc = function(s){ return String(s).replace(/[&<>"]/g, function(c){ return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]; }); };
var pieces = {}, clash = {}, at = {};
D.cats.forEach(function(c, i){ at[c.id] = i; pieces[c.id] = {}; c.options.forEach(function(o){ pieces[c.id][o.id] = o; }); });
D.clash.forEach(function(p){ clash[p[0] + "|" + p[1]] = clash[p[1] + "|" + p[0]] = true; });
var goes = function(ci, id){  /* goes with every piece the earlier steps chose */
  var k = D.cats[ci].id + "." + id;
  for (var j = 0; j < ci; j += 1) { if (clash[k + "|" + D.cats[j].id + "." + state[D.cats[j].id]]) { return false; } }
  return true;
};
var fits = function(ci, id){ var o = pieces[D.cats[ci].id][id]; return !!(o && o.open) && goes(ci, id); };
var settle = function(from){  /* the later steps follow the earlier ones; returns what moved */
  var moved = [];
  for (var ci = from; ci < D.cats.length; ci += 1) {
    var c = D.cats[ci], back = null;
    if (fits(ci, state[c.id])) { continue; }
    if (fits(ci, D.start[c.id])) { back = D.start[c.id]; }
    c.options.forEach(function(o){ if (!back && fits(ci, o.id)) { back = o.id; } });
    if (back) { state[c.id] = back; moved.push(c.label + ": " + pieces[c.id][back].name); }
  }
  return moved;
};
var wear = function(v){
  D.cats.forEach(function(c){ state[c.id] = pieces[c.id][v[c.id]] ? v[c.id] : D.start[c.id]; });
  state.details = typeof v.details === "string" ? v.details : "";
  peek = {};
  settle(0);
};
var norm = function(t){ return String(t || "").trim().replace(/\s+/g, " ").toLowerCase(); };
var keyOf = function(values, details){ return D.cats.map(function(c){ return values[c.id]; }).join("|") + "|" + norm(details); };
base = keyOf(D.start, "");  /* his current look: a remembered choice holds only while it is still the newest */
var pks = document.querySelectorAll(".pk[data-cat]"), notes = $("forge-details"), tiles = document.querySelectorAll(".look-tile[data-look]");

var place = function(info, card, t){  /* the reason opens under the row of the card it is about, not at the foot of a long tray */
  var grid = card && !card.hidden ? card.parentNode : null;
  if (!grid || !grid.classList.contains("pk-grid")) { t.appendChild(info); return; }
  var row = Array.prototype.filter.call(grid.children, function(x){ return x.hasAttribute("data-id") && !x.hidden && x.offsetTop === card.offsetTop; });
  var last = row[row.length - 1] || card;
  if (last.nextElementSibling !== info) { last.after(info); }
};
var paint = function(pk){  /* one picker: what goes with the earlier steps, the one chosen, and why (the chosen, or the one last tapped) */
  var cat = pk.getAttribute("data-cat"), ci = at[cat], shown = 0, open = 0;
  each(pk.querySelectorAll("[data-id]"), function(b){
    var id = b.getAttribute("data-id"), ok = goes(ci, id) || (peek[cat] === id && !pieces[cat][id].open);  /* a closed piece linked to is shown, greyed, with what opens it */
    b.hidden = !ok;
    if (ok) { shown += 1; open += pieces[cat][id].open ? 1 : 0; }
    b.setAttribute("aria-checked", String(state[cat] === id));
    b.classList.toggle("peek", peek[cat] === id && state[cat] !== id);
  });
  each(pk.querySelectorAll(".pk-grid[data-g]"), function(g){
    var any = !!g.querySelector("[data-id]:not([hidden])"), h = pk.querySelector('.pk-g[data-g="' + g.getAttribute("data-g") + '"]');
    g.hidden = !any;
    if (h) { h.hidden = !any; }
  });
  var o = pieces[cat][state[cat]], q = pieces[cat][peek[cat]] || o, el;
  if ((el = pk.querySelector(".pk-cur"))) { el.textContent = o.name; }
  if ((el = pk.querySelector(".pk-tag"))) { el.textContent = o.tag; }
  if ((el = pk.querySelector(".pk-cnt"))) { el.textContent = open + " of " + shown + " open"; }
  if ((el = pk.querySelector(".pk-info"))) {
    if (!pk.querySelector(".pk-tray")) { el.hidden = !peek[cat]; }  /* chips and who: the reason waits for a tap */
    el.innerHTML = q.why;
    el.classList.toggle("locked", !q.open);
    var t = pk.querySelector(".pk-tray");
    if (t && !t.hidden) { place(el, pk.querySelector('[data-id="' + q.id + '"]'), t); }
  }
};

var tray = function(pk, open){
  var row = pk.querySelector(".pk-row"), t = pk.querySelector(".pk-tray");
  if (row && t) { row.setAttribute("aria-expanded", String(open)); t.hidden = !open; }
};
var reveal = function(pk){  /* keep an opened tray in sight: the one above it may just have closed */
  var top = pk.getBoundingClientRect().top;
  if (top < 0 || top > window.innerHeight * 0.6) { pk.scrollIntoView({block: "start", behavior: glide()}); }
};
var toggle = function(pk){
  var open = pk.querySelector(".pk-row").getAttribute("aria-expanded") !== "true";
  each(pks, function(x){ if (x !== pk) { tray(x, false); } });
  tray(pk, open);
  if (open) { paint(pk); reveal(pk); }
};
var makeRoom = function(cat, id){  /* a piece an earlier step hides (a pose with Ash while nobody is at his side): that step takes
     the first piece he has that the piece goes with, and the Forge says so; returns what moved */
  var ci = at[cat], k = cat + "." + id, moved = [];
  for (var j = 0; j < ci; j += 1) {
    var c = D.cats[j], alt = null;
    if (!clash[k + "|" + c.id + "." + state[c.id]]) { continue; }
    c.options.forEach(function(o){ if (!alt && o.open && !clash[k + "|" + c.id + "." + o.id] && fits(j, o.id)) { alt = o.id; } });
    if (alt) { state[c.id] = alt; moved.push(c.label + ": " + pieces[c.id][alt].name); moved = moved.concat(settle(j + 1)); }
  }
  return moved;
};
var goTo = function(cat, id){  /* open a picker on a piece: from the stage's list, or a link from the Collection */
  var pk = document.querySelector('.pk[data-cat="' + cat + '"]');
  if (!pk) { return; }
  if (id && pieces[cat][id]) {
    peek[cat] = id;
    if (!goes(at[cat], id)) {
      var moved = makeRoom(cat, id), note = $("forge-fit");
      if (moved.length) { note.textContent = "To show it: " + moved.join("; ") + "."; note.hidden = false; }
    }
  }
  if (pk.querySelector(".pk-row")) { each(pks, function(x){ tray(x, x === pk); }); }
  render();
  var card = id && $("piece-" + cat + "-" + id), shown = card && !card.hidden && card.offsetParent;
  (shown ? card : pk).scrollIntoView({block: shown && mode !== "figure" ? "center" : "start", behavior: glide()});
};

var details = function(look){  /* under the stage: the pieces on it, each with the short reason it is his */
  var list = $("look-pieces");
  if (!list) { return; }
  var rows = D.cats.map(function(c){
    var o = pieces[c.id][state[c.id]];
    return '<li><button type="button" data-goto="' + esc(c.id) + '"><span class="k">' + esc(c.label) + '</span><span class="v"><b>' + esc(o.name)
      + '</b><span class="t">' + esc(o.tag) + '</span></span></button></li>';
  });
  if (state.details.trim()) { rows.push('<li><span class="k">Small touches</span><span class="v"><b>' + esc(state.details.trim()) + '</b></span></li>'); }
  list.innerHTML = rows.join("");
  $("look-detail").hidden = false;
  $("look-wear-row").hidden = !look || look.worn;
  $("look-wear").setAttribute("data-name", look ? look.name : "");
};

/* The figure on the stage (engine/figure): the same choice, worn. It is fetched once the page has settled; a browser that
   cannot draw it (or a reader saving data) keeps the paintings. */
var F = D.figure, fig = null, mode = "painting", lookNow = null, figBox = $("fig");
var canDraw = function(){
  if (!F || !figBox || (navigator.connection && navigator.connection.saveData)) { return false; }
  try { var c = document.createElement("canvas"); return !!c.getContext("webgl2"); } catch (e) { return false; }
};
var stageMode = function(m){  /* the figure or the painting: one of them is on the stage */
  mode = fig || (m === "figure" && F && canDraw.ok) ? m : "painting";
  var on = mode === "figure";
  if (figBox) { figBox.hidden = !on; }
  $("forge-zoom").hidden = on || !lookNow;
  $("forge-empty").hidden = on || !!lookNow;
  $("forge-stage").classList.toggle("live", on);
  each(document.querySelectorAll("#fig-mode [data-mode]"), function(b){ b.setAttribute("aria-pressed", String(b.getAttribute("data-mode") === mode)); });
};
var dress = function(){  /* the choice goes on him; what he cannot wear yet is said, not left out in silence */
  if (!F || !canDraw.ok) { return; }
  var miss = D.cats.filter(function(c){ var h = F.has[c.id]; return h && h.indexOf(state[c.id]) < 0; }).map(function(c){ return pieces[c.id][state[c.id]].name; });
  $("fig-miss").textContent = miss.length ? "Not on the figure yet: " + miss.join(", ") + ". A painting still shows " + (miss.length > 1 ? "them." : "it.") : "";
  $("fig-miss").hidden = !miss.length;
  if (fig) { fig.wear(Object.assign({}, state)); }
};
var toCat = function(cat){  /* a tap on him opens the picker for what was tapped */
  if (document.body.classList.contains("fig-big")) { big(false); }
  goTo(cat, state[cat]);
};
var big = function(on){
  document.body.classList.toggle("fig-big", on);
  $("fig-big").setAttribute("aria-pressed", String(on));
};
var light = function(){  /* fetch the script, put him on the canvas, wire the controls */
  var s = document.createElement("script"), calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  s.src = F.base + "figure.js" + F.v;
  s.onerror = function(){ canDraw.ok = false; $("fig-mode").hidden = true; $("fig-miss").hidden = true; stageMode("painting"); };
  s.onload = function(){
    var lite = matchMedia("(pointer: coarse)").matches || (navigator.hardwareConcurrency || 8) < 6, c = $("fig-canvas"), hint = $("fig-hint"), tip = $("fig-tip");
    window.WardrobeFigure.mount(c, {base: F.base, v: F.v, poses: F.poses, lite: lite, still: calm}).then(function(f){
      return f.wear(Object.assign({}, state), true).then(function(){
        fig = f; f.windT = 0; f.start(); figBox.classList.add("lit"); $("fig-load").hidden = true;
        var done = function(){ hint.classList.add("gone"); };
        c.addEventListener("pointerdown", function(){ setTimeout(done, 900); }, {once: true}); setTimeout(done, 9000);
        f.on.pick = toCat;
        f.on.busy = function(b){ figBox.classList.toggle("busy", b); };
        f.on.over = function(cat, e){
          tip.hidden = !cat; if (!cat) { return; }
          var r = c.getBoundingClientRect(); tip.textContent = pieces[cat][state[cat]].name; tip.style.transform = "translate(" + Math.min(r.width - 150, e.clientX - r.left + 14) + "px," + (e.clientY - r.top + 12) + "px)";
        };
        f.on.view = function(v){ each(document.querySelectorAll("[data-view]"), function(b){ b.setAttribute("aria-pressed", String(b.getAttribute("data-view") === v)); }); c.classList.toggle("near", v !== "whole"); };
        f.on.mood = function(m){ each(document.querySelectorAll("[data-mood]"), function(b){ b.setAttribute("aria-pressed", String(b.getAttribute("data-mood") === m)); }); };
        each(document.querySelectorAll("[data-view]"), function(b){ b.addEventListener("click", function(){ f.look(b.getAttribute("data-view")); }); });
        each(document.querySelectorAll("[data-mood]"), function(b){ b.addEventListener("click", function(){ f.mood(b.getAttribute("data-mood")); }); });
        $("fig-wind").addEventListener("click", function(){ var on = f.windT < 1; f.windT = on ? 2.6 : 0; $("fig-wind").setAttribute("aria-pressed", String(on)); });
        $("fig-big").addEventListener("click", function(){ big(!document.body.classList.contains("fig-big")); });
        document.addEventListener("keydown", function(e){ if (e.key === "Escape") { big(false); } });
        $("fig-save").addEventListener("click", function(){
          f.shot(1200, 1800).then(function(b){ var a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "darrow.png"; a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); }, 4000); });
        });
        dress();
      });
    }).catch(function(){ canDraw.ok = false; $("fig-mode").hidden = true; $("fig-miss").hidden = true; stageMode("painting"); });
  };
  document.head.appendChild(s);
};

var render = function(){
  var key = keyOf(state, state.details), look = null;
  D.looks.forEach(function(l){ if (!look && keyOf(l.values, l.details) === key) { look = l; } });
  each(pks, paint);
  if (look) {  /* the copy the stage needs on this screen (srcset), and what the zoom may take */
    var im = $("forge-img"), zl = $("forge-zoom");
    if (look.set) { im.srcset = look.set; } else { im.removeAttribute("srcset"); }
    im.src = look.full; im.alt = look.alt; zl.href = look.full;
    ["zoom-set", "zoom-size"].forEach(function(k){
      if (look.zoom && look.zoom[k]) { zl.setAttribute("data-" + k, look.zoom[k]); } else { zl.removeAttribute("data-" + k); }
    });
  }
  lookNow = look;
  stageMode(mode);
  dress();
  $("forge-name").textContent = look ? look.name : "A new look";
  $("forge-state").textContent = look ? (look.worn ? "his look now" : "in the lookbook") : "not painted yet";
  $("forge-result").innerHTML = look ? "<b>Painted.</b> This look is in the lookbook."
    : "<b>Not painted yet.</b> The prompt below paints it.";
  each(tiles, function(t){ t.setAttribute("aria-current", String(!!look && t.getAttribute("data-look") === look.id)); });
  details(look);
  var refs = D.refs.slice(), n = 0;
  each(document.querySelectorAll(".ref-card"), function(card){
    var k = card.getAttribute("data-ref-for"), on = !k || state[k.split(".")[0]] === k.split(".")[1];
    card.hidden = !on;
    if (on && k) { refs.push(D.optRefs[k]); }
    if (on) { n += 1; card.querySelector(".ref-n").textContent = "Image " + n; }
  });
  refsNow = refs;
  var design = D.cats.map(function(c){ return "- " + c.label + ": " + pieces[c.id][state[c.id]].prompt; }).join("\n");
  var listed = refs.map(function(r, i){ return "Image " + (i + 1) + " (" + r.file + "): " + r.use; }).join("\n");
  /* the background: a chroma screen Claude keys out (engine/looks.py); green when the look wears blue, so the screen never eats it */
  var screen = /blue/i.test(design) ? "chroma green (#00FF00)" : "chroma blue (#0000FF)";
  $("forge-prompt").value = D.template.split("{references}").join(listed).split("{design}").join(design).split("{screen}").join(screen)
    .split("{details}").join(state.details.trim() || "none");
  $("forge-line").textContent = "Look: " + D.cats.map(function(c){ return c.id + "=" + state[c.id]; }).join(" ")
    + (state.details.trim() ? " · touches: " + state.details.trim() : "");
  try { localStorage.setItem(SAVE, JSON.stringify({base: base, state: state})); } catch (e) { /* the choice is only a convenience */ }
};

var choose = function(cat, id){
  state[cat] = id;
  peek[cat] = id;
  var moved = settle(at[cat] + 1), note = $("forge-fit");
  note.textContent = moved.length ? "To go with that: " + moved.join("; ") + "." : "";
  note.hidden = !moved.length;
  render();
};

var copy = function(text, btn, fallback, done, manualLabel){
  var label = btn.getAttribute("data-label") || btn.textContent;
  btn.setAttribute("data-label", label);
  var said = function(msg){ btn.textContent = msg; setTimeout(function(){ btn.textContent = label; }, 2200); };
  var manual = function(){ fallback(); said(manualLabel || "Selected: copy it"); };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(function(){ said("Copied"); if (done) { done(); } }, manual);
  } else { manual(); }
};

/* Share: on a phone, the prompt and the references go to ChatGPT in one go (the share sheet); the prompt is copied too,
   for an app that takes the pictures and leaves the words. The pictures are fetched once, when the prompt comes near. */
var files = {};
var fetchRef = function(r){
  if (files[r.href]) { return Promise.resolve(files[r.href]); }
  return fetch(r.href).then(function(res){ if (!res.ok) { throw new Error("not found"); } return res.blob(); })
    .then(function(b){ return (files[r.href] = new File([b], r.file, {type: b.type || "image/jpeg"})); });
};
var canShare = false;
try {
  canShare = !!(navigator.share && navigator.canShare && window.matchMedia && matchMedia("(pointer: coarse)").matches
    && navigator.canShare({files: [new File(["x"], "x.jpg", {type: "image/jpeg"})]}));
} catch (e) { canShare = false; }
if (canShare && $("forge-share")) {
  $("forge-share").hidden = false;
  $("forge-share-step").hidden = false;
  each(document.querySelectorAll(".forge-manual"), function(li){ li.hidden = true; });
  var warm = function(){ refsNow.forEach(function(r){ fetchRef(r).catch(function(){}); }); };
  if (window.IntersectionObserver) {
    new IntersectionObserver(function(es, ob){ if (es.some(function(x){ return x.isIntersecting; })) { warm(); } }, {rootMargin: "600px"}).observe($("forge-prompt"));
  } else { warm(); }
  $("forge-share").addEventListener("click", function(){
    var text = $("forge-prompt").value, refs = refsNow.slice(), note = $("forge-share-note");
    if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).catch(function(){}); }
    var send = function(list){ return navigator.share({files: list, text: text}); };
    var ready = refs.every(function(r){ return files[r.href]; });
    (ready ? send(refs.map(function(r){ return files[r.href]; })) : Promise.all(refs.map(fetchRef)).then(send)).then(function(){
      note.hidden = true;
    }, function(err){
      if (err && err.name === "AbortError") { return; }
      note.textContent = err && err.name === "NotAllowedError" ? "The pictures are ready now: tap Share to ChatGPT again."
        : "This phone would not share them. Copy the prompt and download the references instead.";
      note.hidden = false;
      each(document.querySelectorAll(".forge-manual"), function(li){ li.hidden = false; });
    });
  });
}

wear(D.start);
try { var saved = JSON.parse(localStorage.getItem(SAVE) || "null"); if (saved && saved.base === base) { wear(saved.state); } } catch (e) { /* start from his look */ }
if (notes) {
  notes.value = state.details;
  if (state.details) { notes.closest("details").open = true; }
  notes.addEventListener("input", function(){ state.details = notes.value; render(); });
}
document.addEventListener("click", function(e){
  var t = e.target.closest ? e.target : e.target.parentNode;
  var row = t.closest(".pk-row");
  if (row) { toggle(row.closest(".pk")); return; }
  var b = t.closest(".pk [data-id]");
  if (b) {
    var cat = b.closest(".pk").getAttribute("data-cat"), id = b.getAttribute("data-id");
    if (pieces[cat][id].open && state[cat] !== id) { choose(cat, id); }
    else { peek[cat] = peek[cat] === id ? null : id; render(); }  /* a second tap on the same piece puts its reason away */
    return;
  }
  var more = t.closest("[data-more]");
  if (more) {
    var all = more.closest(".pk").classList.toggle("all");
    more.setAttribute("aria-expanded", String(all));
    more.lastChild.textContent = all ? "fewer" : more.getAttribute("data-more") + " more";
    return;
  }
  var m = t.closest("#fig-mode [data-mode]");
  if (m) { stageMode(m.getAttribute("data-mode")); return; }
  var g = t.closest("[data-goto]");
  if (g) { goTo(g.getAttribute("data-goto"), null); }
});
var resized;
window.addEventListener("resize", function(){ clearTimeout(resized); resized = setTimeout(function(){ each(pks, paint); }, 150); });
document.addEventListener("keydown", function(e){
  if (e.key !== "Escape") { return; }
  each(pks, function(pk){
    var row = pk.querySelector(".pk-row");
    if (row && row.getAttribute("aria-expanded") === "true") { tray(pk, false); row.focus(); }
  });
});
each(tiles, function(t){
  t.addEventListener("click", function(e){
    var look = D.looks.filter(function(l){ return l.id === t.getAttribute("data-look"); })[0];
    if (!look || e.metaKey || e.ctrlKey || e.shiftKey) { return; }
    e.preventDefault();
    wear(Object.assign({details: look.details}, look.values));
    if (notes) { notes.value = state.details; }
    $("forge-fit").hidden = true;
    stageMode("painting");
    render();
    $("forge-stage").scrollIntoView({behavior: glide(), block: "start"});
  });
});
$("forge-copy").addEventListener("click", function(){
  copy($("forge-prompt").value, $("forge-copy"), function(){ $("forge-prompt").closest("details").open = true; $("forge-prompt").focus(); $("forge-prompt").select(); });
});
$("forge-copy-line").addEventListener("click", function(){
  copy($("forge-line").textContent, $("forge-copy-line"), function(){
    $("forge-line").closest("details").open = true;
    var r = document.createRange(); r.selectNodeContents($("forge-line"));
    var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
  });
});
$("look-wear").addEventListener("click", function(){
  var msg = "Switch his look to “" + $("look-wear").getAttribute("data-name") + "”.", hint = $("look-wear-hint");
  copy(msg, $("look-wear"), function(){ hint.textContent = "Send Claude: " + msg; hint.hidden = false; },
    function(){ hint.textContent = "Copied. Send it to Claude, and this look goes on his page."; hint.hidden = false; }, "Copy it from below");
});
canDraw.ok = canDraw();
if (canDraw.ok) {
  $("fig-mode").hidden = false;
  stageMode("figure");
  if (document.readyState === "complete") { light(); } else { window.addEventListener("load", light); }
}
render();
var deepLink = function(){ var m = /^#piece-([a-z]+)-([\w-]+)$/.exec(location.hash); return m && pieces[m[1]] && pieces[m[1]][m[2]] ? m : null; };
var deep = deepLink();
if (deep) {
  goTo(deep[1], deep[2]);
  window.addEventListener("load", function(){ goTo(deep[1], deep[2]); });
}
window.addEventListener("hashchange", function(){ var m = deepLink(); if (m) { goTo(m[1], m[2]); } });
})();
