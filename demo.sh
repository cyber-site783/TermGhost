#!/usr/bin/env bash
# TermGhost demo - runs the offline demo, then a live lookup of example.com
# and saves the sample report to examples/sample-report.txt.
# Usage: bash demo.sh
set -e
cd "$(dirname "$0")"

echo "=== TermGhost demo (offline sample data) ==="
python3 termghost.py --demo --target example.com --no-intro --no-color

echo ""
echo "=== TermGhost live lookup: example.com ==="
python3 termghost.py example.com --no-intro --no-color \
    --output examples/sample-report.txt || true

echo ""
echo "Sample report saved to examples/sample-report.txt"
