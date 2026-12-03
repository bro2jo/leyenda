/* THE UNKNEELING — small helpers. Every page works without this file. */
(function(){
"use strict";
var root = document.documentElement;
root.classList.add("js");
/* the bars fill the first time they come into view (site.css: html.js .bar>i starts empty, .bar.in fills; still under
   reduced motion). A browser without the observer, or no script at all, shows every bar full from the start. */
var bars = document.querySelectorAll(".bar");
if (bars.length) {
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function(es){
      es.forEach(function(e){ if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, {rootMargin: "0px 0px -6% 0px"});
    bars.forEach(function(b){ io.observe(b); });
  } else {
    bars.forEach(function(b){ b.classList.add("in"); });
  }
}
/* reading progress (chapter pages carry the bar) */
var bar = document.querySelector(".progress>i");
if (bar) {
  var tick = function(){
    var max = root.scrollHeight - root.clientHeight;
    bar.style.width = (max > 0 ? Math.min(100, 100 * root.scrollTop / max) : 0).toFixed(1) + "%";
  };
  window.addEventListener("scroll", tick, {passive:true}); tick();
}
/* the masthead slides away while reading down and comes back on the way up (the progress bar stays). A jump to a
   heading on the page puts it away first and holds it there while the page moves, so the heading lands in sight;
   scroll-padding in site.css matches whichever way the masthead is. */
var mast = document.querySelector(".mast"), holdUntil = 0, tsClose = null;
var mastAway = function(on){ root.classList.toggle("mast-away", on); if (on && tsClose) { tsClose(); } };
if (mast) {
  var lastY = window.pageYOffset;
  var measure = function(){ root.style.setProperty("--mast-h", mast.offsetHeight + "px"); };
  measure(); window.addEventListener("resize", measure);
  window.addEventListener("scroll", function(){
    var y = window.pageYOffset, dy = y - lastY;
    lastY = y;
    if (Date.now() < holdUntil) { return; }
    if (y <= mast.offsetHeight) { mastAway(false); }
    else if (dy > 6) { mastAway(true); }
    else if (dy < -6) { mastAway(false); }
  }, {passive:true});
  mast.addEventListener("focusin", function(){ mastAway(false); });
}
var hold = function(){ if (mast) { mastAway(true); holdUntil = Date.now() + 1000; } };
/* storage is only a convenience: blocked or full, the page works as built */
var keep = function(area, k, v){ try { window[area].setItem(k, JSON.stringify(v)); } catch (e) { /* nothing kept */ } };
var kept = function(area, k){ try { return JSON.parse(window[area].getItem(k) || "null"); } catch (e) { return null; } };
/* the line at the top of a reading page's screen, below the masthead: the block it sits in (its index among them all, open
   or folded), how far down it the screen's top edge falls, and where on the screen that is */
var MARKS = ".reader > :not(section), .reader section > :not(details):not(.scene-body), .reader .fold > summary, .reader .scene-body > *";
var topMark = function(){
  var edge = mast ? Math.max(0, mast.getBoundingClientRect().bottom) : 0;
  var els = document.querySelectorAll(MARKS);
  for (var i = 0; i < els.length; i++) {
    var r = els[i].getBoundingClientRect();
    if (r.bottom > edge && r.height > 0) { return {el: els[i], i: i, frac: Math.min(1, Math.max(0, (edge - r.top) / r.height)), y: r.top + Math.max(0, edge - r.top)}; }
  }
  return null;
};
var toMark = function(m){
  var r = m.el.getBoundingClientRect(), y = window.pageYOffset + r.top + m.frac * r.height - m.y;
  holdUntil = Date.now() + 300;  /* the page moving under the reader is not the reader scrolling: the masthead stays */
  window.scrollTo({top: Math.max(0, y), behavior: "instant"});
};
/* text size (chapters and tales): the AA opens a panel with a smaller and a larger A, one step down and two up from the
   default. It sets --rs on the reader (site.css scales the reader's text by it) and keeps the line at the top of the
   screen where it was. The size is kept on this device for every reading page. */
var ts = document.querySelector(".ts"), readers = document.querySelectorAll(".reader");
if (ts && readers.length) {
  var TS = [{rs: 0.89, name: "Small"}, {rs: 1, name: "Default"}, {rs: 1.125, name: "Large"}, {rs: 1.25, name: "Largest"}];
  var tsAt = 1, tsBtn = ts.querySelector(".ts-btn"), tsPanel = ts.querySelector(".ts-panel");
  var tsDown = ts.querySelector("[data-ts='-1']"), tsUp = ts.querySelector("[data-ts='1']");
  var tsName = ts.querySelector(".ts-name"), tsSteps = ts.querySelector(".ts-steps");
  TS.forEach(function(s, i){ var d = document.createElement("i"); d.style.width = d.style.height = (5 + 2 * i) + "px"; tsSteps.appendChild(d); });
  var tsPaint = function(){
    tsDown.setAttribute("aria-disabled", String(tsAt === 0));
    tsUp.setAttribute("aria-disabled", String(tsAt === TS.length - 1));
    tsName.textContent = TS[tsAt].name;
    Array.prototype.forEach.call(tsSteps.children, function(d, i){ d.classList.toggle("on", i <= tsAt); });
  };
  var tsOpen = function(on){ tsPanel.hidden = !on; tsBtn.setAttribute("aria-expanded", String(on)); };
  tsClose = function(){ tsOpen(false); };
  var tsSet = function(i){
    if (i < 0 || i >= TS.length || i === tsAt) { return; }
    var m = window.pageYOffset > 0 ? topMark() : null;
    tsAt = i;
    Array.prototype.forEach.call(readers, function(r){ r.style.setProperty("--rs", String(TS[i].rs)); });
    if (m) { toMark(m); }
    tsPaint();
    keep("localStorage", "unk.ts", i);
  };
  var tsKept = kept("localStorage", "unk.ts");
  if (typeof tsKept === "number" && TS[tsKept]) { tsSet(tsKept); }
  tsBtn.addEventListener("click", function(){ tsOpen(tsPanel.hidden); });
  tsDown.addEventListener("click", function(){ tsSet(tsAt - 1); });
  tsUp.addEventListener("click", function(){ tsSet(tsAt + 1); });
  document.addEventListener("click", function(e){ if (!tsPanel.hidden && !ts.contains(e.target)) { tsOpen(false); } });
  document.addEventListener("keydown", function(e){ if (e.key === "Escape" && !tsPanel.hidden) { tsOpen(false); tsBtn.focus(); } });
  tsPaint();
}
/* a link to a place on this same page: the masthead goes first, then the browser jumps */
document.addEventListener("click", function(e){
  var a = e.target.closest && e.target.closest("a[href*='#']");
  if (!a || e.defaultPrevented || a.hasAttribute("data-pv-t") || a.origin !== location.origin || a.pathname !== location.pathname || !a.hash) { return; }
  var t = document.getElementById(decodeURIComponent(a.hash.slice(1)));
  if (t) { hold(); }
});
/* roster filters */
var box = document.querySelector("[data-filters]");
if (box) {
  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  var active = {faction:null, status:null};
  var apply = function(){
    cards.forEach(function(c){
      var ok = (!active.faction || c.getAttribute("data-faction") === active.faction) &&
               (!active.status || c.getAttribute("data-status") === active.status);
      c.hidden = !ok;
    });
    box.querySelectorAll("button").forEach(function(b){
      var f = b.getAttribute("data-filter");
      b.setAttribute("aria-pressed", f === "all" ? String(!active.faction && !active.status) : String(active[f] === b.getAttribute("data-value")));
    });
  };
  box.addEventListener("click", function(e){
    var b = e.target.closest("button[data-filter]"); if (!b) return;
    var f = b.getAttribute("data-filter"), v = b.getAttribute("data-value");
    if (f === "all") { active.faction = null; active.status = null; }
    else { active[f] = active[f] === v ? null : v; }
    apply();
  });
  apply();
}
/* less motion, less data: what the reader's settings ask for (the zoom's moving pictures, the map, the folds' scrolling) */
var lessMotion = function(){ return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); };
var lessData = function(){ return !!(navigator.connection && navigator.connection.saveData); };
/* picture zoom: a link with data-zoom opens its picture in a full-screen dialog (without this file the link opens the
   picture). The picture already on the page shows at once, drawn at the size it will have; then the copy the screen needs
   takes its place (data-zoom-set, the build's copies; never drawn larger than the picture itself, data-zoom-size). A
   picture that moves (data-anim) opens as a still, and its moving file (the link's href) loads only to play: at once,
   unless the reader asks for less motion or less data, then on Play. Stop holds it still again. */
var zoomLinks = document.querySelectorAll("a[data-zoom]");
if (zoomLinks.length && typeof HTMLDialogElement === "function") {
  var dlg = document.createElement("dialog");
  dlg.className = "zoom";
  dlg.innerHTML = '<button class="x" type="button" aria-label="Close">×</button><img alt="">' +
    '<button class="zoom-play" type="button" aria-pressed="false" hidden><svg class="sg-i" viewBox="0 0 16 16" aria-hidden="true">' +
    '<path class="sg-play" d="M4 2.2v11.6L13.4 8z"/><path class="sg-pause" d="M3.5 3.5h9v9h-9z"/></svg><span>Play</span></button>';
  document.body.appendChild(dlg);
  var big = dlg.querySelector("img"), play = dlg.querySelector(".zoom-play"), playWord = play.querySelector("span");
  var zoomFrom = null, fit = null, stillSrc = "", stillTurn = 0, animTurn = 0, playing = false;
  var fitBig = function(){  /* the picture's size on this screen: as large as fits, never larger than the picture */
    if (!fit) { big.style.width = big.style.height = ""; return 0; }
    var w = Math.min(window.innerWidth, window.innerHeight * fit.r, fit.w);
    big.style.width = Math.round(w) + "px"; big.style.height = Math.round(w / fit.r) + "px";
    return w;
  };
  var fetchPic = function(srcset, sizes, src, done){
    var im = new Image();
    im.onload = function(){ done(im.currentSrc || im.src); };
    if (sizes) { im.sizes = sizes; }
    if (srcset) { im.srcset = srcset; }
    if (src) { im.src = src; }
  };
  var paintPlay = function(word, on){
    playWord.textContent = word;
    play.setAttribute("aria-pressed", String(!!on));
    play.classList.toggle("on", !!on);
  };
  var startPlay = function(){
    var turn = ++animTurn, from = zoomFrom;
    paintPlay("Loading", true);
    play.setAttribute("aria-busy", "true");
    fetchPic(null, null, from.getAttribute("href"), function(src){
      if (turn !== animTurn || zoomFrom !== from || !dlg.open) { return; }
      play.removeAttribute("aria-busy");
      big.src = src; playing = true; paintPlay("Stop", true);
    });
  };
  var stopPlay = function(){
    animTurn += 1; playing = false;
    play.removeAttribute("aria-busy");
    if (stillSrc) { big.src = stillSrc; }
    paintPlay("Play", false);
  };
  play.addEventListener("click", function(e){
    e.stopPropagation();
    if (play.getAttribute("aria-pressed") === "true") { stopPlay(); } else { startPlay(); }
  });
  dlg.addEventListener("click", function(){ dlg.close(); });
  dlg.addEventListener("close", function(){
    stillTurn += 1; animTurn += 1; playing = false; zoomFrom = null; fit = null;
    big.removeAttribute("src");
  });
  window.addEventListener("resize", function(){ if (dlg.open) { fitBig(); } });
  Array.prototype.forEach.call(zoomLinks, function(a){
    a.addEventListener("click", function(e){
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) { return; }
      e.preventDefault();
      var img = a.querySelector("img"), set = a.getAttribute("data-zoom-set"), turn = ++stillTurn;
      var sz = (a.getAttribute("data-zoom-size") || "").split("x").map(Number);
      zoomFrom = a; animTurn += 1; playing = false;
      fit = sz[0] > 0 && sz[1] > 0 ? {w: sz[0], r: sz[0] / sz[1]} : null;
      var w = fitBig();
      stillSrc = img ? (img.currentSrc || img.src) : "";
      if (stillSrc) { big.src = stillSrc; } else { big.removeAttribute("src"); }
      big.alt = img ? img.alt : "";
      var better = function(src){ if (turn === stillTurn) { stillSrc = src; if (!playing) { big.src = src; } } };
      if (set && w) { fetchPic(set, Math.ceil(w) + "px", null, better); }
      else if (!set) { fetchPic(null, null, a.getAttribute("href"), better); }
      var anim = a.hasAttribute("data-anim");
      play.hidden = !anim;
      play.removeAttribute("aria-busy");
      paintPlay("Play", false);
      dlg.showModal();
      if (anim && !lessMotion() && !lessData()) { startPlay(); }
    });
  });
}
/* earlier portraits: a character's frame swipes between their portraits (newest first) and the tabs under it jump to
   one and follow the swipe. Without this file the frame still swipes and the tabs stay hidden. */
Array.prototype.forEach.call(document.querySelectorAll("figure[data-pf]"), function(fig){
  var strip = fig.querySelector(".pf-strip"), box = fig.querySelector(".pf-tabs");
  if (!strip || !box) { return; }
  var tabs = box.querySelectorAll("button[data-pf-i]"), timer = null;
  var mark = function(i){
    Array.prototype.forEach.call(tabs, function(b){ b.setAttribute("aria-pressed", String(+b.getAttribute("data-pf-i") === i)); });
  };
  box.hidden = false;
  strip.addEventListener("scroll", function(){
    clearTimeout(timer);
    timer = setTimeout(function(){ mark(Math.round(strip.scrollLeft / Math.max(1, strip.clientWidth))); }, 60);
  }, {passive: true});
  box.addEventListener("click", function(e){
    var b = e.target.closest("button[data-pf-i]");
    if (!b) { return; }
    var i = +b.getAttribute("data-pf-i"), x = i * strip.clientWidth;
    if (strip.scrollTo) { strip.scrollTo({left: x, behavior: lessMotion() ? "auto" : "smooth"}); } else { strip.scrollLeft = x; }
    mark(i);
  });
});
/* a character's facts by chapter: one chapter open at a time (the folds share a name; this closes the others where a browser
   does not), and the row tapped stays in sight, whether the chapter above it folded away or its own long list did */
var fchs = document.querySelectorAll("details.fch");
if (fchs.length) {
  var fchTapped = null;
  Array.prototype.forEach.call(fchs, function(d){
    var s = d.querySelector(":scope > summary");
    s.addEventListener("click", function(){ fchTapped = d; });
    d.addEventListener("toggle", function(){
      if (d.open) { Array.prototype.forEach.call(fchs, function(x){ if (x !== d && x.open) { x.open = false; } }); }
      if (fchTapped !== d) { return; }
      fchTapped = null;
      var edge = mast && !root.classList.contains("mast-away") ? Math.max(0, mast.getBoundingClientRect().bottom) : 0;
      var top = s.getBoundingClientRect().top;
      if (top < edge - 1 || top > window.innerHeight - s.offsetHeight) { hold(); s.scrollIntoView({block: "start", behavior: "instant"}); }
    });
  });
}
/* the map, closer: two fingers pinch it, the buttons in its corner step closer and farther and show the whole country
   again, a drag moves it while it is close, and on a wide screen a pinch of the trackpad (or ctrl and the wheel) does
   what the fingers do. The svg's viewBox does the work, so the painted country, the roads, the route, the names and
   Darrow's marker move as one and stay sharp. At the whole map a drag is the page's scroll (site.css: touch-action);
   a drag never follows the place it started on; a place reached with Tab comes into view. The closest it goes puts the
   names about 30px tall, and never less than twice the whole. Without this file the map is the whole country. */
Array.prototype.forEach.call(document.querySelectorAll(".map-view"), function(view){
  var svg = view.querySelector("svg.map");
  if (!svg || !window.PointerEvent) { return; }
  var W = 400, H = 300, LABEL = 10.5, vb = {x: 0, y: 0, s: 1}, glide = 0;
  var ctl = document.createElement("div");
  ctl.className = "map-ctl";
  ctl.innerHTML = '<button type="button" data-z="out" aria-label="Farther" title="Farther">−</button>' +
    '<button type="button" data-z="in" aria-label="Closer" title="Closer">+</button>' +
    '<button type="button" data-z="all" aria-label="The whole map" title="The whole map"><svg viewBox="0 0 16 16" aria-hidden="true">' +
    '<path d="M1.5 5.5v-4h4M10.5 1.5h4v4M14.5 10.5v4h-4M5.5 14.5h-4v-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></button>';
  view.appendChild(ctl);
  var bOut = ctl.querySelector("[data-z=out]"), bIn = ctl.querySelector("[data-z=in]"), bAll = ctl.querySelector("[data-z=all]");
  var maxS = function(){ return Math.max(2, Math.min(4, 30 / (LABEL * svg.getBoundingClientRect().width / W))); };
  var clamp = function(){
    vb.s = Math.min(maxS(), Math.max(1, vb.s));
    vb.x = Math.min(W - W / vb.s, Math.max(0, vb.x)); vb.y = Math.min(H - H / vb.s, Math.max(0, vb.y));
  };
  var paint = function(){
    clamp();
    var r = function(v){ return Math.round(v * 100) / 100; };
    svg.setAttribute("viewBox", [r(vb.x), r(vb.y), r(W / vb.s), r(H / vb.s)].join(" "));
    var close = vb.s > 1.001;
    view.classList.toggle("close", close);
    bOut.disabled = bAll.disabled = !close;
    bIn.disabled = vb.s >= maxS() - 0.001;
  };
  var toMap = function(cx, cy){  /* a point on the screen, in the map's units */
    var b = svg.getBoundingClientRect();
    return {x: vb.x + (cx - b.left) / b.width * W / vb.s, y: vb.y + (cy - b.top) / b.height * H / vb.s};
  };
  var zoomAt = function(s, m){  /* to scale s, the map point m staying where it is on the screen */
    var k = vb.s / s;
    vb.x = m.x - (m.x - vb.x) * k; vb.y = m.y - (m.y - vb.y) * k; vb.s = s;
    paint();
  };
  var stepTo = function(s, m){  /* the buttons: a short glide, or a step when the reader asks for less motion */
    var turn = ++glide, s0 = vb.s, t0 = 0;
    s = Math.min(maxS(), Math.max(1, s));
    if (lessMotion() || !window.requestAnimationFrame) { zoomAt(s, m); return; }
    var frame = function(t){
      if (turn !== glide) { return; }
      if (!t0) { t0 = t; }
      var p = Math.min(1, (t - t0) / 180), e = 1 - Math.pow(1 - p, 3);
      zoomAt(s0 * Math.pow(s / s0, e), m);
      if (p < 1) { window.requestAnimationFrame(frame); }
    };
    window.requestAnimationFrame(frame);
  };
  var middle = function(){ return {x: vb.x + W / vb.s / 2, y: vb.y + H / vb.s / 2}; };
  bIn.addEventListener("click", function(){ stepTo(vb.s * 1.6, middle()); });
  bOut.addEventListener("click", function(){ stepTo(vb.s / 1.6, middle()); });
  bAll.addEventListener("click", function(){ stepTo(1, middle()); });
  /* fingers and a held mouse: one moves the map while it is close, two pinch it, about the point between them */
  var pts = {}, start = null, dragged = false;
  var held = function(){ return Object.keys(pts).map(function(k){ return pts[k]; }); };
  var begin = function(){  /* the gesture starts again from here each time a finger lands or lifts */
    var h = held(), a = h[0], b = h[1];
    if (!a) { start = null; return; }
    var c = b ? {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2} : {x: a.x, y: a.y};
    start = {s: vb.s, m: toMap(c.x, c.y), d: b ? Math.hypot(a.x - b.x, a.y - b.y) : 0};
  };
  svg.addEventListener("pointerdown", function(e){
    if (e.pointerType === "mouse" && e.button !== 0) { return; }
    glide += 1;
    if (!held().length) { dragged = false; }
    pts[e.pointerId] = {x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, mouse: e.pointerType === "mouse"};
    begin();
  });
  svg.addEventListener("pointermove", function(e){
    var p = pts[e.pointerId];
    if (!p || !start) { return; }
    p.x = e.clientX; p.y = e.clientY;
    var h = held();
    if (!dragged && (h.length > 1 || Math.hypot(p.x - p.x0, p.y - p.y0) > 6)) {
      dragged = true;
      view.classList.add("dragging");
      if (p.mouse && svg.setPointerCapture) { try { svg.setPointerCapture(e.pointerId); } catch (err) { /* the mouse is already gone */ } }
    }
    if (!dragged || (h.length === 1 && vb.s <= 1.001)) { return; }  /* the whole map: a drag is the page's */
    var a = h[0], b = h[1], b2 = svg.getBoundingClientRect();
    var c = b ? {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2} : {x: a.x, y: a.y};
    var s = b && start.d ? start.s * Math.hypot(a.x - b.x, a.y - b.y) / start.d : vb.s;
    vb.s = Math.min(maxS(), Math.max(1, s));
    vb.x = start.m.x - (c.x - b2.left) / b2.width * W / vb.s;
    vb.y = start.m.y - (c.y - b2.top) / b2.height * H / vb.s;
    paint();
    if (h.length === 1 && vb.s <= 1.001) { begin(); }
    e.preventDefault();
  });
  var lift = function(e){
    if (!pts[e.pointerId]) { return; }
    delete pts[e.pointerId];
    if (!held().length) { view.classList.remove("dragging"); }
    begin();
  };
  ["pointerup", "pointercancel"].forEach(function(t){ svg.addEventListener(t, lift); });
  svg.addEventListener("click", function(e){ if (dragged) { e.preventDefault(); e.stopPropagation(); dragged = false; } }, true);
  svg.addEventListener("dragstart", function(e){ e.preventDefault(); });  /* a held mouse moves the map, not the link */
  svg.addEventListener("wheel", function(e){
    if (!e.ctrlKey && !e.metaKey) { return; }  /* a plain wheel scrolls the page */
    e.preventDefault();
    glide += 1;
    zoomAt(Math.min(maxS(), Math.max(1, vb.s * Math.exp(-e.deltaY / 150))), toMap(e.clientX, e.clientY));
  }, {passive: false});
  view.addEventListener("focusin", function(e){  /* a place reached with Tab, while the map is close: into view (on the frame:
     a focus listener on the svg itself would put the svg in the Tab order) */
    var a = e.target.closest && e.target.closest("a");
    if (!a || vb.s <= 1.001 || !a.getBBox) { return; }
    var bb = a.getBBox(), w = W / vb.s, h = H / vb.s;
    if (bb.x >= vb.x && bb.y >= vb.y && bb.x + bb.width <= vb.x + w && bb.y + bb.height <= vb.y + h) { return; }
    vb.x = bb.x + bb.width / 2 - w / 2; vb.y = bb.y + bb.height / 2 - h / 2;
    paint();
  });
  window.addEventListener("resize", paint);
  paint();
});
/* name previews: a linked name in the story (data-pv-t) shows a small card with its picture, if it has one, and one
   line. Hover or keyboard focus on a desktop; on a touch screen the first tap shows the card and the second (or Open)
   follows the link. Without this file every name is a plain link. */
var pvLinks = document.querySelectorAll("a[data-pv-t]");
if (pvLinks.length) {
  var fine = !!(window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches);
  var card = document.createElement("div");
  card.className = "pv"; card.id = "pv"; card.setAttribute("role", "tooltip"); card.hidden = true;
  document.body.appendChild(card);
  var cur = null, timer = null;
  var el = function(tag, cls, text){ var n = document.createElement(tag); if (cls) { n.className = cls; } if (text) { n.textContent = text; } return n; };
  var place = function(a){
    var r = a.getBoundingClientRect(), w = card.offsetWidth, h = card.offsetHeight, vw = document.documentElement.clientWidth;
    var x = Math.min(Math.max(8, r.left), vw - w - 8), y = r.bottom + 8;
    if (y + h > window.innerHeight - 8 && r.top - h - 8 > 0) { y = r.top - h - 8; }
    card.style.left = (x + window.pageXOffset) + "px"; card.style.top = (y + window.pageYOffset) + "px";
  };
  var hide = function(){
    clearTimeout(timer);
    if (cur) { cur.classList.remove("pv-on"); cur.removeAttribute("aria-describedby"); }
    cur = null; card.hidden = true;
  };
  var show = function(a, touch){
    clearTimeout(timer);
    if (cur && cur !== a) { cur.classList.remove("pv-on"); cur.removeAttribute("aria-describedby"); }
    cur = a; a.classList.add("pv-on"); a.setAttribute("aria-describedby", "pv");
    while (card.firstChild) { card.removeChild(card.firstChild); }
    var src = a.getAttribute("data-pv-i"), kind = a.getAttribute("data-pv-k") === "face" ? "face" : "wide";
    card.className = "pv" + (src && kind === "face" ? " pv-face" : "") + (touch ? " touch" : "");
    if (src) {
      var box = el("span", "pv-img " + kind), img = el("img");
      img.src = src; img.alt = "";
      if (a.getAttribute("data-pv-z")) { img.style.cssText = a.getAttribute("data-pv-z"); }
      else if (a.getAttribute("data-pv-f")) { img.style.objectPosition = a.getAttribute("data-pv-f"); }
      img.addEventListener("load", function(){ if (cur === a) { place(a); } });
      box.appendChild(img); card.appendChild(box);
    }
    var body = el("span", "pv-body");
    body.appendChild(el("span", "pv-t", a.getAttribute("data-pv-t")));
    if (a.getAttribute("data-pv-s")) { body.appendChild(el("span", "pv-s", a.getAttribute("data-pv-s"))); }
    if (a.getAttribute("data-pv-x")) { body.appendChild(el("span", "pv-x", a.getAttribute("data-pv-x"))); }
    if (touch) { var go = el("a", "pv-open", "Open →"); go.href = a.href; body.appendChild(go); }
    card.appendChild(body);
    card.hidden = false; place(a);
  };
  Array.prototype.forEach.call(pvLinks, function(a){
    if (fine) {
      a.addEventListener("mouseenter", function(){ clearTimeout(timer); timer = setTimeout(function(){ show(a, false); }, 90); });
      a.addEventListener("mouseleave", function(){ clearTimeout(timer); timer = setTimeout(hide, 90); });
      a.addEventListener("focus", function(){ show(a, false); });
      a.addEventListener("blur", hide);
    } else {
      a.addEventListener("click", function(e){ if (cur !== a) { e.preventDefault(); show(a, true); } });
    }
  });
  document.addEventListener("click", function(e){ if (cur && !e.target.closest("a[data-pv-t]") && !e.target.closest(".pv")) { hide(); } });
  document.addEventListener("keydown", function(e){ if (e.key === "Escape") { hide(); } });
  window.addEventListener("resize", hide);
}
/* songs: a link with data-song plays its song in place, one song at a time (the Codex's players included); press it
   again to pause. While it plays out of sight a small dock keeps a pause button in reach. Without this file the link
   opens the song. */
var songLinks = document.querySelectorAll("a[data-song]");
var players = document.querySelectorAll("audio");
var hushPlayers = function(except){ Array.prototype.forEach.call(players, function(p){ if (p !== except && !p.paused) { p.pause(); } }); };
if (songLinks.length && typeof Audio === "function") {
  var tune = new Audio(), from = null, inView = true;
  tune.preload = "none";
  var dock = document.createElement("div");
  dock.className = "song-dock"; dock.hidden = true;
  dock.innerHTML = '<a class="song" href="#" role="button" aria-pressed="true"><svg class="sg-i" viewBox="0 0 16 16" aria-hidden="true">' +
    '<path class="sg-play" d="M4 2.2v11.6L13.4 8z"/><path class="sg-pause" d="M3.5 2.5h3v11h-3zm6 0h3v11h-3z"/></svg><span class="sg-t"></span></a>' +
    '<button class="x" type="button" aria-label="Stop">×</button>';
  document.body.appendChild(dock);
  var dockBtn = dock.querySelector(".song");
  var watch = typeof IntersectionObserver === "function" ? new IntersectionObserver(function(es){
    es.forEach(function(en){ if (en.target === from) { inView = en.isIntersecting; } });
    paint();
  }) : null;
  var paint = function(){
    var on = !!from && !tune.paused;
    Array.prototype.forEach.call(songLinks, function(a){
      var me = a === from;
      a.classList.toggle("on", me && on);
      a.setAttribute("aria-pressed", String(me && on));
      if (!me) { a.style.removeProperty("--p"); }
    });
    dockBtn.classList.toggle("on", on);
    dockBtn.setAttribute("aria-pressed", String(on));
    dockBtn.setAttribute("aria-label", (on ? "Pause " : "Play ") + (from ? from.getAttribute("data-song") : ""));
    dock.hidden = !from || (inView && !!watch);
  };
  var stop = function(){
    tune.pause();
    if (from && watch) { watch.unobserve(from); }
    if (from) { from.style.removeProperty("--p"); }
    from = null; inView = true; dockBtn.style.removeProperty("--p"); paint();
  };
  var toggle = function(){
    if (!tune.paused) { tune.pause(); return; }
    hushPlayers(null);
    var pr = tune.play();
    if (pr && pr.catch) { pr.catch(paint); }
  };
  Array.prototype.forEach.call(songLinks, function(a){
    a.setAttribute("role", "button");
    a.setAttribute("aria-pressed", "false");
    a.addEventListener("click", function(e){
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) { return; }
      e.preventDefault();
      if (from === a) { toggle(); return; }
      stop();
      from = a; tune.src = a.getAttribute("href");
      dock.querySelector(".sg-t").textContent = a.getAttribute("data-song");
      if (watch) { watch.observe(a); }
      toggle();
    });
  });
  dockBtn.addEventListener("click", function(e){ e.preventDefault(); toggle(); });
  dock.querySelector(".x").addEventListener("click", stop);
  tune.addEventListener("play", paint);
  tune.addEventListener("pause", paint);
  tune.addEventListener("ended", stop);
  tune.addEventListener("timeupdate", function(){
    if (!from || !tune.duration) { return; }
    var p = (100 * tune.currentTime / tune.duration).toFixed(1) + "%";
    from.style.setProperty("--p", p); dockBtn.style.setProperty("--p", p);
  });
  Array.prototype.forEach.call(players, function(p){ p.addEventListener("play", function(){ tune.pause(); hushPlayers(p); }); });
} else {
  Array.prototype.forEach.call(players, function(p){ p.addEventListener("play", function(){ hushPlayers(p); }); });
}
/* a link to a folded entry or section (a Codex entry, a panel on Darrow's page) opens it, and every jump to a place on
   a page lands below the masthead's spot with the masthead put away */
var openTarget = function(){
  var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id);
  if (!t) { return; }
  var d = t.tagName === "DETAILS" ? t : t.querySelector(":scope > details");
  if (d && !d.open) { d.open = true; }
  for (var p = t.parentElement; p; p = p.parentElement) { if (p.tagName === "DETAILS" && !p.open) { p.open = true; } }
  hold();
  t.scrollIntoView({block: "start", behavior: "instant"});
};
/* a chapter's blocks fold (build_site.py opens the newest block and the one before it on the current chapter, the first on
   any other): a page opened at one block opens that block and the one before it, and folds the rest */
var foldTo = function(){
  var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id);
  var blocks = Array.prototype.slice.call(document.querySelectorAll(".reader > section.scene"));
  var i = t && t.closest ? blocks.indexOf(t.closest(".reader > section.scene")) : -1;
  if (i < 0) { return; }
  blocks.forEach(function(b, k){ var d = b.querySelector(":scope > details.fold"); if (d) { d.open = k === i || k === i - 1; } });
};
foldTo();
openTarget();
window.addEventListener("hashchange", openTarget);
/* the page may still grow or shrink once its fonts and pictures arrive: until the reader moves, land on the target again */
var moved = false;
["wheel", "touchstart", "keydown"].forEach(function(t){ window.addEventListener(t, function(){ moved = true; }, {passive:true, once:true}); });
var settle = function(){ if (!moved && location.hash) { openTarget(); } };
if (document.fonts && document.fonts.ready) { document.fonts.ready.then(settle); }
window.addEventListener("load", settle);
/* the reader's place. On a chapter or a tale, this tab remembers which blocks were open and the line at the top of the
   screen, so a reload, or coming back, lands there again (a link to a block still wins). On a chapter, this device
   remembers the furthest block read (a line of its prose at the top of the screen): Now and the Chronicle's index then
   make that Continue reading while it is behind the newest, which keeps a button of its own. */
var scenes = Array.prototype.slice.call(document.querySelectorAll(".reader > section.scene"));
var reader = document.querySelector(".reader[data-ch]");
if (scenes.length) {
  var HERE = "unk.here:" + location.pathname;
  var folds = scenes.map(function(s){ return s.querySelector(":scope > details.fold"); });
  var save = function(){
    var m = topMark();
    if (!m) { return; }
    keep("sessionStorage", HERE, {i: m.i, frac: m.frac, y: m.y, open: folds.map(function(d){ return d ? d.open : null; })});
    var sc = m.el.closest(".scene-body") && m.el.closest(".reader > section.scene");
    if (!reader || !sc || window.pageYOffset <= 0) { return; }
    var ch = Number(reader.getAttribute("data-ch")), k = scenes.indexOf(sc), far = kept("localStorage", "unk.read");
    if (far && (far.ch > ch || (far.ch === ch && far.k >= k))) { return; }
    var t = document.querySelector(".ch-title"), lbl = t && t.querySelector(".lbl"), h = sc.querySelector(".scene-h");
    var n = h && h.querySelector(".scene-n"), nt = n ? n.textContent : "";
    var label = (lbl ? lbl.textContent : "") + (h ? " · " + (nt ? nt + " — " : "") + h.textContent.slice(nt.length) : "");
    keep("localStorage", "unk.read", {ch: ch, k: k, href: location.pathname + "#" + sc.id, label: label});
  };
  var saveSoon = null;
  window.addEventListener("scroll", function(){ clearTimeout(saveSoon); saveSoon = setTimeout(save, 400); }, {passive: true});
  folds.forEach(function(d){ if (d) { d.addEventListener("toggle", function(){ clearTimeout(saveSoon); saveSoon = setTimeout(save, 400); }); } });
  window.addEventListener("pagehide", save);
  var navType = ((performance.getEntriesByType && performance.getEntriesByType("navigation")[0]) || {}).type
    || ({1: "reload", 2: "back_forward"})[(performance.navigation || {}).type];
  var was = location.hash ? null : kept("sessionStorage", HERE);
  if (was && was.open && (navType === "reload" || navType === "back_forward")) {
    if ("scrollRestoration" in history) { history.scrollRestoration = "manual"; }
    folds.forEach(function(d, k){ if (d && typeof was.open[k] === "boolean") { d.open = was.open[k]; } });
    var back = function(){
      var el = !moved && document.querySelectorAll(MARKS)[was.i];
      if (el) { if (window.pageYOffset > 0 || was.i > 0) { hold(); } toMark({el: el, frac: was.frac || 0, y: was.y || 0}); }
    };
    back();
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(back); }
    window.addEventListener("load", back);
  }
}
var newest = document.querySelector(".btn-row[data-newest]"), far = newest && kept("localStorage", "unk.read");
if (far && typeof far.href === "string" && /^\/[^\/]/.test(far.href) && far.label) {
  var nw = newest.getAttribute("data-newest").split(":").map(Number);
  if (far.ch < nw[0] || (far.ch === nw[0] && far.k < nw[1])) {
    var go = newest.querySelector(".btn");
    go.textContent = "The newest"; go.classList.add("ghost");
    var row = document.createElement("div"), b = document.createElement("a"), note = document.createElement("a");
    row.className = "btn-row"; b.className = "btn"; note.className = "btn-note";
    b.href = note.href = far.href;
    b.textContent = "Continue reading"; note.textContent = "Where you stopped: " + far.label;
    row.appendChild(b); row.appendChild(note);
    newest.parentNode.insertBefore(row, newest);
  }
}
})();
