#!/bin/sh
# Save the Minecraft world and turn the computer off.
# A "check" request only records that the button path works.
request=/run/lan-status/shutdown-request
action=$(cat "$request" 2>/dev/null || true)
rm -f "$request"
case "$action" in
poweroff)
	systemctl stop minecraft
	systemctl poweroff
	;;
check)
	echo "shutdown check ok"
	;;
*)
	echo "ignored shutdown request"
	;;
esac
