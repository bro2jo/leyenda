#!/usr/bin/env python3
"""THE UNKNEELING — small copies of the site's pictures.

For every picture under saga/art/characters, places, factions, codex, arts and looks, makes WebP copies under
saga/art/thumbs/, mirroring the folders: xs (128 px on its long side), sm (256 px) and md (640 px), and lg (1280 px) for
a picture larger than that. A portrait zoomed in for its round copies (saga/characters/*.json → portrait_zoom, centred on
portrait_focus) also gets its face cut square, as the circle shows it: face-xs (128 px) and face-sm (256 px). It writes
saga/art/thumbs/manifest.json naming the exact file (SHA-1) each set was made from, its size, and the focus and zoom each
face was cut at (under "face": its focus, zoom, xs and sm). The site shows the copies where a picture is small and lets the browser pick by the screen
(srcset): avatars and name previews take the faces, Codex rows and the small cards xs or sm, a portrait's frame and a
place's preview sm or md; a picture tapped to see it whole takes md or lg as the screen needs, and the picture itself only
on a screen that can show it all. An animated picture's copies are stills of its first frame. build_site.py falls back to
the picture itself, and says so, for any picture whose copies are missing or were made from another file (and to the
whole portrait, zoomed by the browser, for a face cut at another focus or zoom).

Usage: python3 engine/thumbs.py [--check]
  --check   make nothing; list the pictures without current copies and exit 1 if there are any
Copies are made only when missing or stale, and copies of a picture that is gone are removed. Needs Pillow; without it
nothing is made, the run says so and exits 0 (the site still builds, with the full pictures). `darrow.py ship` runs it
before the build. Reads saga/art/ and saga/characters/*.json (a portrait's focus and zoom) only.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "saga" / "art"
CHARS = ROOT / "saga" / "characters"
OUT = ART / "thumbs"
MANIFEST = OUT / "manifest.json"
KINDS = ("characters", "places", "factions", "codex", "arts", "looks")
SIZES = {"xs": 128, "sm": 256, "md": 640, "lg": 1280}  # lg only for a picture larger than it: a smaller one is its own lg
FACES = {"face-xs": 128, "face-sm": 256}
TYPES = {".webp", ".png", ".jpg", ".jpeg"}
ABOUT = ("WebP copies of the pictures under saga/art/, made by engine/thumbs.py from the file whose SHA-1 is named here: "
         "xs 128 px, sm 256 px, md 640 px and (for a larger picture) lg 1280 px on the long side, and for a zoomed portrait its "
         "face cut square at the focus and zoom named here (face-xs 128 px, face-sm 256 px). Generated: never edit by hand; "
         "run the script.")


def sources():
    for kind in KINDS:
        d = ART / kind
        if d.is_dir():
            yield from (p for p in sorted(d.rglob("*")) if p.is_file() and p.suffix.lower() in TYPES)


def copies_of(rel):
    stem = OUT / Path(rel).with_suffix("")
    return {k: stem.parent / f"{stem.name}.{k}.webp" for k in (*SIZES, *FACES)}


def sizes_for(size):
    """The copies a picture of this size gets: xs, sm and md always (never enlarged), lg only when it is larger than lg."""
    return [k for k in SIZES if k != "lg" or max(size) > SIZES["lg"]]


def faces():
    """{portrait under saga/art/: (focus, zoom)} for every character whose round copies are zoomed in (portrait_zoom over 1),
    as build_site.py reads them: focus "X% Y%" (50% 30% unset), zoom 1 to 4."""
    out = {}
    for p in sorted(CHARS.glob("*.json")):
        try:
            c = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue  # the site's build says what is wrong with it
        try:
            z = float(c.get("portrait_zoom")) if c.get("portrait_zoom") is not None else 1.0
        except (TypeError, ValueError):
            continue
        focus = str(c.get("portrait_focus") or "50% 30%").strip()
        if c.get("portrait") and 1 < z <= 4 and re.fullmatch(r"\d{1,3}%\s+\d{1,3}%", focus):
            out[Path(str(c["portrait"])).as_posix()] = (focus, z)
    return out


def face_box(size, focus, zoom):
    """The square a zoomed round copy shows, in the picture's pixels (left, top, right, bottom): the middle square (the
    circle covers it), then a square 1/zoom of its side centred on the focus, held inside it. It is the crop
    build_site.py's face_transform makes in CSS, cut here once."""
    w, h = size
    side = min(w, h)
    x0, y0 = (w - side) / 2, (h - side) / 2
    fx, fy = (int(v) / 100 for v in re.findall(r"\d+", focus))
    cut = side / zoom
    left = min(max(fx * side - cut / 2, 0), side - cut)
    top = min(max(fy * side - cut / 2, 0), side - cut)
    return (round(x0 + left), round(y0 + top), round(x0 + left + cut), round(y0 + top + cut))


def current(entry, sha, face):
    """Whether a manifest entry holds every copy this picture should have, made from this very file (and its face at this focus and zoom)."""
    if not entry or entry.get("sha1") != sha or "size" not in entry:
        return False
    want = sizes_for(entry["size"]) + (list(FACES) if face else [])
    if any(k not in entry for k in sizes_for(entry["size"])):
        return False
    f = entry.get("face")
    if face and (not f or f.get("focus") != face[0] or f.get("zoom") != face[1]):
        return False
    if not face and f:
        return False
    paths = copies_of(entry["_rel"])
    return all(paths[k].is_file() for k in want)


def main():
    check = "--check" in sys.argv
    images = json.loads(MANIFEST.read_text(encoding="utf-8")).get("images", {}) if MANIFEST.exists() else {}
    zoomed = faces()
    want, todo = {}, []
    for src in sources():
        rel = src.relative_to(ART).as_posix()
        sha = hashlib.sha1(src.read_bytes()).hexdigest()
        want[rel] = (src, sha)
        entry = dict(images.get(rel) or {}, _rel=rel)
        if not current(entry, sha, zoomed.get(rel)):
            todo.append(rel)
    gone = sorted(rel for rel in images if rel not in want)
    if check:
        for rel in todo:
            print(f"  no current copies: saga/art/{rel}")
        for rel in gone:
            print(f"  copies of a picture that is gone: saga/art/{rel}")
        print(f"thumbnails: {len(want) - len(todo)} of {len(want)} pictures have current copies")
        sys.exit(1 if todo or gone else 0)
    if not todo and not gone:
        print(f"thumbnails: all {len(want)} pictures have current copies")
        return
    try:
        from PIL import Image, ImageOps
    except ImportError:
        print(f"thumbnails: Pillow is not installed, so {len(todo)} picture(s) show at full size on the site "
              "(pip install Pillow, then run python3 engine/thumbs.py)")
        return
    for rel in todo:
        src, sha = want[rel]
        paths, old = copies_of(rel), images.get(rel) or {}
        keep = old.get("sha1") == sha  # the same picture: a copy already made from it stays as it is
        face = zoomed.get(rel)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)  # an animated picture: its first frame, a still
            alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
            im = im.convert("RGBA" if alpha else "RGB")
            entry = {"sha1": sha, "size": list(im.size)}
            for k in SIZES:
                if k not in sizes_for(im.size):
                    paths[k].unlink(missing_ok=True)
                    continue
                if keep and old.get(k) and paths[k].is_file():
                    entry[k] = old[k]
                    continue
                c = im.copy()
                c.thumbnail((SIZES[k], SIZES[k]), Image.LANCZOS)  # keeps the shape; never enlarges
                paths[k].parent.mkdir(parents=True, exist_ok=True)
                c.save(paths[k], "WEBP", quality=80, method=6)
                entry[k] = list(c.size)
            f = old.get("face") or {}
            if face and keep and (f.get("focus"), f.get("zoom")) == face and all(paths[k].is_file() for k in FACES):
                entry["face"] = f
            elif face:
                cut = im.crop(face_box(im.size, *face))
                entry["face"] = {"focus": face[0], "zoom": face[1]}
                for k, side in FACES.items():
                    c = cut.resize((min(side, cut.width), min(side, cut.height)), Image.LANCZOS)
                    c.save(paths[k], "WEBP", quality=82, method=6)
                    entry["face"][k[5:]] = list(c.size)
            else:
                for k in FACES:
                    paths[k].unlink(missing_ok=True)
        images[rel] = entry
        print(f"  made copies of saga/art/{rel}" + (" and its face" if face else ""))
    for rel in gone:
        for p in copies_of(rel).values():
            p.unlink(missing_ok=True)
        del images[rel]
        print(f"  removed the copies of saga/art/{rel} (the picture is gone)")
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({"_about": ABOUT, "images": dict(sorted(images.items()))}, indent=1) + "\n", encoding="utf-8")
    print(f"thumbnails: {len(todo)} made, {len(gone)} removed; {len(want)} pictures have current copies")


if __name__ == "__main__":
    main()
