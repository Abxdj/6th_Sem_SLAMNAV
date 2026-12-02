#!/bin/bash
# Stop running record.sh parts. Usage: stop_record.sh [ref|cam|all]   (default all)
W=${1:-all}; PAT="[r]os2 bag record -o /home/arjuna/slamnav/robot/bags/"
[ "$W" != all ] && PAT="${PAT}[a-z0-9_]*_s[12]_${W} "
B=$(pgrep -f "$PAT"); [ -n "$B" ] && { kill -INT $B; echo "stopping bag(s) $B"; } || echo "no matching recording running"
