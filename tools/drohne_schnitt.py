#!/usr/bin/env python3
"""Setzt den Drohnenflug aus zwei Clips zusammen (Weg wie CARSERVICE-TAN, Masterfile 19.11.2026).

Start: python3 tools/drohne_schnitt.py <clipA.mp4> <clipB.mp4> <ziel.mp4> [--breite 1344] [--blende 0.4]
  Clip A: vom letzten Fassade-Bild aufs Fenster zu, Fenster geht auf, Bild wird hell.
  Clip B: startet auf dem ECHTEN Leistungen-Bild (m2-rahmen) und fliegt rückwärts aus dem Raum ins Licht.
  -> B wird umgedreht, beide auf gleiche Größe (nie hochskaliert: Breite = kleinere der beiden Quellen,
     außer --breite ist kleiner), Naht im hellen Fenster per Weißblende (A blendet aus, B blendet ein).
Ergebnis endet exakt auf dem Leistungen-Bild, ohne Ton, All-Intra-tauglich als Rohdatei (später tools/video.py).
"""
import subprocess
import sys


def info(p):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height:format=duration", "-of", "csv=p=0", p]).decode().split()
    w, h = (int(x) for x in o[0].split(",")[:2])
    return w, h, float(o[-1])


def main():
    a = sys.argv[1:]
    breite, blende = None, 0.4
    if "--breite" in a:
        i = a.index("--breite"); breite = int(a[i + 1]); del a[i:i + 2]
    if "--blende" in a:
        i = a.index("--blende"); blende = float(a[i + 1]); del a[i:i + 2]
    ca, cb, out = a
    wa, ha, da = info(ca)
    wb, hb, db = info(cb)
    w = min(wa, wb) if breite is None else min(breite, wa, wb)
    w -= w % 2
    h = int(round(w * 9 / 16)); h -= h % 2
    sc = "scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d,setsar=1" % (w, h, w, h)
    fa = "[0:v]fps=24,%s,fade=t=out:st=%.3f:d=%.3f:color=white[a]" % (sc, da - blende, blende)
    fb = "[1:v]fps=24,reverse,%s,fade=t=in:st=0:d=%.3f:color=white[b]" % (sc, blende)
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", ca, "-i", cb, "-filter_complex",
                           fa + ";" + fb + ";[a][b]concat=n=2:v=1:a=0,format=yuv420p[v]", "-map", "[v]",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-movflags", "+faststart", out])
    print("A %dx%d %.2fs + B (umgedreht) %dx%d %.2fs -> %s, Breite %d, Blende %.2fs" % (wa, ha, da, wb, hb, db, out, w, blende))


if __name__ == "__main__":
    main()
