#!/bin/bash
# Double-click to start. The first start needs internet to install; after that it works offline.
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python is not installed. Install it from https://www.python.org/downloads/ and try again."
  read -n 1 -s -r -p "Press any key to close"; exit 1
fi
if ! python3 -c "import streamlit, pandas" >/dev/null 2>&1; then
  echo "First start: installing what the simulator needs. This takes a minute and needs internet, once."
  python3 -m pip install -r requirements.txt
fi
python3 -m streamlit run app.py
