#!/usr/bin/env python3
"""Voice durations → scene timings, subtitles (work/demo.srt) and the ffmpeg assembly script (work/rakit.sh).
Gaps live in filem.json "jarak"; nothing here is a tunable value.
  python3 video/alat/rakit.py   then   berat --resepi ffmpeg --dari ~/exit-radar/video -- 'bash work/rakit.sh'"""
import json, os, shlex, subprocess

V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = json.load(open(os.path.join(V, "filem.json")))
j, k = f["jarak"], f["keluar"]
baris = json.load(open(os.path.join(V, "skrip.json")))["baris"]


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True, check=True).stdout)


t, garis = j["mula"], []
for b in baris:
    d = dur(os.path.join(V, "work", "suara", b["id"] + ".mp3"))
    garis.append({"id": b["id"], "mula": round(t, 2), "tamat": round(t + d, 2), "sari": b["sari"]})
    t += d + j["antara"]
tempoh = round(garis[-1]["tamat"] + j["ekor"], 2)
lo, hi = f["tempoh_had"]
if not lo <= tempoh <= hi:
    raise SystemExit("tempoh %.2f s di luar %s–%s s: pendekkan skrip.json" % (tempoh, lo, hi))


def ts(s):
    ms = int(round(s * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


with open(os.path.join(V, k["srt"]), "w", encoding="utf-8") as o:
    for n, g in enumerate(garis, 1):
        o.write("%d\n%s --> %s\n%s\n\n" % (n, ts(g["mula"]), ts(g["tamat"]), g["sari"]))
# scene i is on screen from just before its line until the next line begins
awal = [0.0] + [round(g["mula"] - j["antara"] / 2, 2) for g in garis[1:]]
akhir = awal[1:] + [tempoh]
with open(os.path.join(V, "work", "adegan.txt"), "w") as o:
    for g, a, b in zip(garis, awal, akhir):
        o.write("file 'png/%s.png'\nduration %.3f\n" % (g["id"], b - a))
    o.write("file 'png/%s.png'\n" % garis[-1]["id"])
inp = " ".join("-i work/suara/%s.mp3" % g["id"] for g in garis)
fil = ";".join("[%d:a]adelay=delays=%d:all=1[a%d]" % (n + 1, int(g["mula"] * 1000), n) for n, g in enumerate(garis))
fil += ";%samix=inputs=%d:normalize=0,apad[a]" % ("".join("[a%d]" % n for n in range(len(garis))), len(garis))
sh = ("set -eu\nmkdir -p \"$KELUAR\"\nffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i work/adegan.txt %s "
      "-filter_complex %s -map 0:v -map '[a]' -r %d -c:v libx264 -preset medium -tune stillimage -crf %d -pix_fmt yuv420p "
      "-c:a aac -b:a 160k -ar 48000 -t %.2f -movflags +faststart \"$KELUAR/mentah.mp4\"\n"
      % (inp, shlex.quote(fil), k["fps"], k["crf"], tempoh))
open(os.path.join(V, "work", "rakit.sh"), "w").write(sh)
json.dump({"tempoh": tempoh, "garis": garis}, open(os.path.join(V, "work", "masa.json"), "w"), indent=1)
print("tempoh %.2f s; %s" % (tempoh, ", ".join("%s %.1f" % (g["id"], g["mula"]) for g in garis)))
