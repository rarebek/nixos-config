#!/usr/bin/env nix-shell
#!nix-shell -i python3 -p python3Packages.openrgb-python

import openrgb
import time
import math
from openrgb.utils import RGBColor

client = openrgb.OpenRGBClient()

# Resize zones to 40 and set direct
for dev in client.devices:
    try:
        dev.set_mode("Direct")
    except:
        pass
    for zi, zone in enumerate(dev.zones):
        try:
            zone.resize(40)
        except:
            pass

# Rebuild after resize
devs = []
for dev in client.devices:
    total = sum(len(z.leds) for z in dev.zones)
    if total > 0:
        devs.append({"dev": dev, "n": total})

total_leds = sum(d["n"] for d in devs)

# Pre-compute 512-entry sin table
SIN = [math.sin(i * math.pi * 2 / 512) * 0.5 + 0.5 for i in range(512)]
def fsin(x):
    return SIN[int(x * 81.487) % 512]

# Nebula palette: clearly distinct purple and blue
# Purple: (60,0,120) -> Blue: (0,30,120) -> Cyan-tint: (0,50,90) -> back
PAL_R = []
PAL_G = []
PAL_B = []
for i in range(256):
    p = i / 255.0
    if p < 0.33:
        t = p / 0.33
        PAL_R.append(int(60 * (1 - t)))
        PAL_G.append(int(30 * t))
        PAL_B.append(120)
    elif p < 0.66:
        t = (p - 0.33) / 0.33
        PAL_R.append(int(50 * t))
        PAL_G.append(int(30 * (1 - t) + 10 * t))
        PAL_B.append(int(120 * (1 - t) + 90 * t))
    else:
        t = (p - 0.66) / 0.34
        PAL_R.append(int(50 * (1 - t) + 60 * t))
        PAL_G.append(int(10 * (1 - t)))
        PAL_B.append(int(90 * (1 - t) + 120 * t))

print(f"Nebula final: {total_leds} LEDs, Ctrl+C to stop")

# Pre-alloc
for d in devs:
    d["buf"] = [None] * d["n"]

t = 0.0
try:
    while True:
        off = 0
        for d in devs:
            n = d["n"]
            buf = d["buf"]
            for i in range(n):
                gpos = (off + i) / total_leds

                # Two traveling waves
                w1 = (gpos * 2.5 - t * 0.6) % 1.0
                w2 = (gpos * 1.5 + t * 0.35) % 1.0
                blend = (w1 * 0.55 + w2 * 0.45)
                idx = int(blend * 255) & 255

                # Brightness wave for depth
                br = fsin(gpos * 12.0 + t * 3.0) * 0.4 + 0.6

                r = int(PAL_R[idx] * br)
                g = int(PAL_G[idx] * br)
                b = int(PAL_B[idx] * br)

                buf[i] = RGBColor(r, g, b)

            off += n
            try:
                d["dev"].set_colors(buf)
            except:
                pass

        t += 0.015
        time.sleep(0.008)
except KeyboardInterrupt:
    print("\nStopped.")
