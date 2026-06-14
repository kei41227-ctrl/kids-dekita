#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""できたよ！アプリ
2〜4歳向けのおしたく・タイマー・ガチャ・がんばりスタンプアプリ。
データはブラウザの localStorage に保存されるため、サーバーは画面の配信のみ。
同一ネットワーク（Wi-Fi / iPhoneテザリング）の iPhone から開ける。

起動時に、Macの全IPv4アドレスを調べて「iPhoneから開けそうなURL」を
優先度つきで表示し、おすすめURLのQRコードを出します。
"""
import os
import re
import socket
import subprocess
import sys

from flask import Flask, send_from_directory

# docs/ をそのまま配信（GitHub Pages等にアップする中身と同一）
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
app = Flask(__name__, static_folder=None)

# 衝突しにくい順に試すポート（AirPlayの5000/7000やFlask既定を避ける）
PREFERRED_PORTS = (8765, 8000, 8080, 5005)


@app.route("/")
def index():
    return send_from_directory(DOCS, "index.html")


@app.route("/<path:path>")
def assets(path):
    return send_from_directory(DOCS, path)


# ---------------------------------------------------------------------------
# ネットワーク調査
# ---------------------------------------------------------------------------
def _list_ipv4():
    """macOSの ifconfig を解析して (インターフェイス名, IPv4) を全部返す。"""
    pairs = []
    try:
        out = subprocess.check_output(["ifconfig"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return pairs
    iface = None
    for line in out.splitlines():
        if line and not line[0].isspace():
            iface = line.split(":")[0]
        m = re.search(r"\binet (\d+\.\d+\.\d+\.\d+)", line)
        if m and iface:
            pairs.append((iface, m.group(1)))
    return pairs


def _default_ip():
    """インターネット向きの送信元IP（補助的な代表IP）。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return None
    finally:
        s.close()


def _priority(ip):
    """小さいほど「iPhoneから開けそう」。"""
    if ip.startswith("172.20.10."):          # iOSパーソナルホットスポット
        return 0
    if ip.startswith("192.168.") or ip.startswith("10."):
        return 1
    if re.match(r"172\.(1[6-9]|2\d|3[01])\.", ip):
        return 1
    if ip.startswith("169.254."):            # リンクローカル（つながらないことが多い）
        return 4
    return 2


def _label(ip):
    if ip.startswith("172.20.10."):
        return "iPhoneテザリング候補 ◎"
    if ip.startswith(("192.168.", "10.")) or re.match(r"172\.(1[6-9]|2\d|3[01])\.", ip):
        return "おうちWi-Fi候補"
    if ip.startswith("169.254."):
        return "リンクローカル（たぶん不可）"
    return "そのほか"


def _candidates():
    """iPhoneから開けそうなIPを優先度順に。(ip, iface, label) のリスト。"""
    seen = set()
    cands = []
    for iface, ip in _list_ipv4():
        if ip in ("127.0.0.1", "0.0.0.0") or ip in seen:
            continue
        seen.add(ip)
        cands.append((ip, iface, _priority(ip)))
    # ifconfigが取れない時の保険
    if not cands:
        dip = _default_ip()
        if dip and dip != "127.0.0.1":
            cands.append((dip, "?", _priority(dip)))
    cands.sort(key=lambda c: (c[2], c[0]))
    return [(ip, iface, _label(ip)) for ip, iface, _ in cands]


def _pick_port():
    """実際にbindできるポートを選ぶ。"""
    for p in PREFERRED_PORTS:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("0.0.0.0", p))
            return p
        except OSError:
            continue
        finally:
            s.close()
    return PREFERRED_PORTS[-1]


# ---------------------------------------------------------------------------
# 表示
# ---------------------------------------------------------------------------
def _print_qr(url):
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make(fit=True)
        qr.print_ascii(invert=True)
    except Exception:
        print("  （QRコードは出せませんでした。上のURLを iPhoneで ひらいてね）")


def _banner(cands, port):
    line = "=" * 52
    print(line)
    print("  できたよ！アプリ を起動しました 🎉")
    print(line)

    if not cands:
        print("  ⚠ iPhoneから開けそうなIPが みつかりませんでした。")
        print("    iPhoneのテザリング(インターネット共有)をONにして、")
        print("    MacをそのWi-Fiに つなぎ直してから もう一度ためしてね。")
    else:
        rec_ip = cands[0][0]
        rec_url = f"http://{rec_ip}:{port}"
        print("  ▼ おすすめ（このQRを iPhoneのカメラで よみとってね）")
        print(f"    {rec_url}   [{cands[0][2]}]\n")
        _print_qr(rec_url)
        print()
        if len(cands) > 1:
            print("  つながらない時は、こちらも順に ためしてね（Safariに手入力でもOK）:")
            for ip, iface, label in cands[1:]:
                print(f"    http://{ip}:{port}   [{label}] ({iface})")
            print()
            print("  ▼ 2ばんめの候補のQR")
            _print_qr(f"http://{cands[1][0]}:{port}")
            print()

    print(line)
    print("  【つながらない時のチェック】")
    print(f"   1) このMacで開けるか: http://127.0.0.1:{port}")
    print("   2) URLの先頭に http:// を必ずつける（https:ではない）")
    print("   3) iPhoneは Safari で開く（QRアプリ内ブラウザやVPN/Private Relayは切る）")
    print("   4) macOSのファイアウォールで Python の着信を許可:")
    print("      システム設定 → ネットワーク → ファイアウォール → オプション →")
    print("      下の python を「着信接続を許可」にする")
    print(f"      （許可対象のPython: {sys.executable}）")
    print(line)
    print(f"  待受ポート: {port} / 止めるときは Control + C")
    print(line)


if __name__ == "__main__":
    port = _pick_port()
    _banner(_candidates(), port)
    app.run(host="0.0.0.0", port=port, debug=False)
