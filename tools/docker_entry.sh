#!/bin/sh
# The container's entry point: makes the Wine prefix on the first run, then runs the command.
# (Some Docker hosts, GitHub's among them, cannot run Wine while an image is being built.)
if [ ! -f "$WINEPREFIX/system.reg" ]; then
    WINEDLLOVERRIDES="mscoree=d;mshtml=d;winemenubuilder.exe=d" xvfb-run -a wineboot -i && wineserver -w
fi
exec "$@"
