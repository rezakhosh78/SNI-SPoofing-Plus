#!/bin/sh
set -e
cd "$(dirname "$0")"
echo "START build of SNI Spoofing Plus from src/sni_spoofing_plus"
find src -name __pycache__ -type d -prune -exec rm -rf {} +
python3 -m zipapp src -c -m "sni_spoofing_plus.cli:main" -p "/usr/bin/env python3" -o sni-spoofing-plus
python3 -m zipapp src -c -m "sni_spoofing_plus.easy:main" -p "/usr/bin/env python3" -o sni-spoofing-plus-easy
ls -l sni-spoofing-plus sni-spoofing-plus-easy
chmod +x sni-spoofing-plus sni-spoofing-plus-easy
echo "..."
echo "run it with: ./sni-spoofing-plus help"

