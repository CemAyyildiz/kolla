#!/bin/sh
# Runs inside the backup container: a compressed dump every 6 hours, dumps older than
# 7 days are pruned. The volume lives on the same host, so copy it elsewhere to be
# protected against losing the server itself.
set -u
DIR=/backups
INTERVAL_S=21600

while true; do
  file="$DIR/nobetci-$(date +%Y%m%d-%H%M%S).sql.gz"
  if pg_dump -h db -U nobetci nobetci | gzip > "$file.tmp" && [ -s "$file.tmp" ]; then
    mv "$file.tmp" "$file"
    echo "backup written: $file"
  else
    echo "backup FAILED" >&2
  fi
  # Only this script's own dump files, only inside the backup volume.
  find "$DIR" -maxdepth 1 -type f \( -name 'nobetci-*.sql.gz' -o -name 'nobetci-*.sql.gz.tmp' \) \
    -mtime +7 -delete
  sleep "$INTERVAL_S"
done
