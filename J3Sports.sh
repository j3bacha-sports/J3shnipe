#!/bin/sh
# Opens the J3Sports launcher.
here=$(dirname "$(readlink -f "$0")")
export PYTHONDONTWRITEBYTECODE=1
if ! python3 -c 'import gi; gi.require_version("Gtk", "4.0"); from gi.repository import Gtk' 2>/dev/null; then
	text="J3Sports needs Python, PyGObject and GTK 4. On Arch or CachyOS: sudo pacman -S python-gobject gtk4"
	echo "$text" >&2
	kdialog --error "$text" 2>/dev/null || zenity --error --text="$text" 2>/dev/null || notify-send "J3Sports" "$text" 2>/dev/null
	exit 1
fi
exec python3 "$here/launcher/j3sports.py"
