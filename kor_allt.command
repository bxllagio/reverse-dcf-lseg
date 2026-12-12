#!/bin/bash
# Dubbelklicka för att köra om hela analysen (på befintlig data).
cd "$(dirname "$0")"
teknik/.venv/bin/python 2_kod/kor_allt.py
echo
read -p "Tryck Enter för att stänga."
