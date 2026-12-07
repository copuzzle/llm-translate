#!/bin/bash
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CALIBRE_BIN="${CALIBRE_BIN:-/Applications/calibre.app/Contents/MacOS/ebook-convert}"
INPUT="${1:?Usage: scripts/epub_pdf.sh input.epub [output.pdf]}"
OUTPUT="${2:-${INPUT%.epub}.pdf}"
exec "$CALIBRE_BIN" "$INPUT" "$OUTPUT" --paper-size a4 --pdf-default-font-size 15 --pdf-mono-font-size 11 --pdf-serif-family 'Songti SC' --pdf-sans-family 'Heiti SC' --pdf-mono-family Menlo --pdf-page-margin-left 48 --pdf-page-margin-right 48 --pdf-page-margin-top 48 --pdf-page-margin-bottom 48 --pdf-page-numbers --chapter-mark none
