// What the page gets: WardrobeFigure.has (the pieces the figure can wear) and WardrobeFigure.mount (put him on a canvas).
import {Figure, VIEWS} from './figure.js';
import {MOODS} from './stage.js';
import {has} from './has.js';
async function mount(canvas, o) {
  const f = new Figure(canvas, o.base, o); f.size(); await f.load(); f.hook();
  const box = canvas.parentElement; new ResizeObserver(() => f.size()).observe(box);
  if (window.IntersectionObserver) new IntersectionObserver(es => { f.off = !es[es.length - 1].isIntersecting; f.last = 0; }).observe(box);
  return f;
}
window.WardrobeFigure = {has, views: Object.keys(VIEWS), moods: Object.keys(MOODS), mount};
