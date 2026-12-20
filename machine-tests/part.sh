#!/bin/bash
# Run part.py in FreeCAD's GUI, off screen, and show what it reports. macOS.
#
#     machine-tests/part.sh
#
# FreeCAD runs on copies of its two settings files, so the real ones are left alone, and is stopped after
# five minutes if it has not finished: a dialog nobody can see would keep it waiting for ever.

here="$(cd "$(dirname "$0")" && pwd)"
app="${FREECAD_APP:-/Applications/FreeCAD.app}"
settings="$(ls -d "$HOME"/Library/Preferences/FreeCAD/v* 2>/dev/null | tail -1)"
work="$(mktemp -d)"
cp "${settings:-$HOME/Library/Preferences/FreeCAD}"/{user,system}.cfg "$work"/ 2>/dev/null

# FreeCAD runs a file given on its command line only if it is a macro; a .py is opened in the editor.
cat > "$work/part.FCMacro" <<EOF
import runpy
import FreeCAD
import FreeCADGui
try:
    runpy.run_path(r"$here/part.py")
finally:
    for name in list(FreeCAD.listDocuments()):  # or FreeCAD asks whether to save one, in a dialog nobody sees
        FreeCAD.closeDocument(name)
    FreeCADGui.getMainWindow().close()
EOF

REPORT="$work/report.txt" QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/FreeCAD" \
    -u "$work/user.cfg" -s "$work/system.cfg" "$work/part.FCMacro" > "$work/freecad.txt" 2>&1 &
freecad=$!
for _ in $(seq 300); do
    kill -0 "$freecad" 2>/dev/null || break
    sleep 1
done
if kill -0 "$freecad" 2>/dev/null; then
    kill "$freecad"
    echo "FreeCAD did not finish and was stopped. Its own output: $work/freecad.txt"
fi
cat "$work/report.txt" 2>/dev/null || echo "no report. FreeCAD's own output: $work/freecad.txt"
grep -q '^done$' "$work/report.txt" 2>/dev/null && ! grep -q 'Traceback\|SOMETHING ELSE\|MISSING' "$work/report.txt"
