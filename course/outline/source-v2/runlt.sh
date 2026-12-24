export DISPLAY=:77 WINEDEBUG=-all; cd ~/.wine/drive_c/lt
for f in "$@"; do timeout 30 wine /tmp/w/ltx/LTspice.exe -b "C:\\lt\\$f.cir" </dev/null >/dev/null 2>&1; echo "== $f"; [ -f $f.log ] && tr -d '\0\r' < $f.log | grep -E '^[a-z0-9]+: |[Ee]rror|[Ff]atal|nknown|Harmonic Dist|not ' | grep -v "than recomm" | head -8 || echo NOLOG; done
