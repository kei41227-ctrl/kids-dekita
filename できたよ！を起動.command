#!/bin/bash
# ダブルクリックで「できたよ！」アプリを起動します
cd "$(dirname "$0")"
echo "じゅんびちゅう..."
# 必要なものが無ければ入れる（初回だけ少し時間がかかります）
python3 -c "import flask"  2>/dev/null || pip3 install flask
python3 -c "import qrcode" 2>/dev/null || pip3 install qrcode
python3 app.py
