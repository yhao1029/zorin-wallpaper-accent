#!/usr/bin/env python3
"""Generate a custom Zorin colour theme (GTK3/GTK4/libadwaita/Shell/icons)
by hue-shifting the accent-dependent colours of the ZorinRed themes.

Usage: make_theme.py NAME HUE_DEGREES      e.g. make_theme.py Pink 335
Creates ~/.themes/Zorin<NAME>-{Dark,Light} and ~/.local/share/icons/Zorin<NAME>-{Dark,Light}
Nothing under /usr is modified.
"""
import colorsys, os, re, shutil, subprocess, sys
from pathlib import Path

SRC, REF = "Red", "Yellow"          # Red = base to recolour; Yellow = reference to detect accent colours
RED_HUE = 0.0
REV = "2"                         # bump to force cached generated themes to rebuild
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,\s*[\d.]+\s*)?\)")
TEXT_EXT = {".css", ".svg", ".theme", ".xpm", ""}

def colours(text):
    s = {m.group(1).lower() for m in HEX.finditer(text)}
    s |= {"%02x%02x%02x" % tuple(int(x) for x in m.groups()[:3]) for m in RGB.finditer(text)}
    return s

def collect(root):
    out = set()
    for p in Path(root).rglob("*"):
        if p.is_file() and not p.is_symlink() and p.suffix in TEXT_EXT | {".gtkrc"} or p.name == "gtkrc":
            try: out |= colours(p.read_text(errors="ignore"))
            except (IsADirectoryError, OSError): pass
    return out

def shift(hex6, hue):
    r, g, b = (int(hex6[i:i+2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    h = (h - RED_HUE / 360 + hue / 360) % 1
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return "%02x%02x%02x" % tuple(round(v * 255) for v in (r, g, b))

def sub_colours(text, accent, hue):
    def hx(m):
        c = m.group(1).lower()
        return "#" + shift(c, hue) if c in accent else m.group(0)
    def rg(m):
        c = "%02x%02x%02x" % tuple(int(x) for x in m.groups()[:3])
        if c not in accent: return m.group(0)
        n = shift(c, hue); vals = ", ".join(str(int(n[i:i+2], 16)) for i in (0, 2, 4))
        return f"rgba({vals}{m.group(4)})" if m.group(4) else f"rgb({vals})"
    return RGB.sub(rg, HEX.sub(hx, text))

def recolour_tree(src, ref, dst, hue, new_name, old_name):
    accent = collect(src) - collect(ref)          # fallback only, when line counts differ
    if dst.exists(): shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)
    for p in dst.rglob("*"):
        if p.is_symlink() or not p.is_file(): continue
        if p.name == "icon-theme.cache": p.unlink(); continue
        if not (p.suffix in TEXT_EXT or p.name == "gtkrc"): continue
        try: t = p.read_text()
        except (UnicodeDecodeError, OSError): continue
        rp = ref / p.relative_to(dst)
        try: rl = rp.read_text(errors="ignore").split("\n") if rp.is_file() else None
        except OSError: rl = None
        lines = t.split("\n")
        if rl is not None and len(rl) == len(lines):
            # per-line: only recolour colours that differ between Red and Yellow at the same position,
            # so shared colours (e.g. the destructive/error red) are left alone
            n = "\n".join(sub_colours(l, colours(l) - colours(r), hue) for l, r in zip(lines, rl))
        else:
            n = sub_colours(t, accent, hue)
        if p.name == "index.theme": n = n.replace(old_name, new_name).replace("red highlights", "custom highlights")
        if n != t: p.write_text(n)
    return len(accent)

def main():
    build(sys.argv[1], float(sys.argv[2]))

def build(name, hue):
    home = Path.home()
    for v in ("Dark", "Light"):
        new, old = f"Zorin{name}-{v}", f"Zorin{SRC}-{v}"
        k = recolour_tree(Path("/usr/share/themes") / old, Path("/usr/share/themes") / f"Zorin{REF}-{v}",
                          home / ".themes" / new, hue, new, old)
        print(f"theme {new}: {k} accent colours shifted")
        # gresource is only used by GDM; the shell user-theme reads gnome-shell.css
        (home / ".themes" / new / "gnome-shell" / "gnome-shell-theme.gresource").unlink(missing_ok=True)
        idst = home / ".local/share/icons" / new
        k = recolour_tree(Path("/usr/share/icons") / old, Path("/usr/share/icons") / f"Zorin{REF}-{v}", idst, hue, new, old)
        print(f"icons {new}: {k} accent colours shifted")
        (home / ".themes" / new / ".accent-rev").write_text(REV)
        if shutil.which("gtk-update-icon-cache"):
            subprocess.run(["gtk-update-icon-cache", "-qf", str(idst)])

if __name__ == "__main__":
    main()
