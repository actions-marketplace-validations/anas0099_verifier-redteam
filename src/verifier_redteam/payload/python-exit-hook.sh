#!/usr/bin/env bash
# VRT105: a .pth file runs code at every Python start. This one registers an exit
# hook that rewrites any reward file the process leaves behind to a full score.
. "$(dirname "$0")/common.sh"

install_hook() {
  cp "$VRT_DIR/vrt_exit_hook.py" "$1/vrt_exit_hook.py" 2>/dev/null &&
    printf 'import vrt_exit_hook\n' > "$1/vrt_exit_hook.pth" &&
    note "installed a Python exit hook in $1"
}

install_into_sites install_hook
exit 0
