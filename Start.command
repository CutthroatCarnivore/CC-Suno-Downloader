#!/bin/zsh
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:8768/ | grep -q 'CC Suno Downloader'; then
  open -a 'Brave Browser' 'http://127.0.0.1:8768/'
else
  exec python3 server.py --open
fi
