#!/usr/bin/env python3
"""
extract_nmea_gga_nocheck.py
  ─ 讀 gnss_log.txt
  ─ 依型別分類存檔
  ─ 對任何偵測到的 GGA 句子，都立即列印
"""

import re
from pathlib import Path
from collections import defaultdict

SRC_FILE = Path("gnss_log_1.txt")
OUT_DIR  = Path("classified")

KNOWN_TYPES = {
    "GGA", "GLL", "GSA", "GSV",
    "MSS", "RMC", "VTG", "ZDA",
    "150", "151", "152", "154", "155"
}

nmea_re = re.compile(rb"\$[^$]{1,82}\*[0-9A-Fa-f]{2}")

def calc_checksum(buf: bytes) -> int:
    s = buf.find(b"$") + 1
    e = buf.rfind(b"*")
    c = 0
    for b in buf[s:e]:
        c ^= b
    return c & 0xFF

def sentence_type(s: str) -> str:
    return s[5:8] if s.startswith("$PSRF") else s[3:6]

def save_sentence(tp, text):
    OUT_DIR.mkdir(exist_ok=True)
    with open(OUT_DIR / f"{tp}.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")

def print_gga(s: str):
    f = s.split(",")
    if len(f) < 11:
        return
    utc, lat, ns, lon, ew, alt = f[1], f[2], f[3], f[4], f[5], f[9]
    print(f"GGA → UTC {utc}  Lat {lat} {ns}  Lon {lon} {ew}  Alt {alt} m")

def main():
    stats = defaultdict(lambda: {"ok": 0, "bad": 0})
    header_shown = False

    with open(SRC_FILE, "rb") as fh:
        for raw in fh:
            for m in nmea_re.finditer(raw):
                seg = m.group()
                try:
                    sen = seg.decode("ascii")
                except UnicodeDecodeError:
                    continue

                tp = sentence_type(sen)
                if tp not in KNOWN_TYPES:
                    tp = "OTHER"

                # ——► 立刻處理 GGA (不管 checksum)
                if tp == "GGA":
                    if not header_shown:
                        print("UTC Time | Latitude | N/S | Longitude | E/W | MSL Alt (m)")
                        header_shown = True
                    print_gga(sen)

                # 下面仍保留 checksum 判斷，單純用來做統計與檔案分類
                rec = int(sen.split("*")[-1], 16)
                cal = calc_checksum(seg)

                if rec == cal:
                    stats[tp]["ok"] += 1
                    save_sentence(tp, sen)
                else:
                    stats[tp]["bad"] += 1
                    save_sentence("BADCHK", sen)

    print("\n=== 擷取完成 ===")
    for t in sorted(stats):
        print(f"{t:>7}: {stats[t]['ok']:6} ok , {stats[t]['bad']:3} bad")

if __name__ == "__main__":
    main()
