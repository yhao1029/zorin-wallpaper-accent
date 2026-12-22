#!/usr/bin/env python3
"""Watch the GNOME wallpaper and recolour Zorin's theme to match it.

- Extracts the wallpaper's main accent hue.
- If it exactly matches (±1.5°) one of Zorin's built-in colours, uses that theme.
- Otherwise generates ~/.themes/ZorinWallpaper<hue>-{Dark,Light} and applies it.
- Near-colourless wallpapers fall back to ZorinGrey.
Only runs when the wallpaper changes, so manual picks in Zorin Appearance stay until then.
Usage: wallpaper_accent.py [--once [IMAGE]]
"""
import colorsys, importlib.util, json, re, shutil, sys, urllib.parse
from pathlib import Path
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from PIL import Image

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("make_theme", HERE / "make_theme.py")
make_theme = importlib.util.module_from_spec(spec); spec.loader.exec_module(make_theme)

STATE = HERE / "state.json"
PREFIX = "Wallpaper"
EXACT_TOL = 1.5          # degrees; only a true coincidence reuses a stock colour
GREY_THRESHOLD = 0.04    # fraction of "colourful weight" below which the image is treated as grey

def log(*a): print(*a, flush=True)

def stock_hues():
    out = {}
    for c in ("Blue", "Green", "Yellow", "Orange", "Red", "Purple", "Brown"):
        css = Path(f"/usr/share/themes/Zorin{c}-Light/gtk-4.0/gtk.css")
        m = css.exists() and re.search(r"accent_bg_color\s+#([0-9a-fA-F]{6})", css.read_text())
        if m:
            r, g, b = (int(m.group(1)[i:i+2], 16) / 255 for i in (0, 2, 4))
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            out[c] = (h * 360, s)
    return out

def extract_hue(path):
    img = Image.open(path); img.draft("RGB", (256, 256))
    img = img.convert("RGB"); img.thumbnail((128, 128))
    px = list(img.getdata())
    bins = [0.0] * 72                       # 5° bins
    total = 0.0
    hs = []
    for r, g, b in px:
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.18 or v < 0.18: continue
        w = s * v * min(1.0, v * 1.4)       # favour vivid, not-too-dark colours
        bins[int(h * 72) % 72] += w; total += w; hs.append((h * 360, w))
    if total / max(1, len(px)) < GREY_THRESHOLD:
        return None, None
    smooth = [bins[i - 2] * .5 + bins[i - 1] + bins[i] * 1.5 + bins[(i + 1) % 72] + bins[(i + 2) % 72] * .5 for i in range(72)]
    peak = max(range(72), key=smooth.__getitem__) * 5 + 2.5
    import math
    x = y = sw = sat = 0.0
    for h, w in hs:
        d = (h - peak + 180) % 360 - 180
        if abs(d) <= 20:
            x += math.cos(math.radians(h)) * w; y += math.sin(math.radians(h)) * w; sw += w
    hue = math.degrees(math.atan2(y, x)) % 360
    return round(hue), sw / total

def wallpaper_path():
    bg = Gio.Settings.new("org.gnome.desktop.background")
    dark = Gio.Settings.new("org.gnome.desktop.interface").get_string("color-scheme") == "prefer-dark"
    uri = bg.get_string("picture-uri-dark" if dark else "picture-uri") or bg.get_string("picture-uri")
    p = Path(urllib.parse.unquote(urllib.parse.urlparse(uri).path))
    if p.suffix == ".xml" and p.exists():   # slideshow: use its first image
        m = re.search(r"<file>\s*([^<]+?)\s*</file>", p.read_text(errors="ignore"))
        if m: p = Path(m.group(1))
    return p

def current_variant():
    t = Gio.Settings.new("org.gnome.desktop.interface").get_string("gtk-theme")
    if t.endswith("-Light"): return "Light"
    if t.endswith("-Dark"): return "Dark"
    return "Dark" if Gio.Settings.new("org.gnome.desktop.interface").get_string("color-scheme") == "prefer-dark" else "Light"

def apply(base):                            # base like "ZorinGreen" or "ZorinWallpaper212"
    v = current_variant()
    at = Gio.Settings.new("com.zorin.desktop.auto-theme")
    at.set_string("day-theme", f"{base}-Light"); at.set_string("night-theme", f"{base}-Dark")
    iface = Gio.Settings.new("org.gnome.desktop.interface")
    iface.set_string("gtk-theme", f"{base}-{v}"); iface.set_string("icon-theme", f"{base}-{v}")
    Gio.Settings.new("org.gnome.shell.extensions.user-theme").set_string("name", f"{base}-{v}")
    Gio.Settings.sync()

def cleanup(keep):
    for root in (Path.home() / ".themes", Path.home() / ".local/share/icons"):
        for d in root.glob(f"Zorin{PREFIX}*"):
            if not any(d.name.startswith(k + "-") for k in keep):
                shutil.rmtree(d, ignore_errors=True)

def process(path=None, force=False):
    path = Path(path) if path else wallpaper_path()
    if not path.is_file():
        log("wallpaper not found:", path); return
    key = f"{path}:{path.stat().st_mtime_ns}"
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if not force and state.get("key") == key:
        return
    try:
        hue, share = extract_hue(path)
    except Exception as e:
        log("cannot read wallpaper:", path, e); return
    if hue is None:
        base = "ZorinGrey"
    else:
        base = None
        for name, (h, s) in stock_hues().items():
            if name != "Brown" and abs((hue - h + 180) % 360 - 180) <= EXACT_TOL:
                base = f"Zorin{name}"
        if base is None:
            base = f"Zorin{PREFIX}{hue:03d}"
            if any((Path.home() / ".themes" / f"{base}-{v}" / ".accent-rev").read_text() != make_theme.REV
                   if (Path.home() / ".themes" / f"{base}-{v}" / ".accent-rev").exists() else True
                   for v in ("Dark", "Light")):
                make_theme.build(f"{PREFIX}{hue:03d}", hue)
    apply(base)
    prev = state.get("base", "")
    cleanup({base, prev})
    STATE.write_text(json.dumps({"key": key, "base": base, "hue": hue}))
    log(f"{path.name}: hue={hue} -> {base}")

def main():
    if "--once" in sys.argv:
        i = sys.argv.index("--once")
        process(sys.argv[i + 1] if len(sys.argv) > i + 1 else None, force=True); return
    bg = Gio.Settings.new("org.gnome.desktop.background")
    pending = [0]
    def fire():
        pending[0] = 0; process(); return False
    def changed(*_):
        if pending[0]: GLib.source_remove(pending[0])
        pending[0] = GLib.timeout_add(1500, fire)
    bg.connect("changed::picture-uri", changed)
    bg.connect("changed::picture-uri-dark", changed)
    process()                                # catch changes made while not running
    GLib.MainLoop().run()

if __name__ == "__main__":
    main()
