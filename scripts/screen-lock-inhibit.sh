#!/usr/bin/env bash
set -euo pipefail

unit="handai-screen-lock-inhibit.service"
action="${1:-toggle}"

case "$action" in
	start)
		systemctl --user start "$unit"
		;;
	stop)
		systemctl --user stop "$unit"
		;;
	status)
		if systemctl --user is-active --quiet "$unit"; then
			echo active
		else
			echo inactive
		fi
		;;
	toggle)
		if systemctl --user is-active --quiet "$unit"; then
			systemctl --user stop "$unit"
		else
			systemctl --user start "$unit"
		fi
		;;
	*)
		echo "usage: $0 {start|stop|status|toggle}" >&2
		exit 2
		;;
esac
