#!/usr/bin/env python3
"""J4 prep (laptop): 20 evenly spaced MH_02 cam0 frames -> the clahe_node.py steps (bgr8 imread, BGR2GRAY,
CLAHE clipLimit=2.0 tileGridSize=(8,8)) -> mono PNGs. Writes raw names too, for the CLAHE byte-equality check.
Usage: j4_prep.py <mh02_extracted_dir> <out_dir>"""
import sys, os, cv2, json
seq, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
names = [l.split(',')[1].strip() for l in open(f'{seq}/mav0/cam0/data.csv') if not l.startswith('#')]
pick = [names[int(i * (len(names) - 1) / 19)] for i in range(20)]
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
for k, n in enumerate(pick):
    bgr = cv2.imread(f'{seq}/mav0/cam0/data/{n}', cv2.IMREAD_COLOR)
    cv2.imwrite(f'{out}/{k:02d}.png', clahe.apply(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)))
json.dump({'cv2': cv2.__version__, 'frames': pick}, open(f'{out}/frames.json', 'w'), indent=1)
print(cv2.__version__, len(pick), pick[0], pick[-1])
