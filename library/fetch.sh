#!/bin/sh
# Downloads every library clip into $CLIPS (default /tmp/mk/clips).
D=${CLIPS:-/tmp/mk/clips}; mkdir -p "$D"
python3 -c "import json;[print(k,v['url']) for k,v in json.load(open('$(dirname "$0")/clips.json'))['clips'].items()]" | while read id u; do
  [ -s "$D/$id.mp4" ] || curl -sf -o "$D/$id.mp4" "$u" || echo "FAILED $id"
done
