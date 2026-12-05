#!/usr/bin/env python3
"""Apply the playground's settings to the Rose-Pine-GTK-Theme sources (with rosepine-sharp.patch applied).

Usage: gtk_tune.py REPO [--accent rose] [--controls mono|accent] [--fields edge|flat] [--density normal|compact]
                        [--radius win,ctl,item,tab,chk] [--slider w,len,gap,track,radius]
Safe to run again with other values: every edit rewrites the same lines. Prints the install.sh command at the end.
"""
import argparse
import pathlib
import re
import sys

VARIANT = {"rose": "pink", "love": "red", "gold": "yellow", "pine": "green", "foam": "default", "iris": "purple"}
BEGIN, END = "// >>> playground", "// <<< playground"


def sub1(pattern, repl, text, what, flags=0):
    new, n = re.subn(pattern, repl, text, count=1, flags=flags)
    if n != 1:
        sys.exit(f"gtk_tune: could not find {what}; is rosepine-sharp.patch applied?")
    return new


def tune_variables(path, win, ctl, item):
    s = path.read_text()
    s = sub1(r"\$window-radius: [^;]+;", f"$window-radius: {win}px;", s, "$window-radius")
    s = sub1(r"\$modal-radius: [^;]+;", f"$modal-radius: {win}px;", s, "$modal-radius")
    s = sub1(r"\$corner-radius: [^;]+;", f"$corner-radius: {ctl}px;", s, "$corner-radius")
    s = sub1(r"\$menuitem-radius: [^;]+;", f"$menuitem-radius: {item}px;", s, "$menuitem-radius")
    path.write_text(s)


def tune_tweaks(path, compact):
    """Compact size set in the sources, so install.sh keeps the theme names (its -s compact adds a -Compact suffix)."""
    s = path.read_text()
    s = sub1(r"\$compact: '[^']*';", f"$compact: '{'true' if compact else 'false'}';", s, "$compact")
    path.write_text(s)


def tune_common(path, o):
    s = path.read_text()
    tab, chk = o["radius"][3], o["radius"][4]
    w, ln, gap, tr, rad = o["slider"]
    # tabs and checkboxes
    s = sub1(r"(%tabs_tab \{[^}]*?border-radius: )[^;]+;", rf"\g<1>{tab}px;", s, "%tabs_tab", re.S)
    s = sub1(r"(%check,\ncheck \{\n(?:\t-gtk-icon-size: 20px;\n)?\tborder-radius: )[^;]+;",
             rf"\g<1>{'50%' if chk >= 10 else str(chk) + 'px'};", s, "%check")
    # the Material You block and the pill block share one colour variable from here on
    start = s.index("// Material You style slider")
    head, tail = s[:start], s[start:]
    tail = tail.replace("$primary", "$m3-color")
    head = re.sub(r"\$m3-color: [^;]+;[^\n]*\n", "", head)
    color = "$text" if o["controls"] == "mono" else "$primary"
    s = head + f"$m3-color: {color}; // playground: slider colour\n" + tail
    s = sub1(r"\$m3-track: [^;]+;", f"$m3-track: {tr}px;", s, "$m3-track")
    s = sub1(r"\$m3-thumb-len: [^;]+;", f"$m3-thumb-len: {ln}px;", s, "$m3-thumb-len")
    s = sub1(r"\$m3-thumb-w: [^;]+;", f"$m3-thumb-w: {w}px;", s, "$m3-thumb-w")
    s = sub1(r"\$m3-gap: [^;]+;", f"$m3-gap: {gap}px;", s, "$m3-gap")
    radius = "999px" if rad >= 10 else f"{rad}px"
    if "$m3-radius:" in s:
        s = sub1(r"\$m3-radius: [^;]+;", f"$m3-radius: {radius};", s, "$m3-radius")
    else:
        s = sub1(r"(\$m3-gap: [^;]+;)", rf"\1\n\t$m3-radius: {radius};", s, "$m3-gap")
    s = s.replace("border-radius: $m3-track / 2;", "border-radius: min($m3-radius, $m3-track / 2);")
    s = s.replace("border-radius: $m3-thumb-w / 2;", "border-radius: min($m3-radius, $m3-thumb-w / 2);")
    # managed block at the end: monochrome controls and visible field edges
    s = re.sub(rf"\n?{re.escape(BEGIN)}.*?{re.escape(END)}\n", "\n", s, flags=re.S)
    extra = []
    if o["controls"] == "mono":
        extra.append("""check, radio {
\t&:checked, &:indeterminate {
\t\tcolor: $background;
\t\tbackground-color: $text;
\t\t&:hover { background-color: rgba($text, 0.85); }
\t\t&:disabled { color: $background; background-color: rgba($text, 0.35); }
\t}
}
treeview.view check, treeview.view radio {
\t&:checked, &:indeterminate { color: $background; background-color: $text; }
}
switch {
\t&:checked { background-color: $text; }
\tslider { background-color: $background; }
}
scale highlight, scale > trough > highlight { background-image: image($text); }
progressbar progress, levelbar block.filled { background-color: $text; }""")
    if o["fields"] == "edge":
        extra.append("entry, spinbutton:not(.vertical) { box-shadow: inset 0 0 0 1px rgba($text, 0.3); }")
    if extra:
        s = s.rstrip("\n") + f"\n\n{BEGIN}\n" + "\n".join(extra) + f"\n{END}\n"
    path.write_text(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--accent", choices=sorted(VARIANT), default="rose")
    ap.add_argument("--controls", choices=["mono", "accent"], default="accent")
    ap.add_argument("--fields", choices=["edge", "flat"], default="flat")
    ap.add_argument("--density", choices=["normal", "compact"], default="normal")
    ap.add_argument("--radius", default="6,4,3,2,3", help="windows,controls,menu items,tabs,checkboxes in px; 10 or more on checkboxes is a circle")
    ap.add_argument("--slider", default="4,26,3,6,10", help="thumb width,thumb length,gap,track,end radius in px; 10 is fully round")
    a = ap.parse_args()
    o = dict(controls=a.controls, fields=a.fields,
             radius=tuple(int(x) for x in a.radius.split(",")), slider=tuple(int(x) for x in a.slider.split(",")))
    if len(o["radius"]) != 5 or len(o["slider"]) != 5:
        sys.exit("gtk_tune: --radius and --slider take 5 numbers each")
    sass = pathlib.Path(a.repo) / "themes" / "src" / "sass"
    tune_variables(sass / "_variables.scss", *o["radius"][:3])
    tune_tweaks(sass / "_tweaks.scss", a.density == "compact")
    for name in ("_common-3.0.scss", "_common-4.0.scss"):
        tune_common(sass / "gtk" / name, o)
    flags = f"-t {VARIANT[a.accent]} -c dark light"
    print("sources updated. build with:")
    print(f"  cd {pathlib.Path(a.repo) / 'themes'} && ./install.sh -d ~/.themes -n Rosepine {flags}")


if __name__ == "__main__":
    main()
