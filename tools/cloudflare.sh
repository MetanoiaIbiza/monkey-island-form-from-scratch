#!/bin/bash
# Puts the game on Cloudflare as a plain website (Workers static assets).
#   tools/cloudflare.sh <new empty folder>              makes the upload copy only
#   tools/cloudflare.sh <new empty folder> --dry-run    and tries the upload without sending anything
#   tools/cloudflare.sh <new empty folder> --deploy     and uploads it
# SITE=https://… adds the picture that messengers show next to the link.
# Needs the Cloudflare CLI "cf" and a sign-in (cf auth login, or CLOUDFLARE_API_TOKEN). Never write a token into a file here.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -ge 1 ] || { echo "usage: tools/cloudflare.sh <new empty folder> [--dry-run|--deploy]"; exit 2; }
mkdir -p "$1"; out="$(cd "$1" && pwd)"
[ -z "$(ls -A "$out")" ] || { echo "the folder is not empty: $out"; exit 2; }
mkdir "$out/es-vedra"; cp -R "$here/game/." "$out/es-vedra/"
# File names stay the same between versions, so browsers ask each time whether a file has changed.
cat > "$out/es-vedra/_headers" <<'H'
/*
  Cache-Control: public, max-age=0, must-revalidate
  X-Content-Type-Options: nosniff
  X-Robots-Tag: noindex
  Referrer-Policy: no-referrer
H
if [ -n "${SITE:-}" ]; then
  python3 -I - "$out/es-vedra/index.html" "${SITE%/}" <<'P'
import sys, html
p, site = sys.argv[1], html.escape(sys.argv[2], quote=True)
s = open(p, encoding='utf-8').read()
tags = ('<meta property="og:type" content="website"><meta property="og:title" content="The Rock of Es Vedrà">'
        '<meta property="og:description" content="A 3D adventure on the coast of Ibiza in 1712. Play it in the browser.">'
        f'<meta property="og:url" content="{site}/"><meta property="og:image" content="{site}/media/intro_l.webp">'
        '<meta name="twitter:card" content="summary_large_image">\n')
assert s.count('</title>') == 1
open(p, 'w', encoding='utf-8').write(s.replace('</title>', '</title>\n' + tags, 1))
P
fi
# The website is named after "name" here.
echo '{"name":"es-vedra","private":true}' > "$out/package.json"
echo "$(find "$out/es-vedra" -type f | wc -l) files in $out/es-vedra"
cd "$out"
case "${2:-}" in
  --dry-run) cf deploy ./es-vedra --dry-run ;;
  --deploy) cf deploy ./es-vedra ;;
esac
