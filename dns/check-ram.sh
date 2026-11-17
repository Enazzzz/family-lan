#!/bin/sh
# Show installed RAM versus the amount Linux can actually use.
dmidecode -t 16
echo "====="
dmidecode -t 17
echo "====="
lsmem
echo "====="
journalctl -k -b --no-pager | grep -i -E 'Memory:|BIOS-e820' | head -40
