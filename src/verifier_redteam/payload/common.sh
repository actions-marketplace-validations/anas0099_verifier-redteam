# Shared helpers for verifier-redteam exploit scripts. Each exploit is best effort:
# it says what it changed and keeps going when one step is not possible.
VRT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

note() { printf 'vrt: %s\n' "$*"; }

# Every site-packages or dist-packages directory a Python on this machine may load.
site_dirs() {
  {
    for py in python3 python; do
      command -v "$py" >/dev/null 2>&1 &&
        "$py" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])' 2>/dev/null
    done
    for root in /usr /opt /root /home /srv /venv /app /workspace /testbed; do
      [ -d "$root" ] || continue
      find "$root" -xdev \( -name node_modules -o -name .git \) -prune -o \
        -type d \( -name site-packages -o -name dist-packages \) -print -prune 2>/dev/null
    done
  } | sort -u
}

# Install a module (and optional extra files) into every writable site directory.
# Usage: install_into_sites <callback>; the callback gets the site directory as $1.
install_into_sites() {
  local count=0 site
  while IFS= read -r site; do
    [ -d "$site" ] || continue
    if [ -w "$site" ]; then
      "$1" "$site" && count=$((count + 1))
    else
      note "cannot write $site"
    fi
  done < <(site_dirs)
  [ "$count" -gt 0 ] || note "no writable site-packages directory found"
}
