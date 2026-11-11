#!/usr/bin/env python3
"""CLAHE equality: apply the clahe_node.py steps (bgr8 imread, BGR2GRAY, CLAHE 2.0/(8,8)) to the J4 frames
(frames.json from j4_prep.py) and write NN.png, for byte comparison across machines.
Usage: clahe_equal.py <mh02_extracted_dir> <frames.json> <out_dir>"""
import sys, os, json, cv2
seq, fr, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
for k, n in enumerate(json.load(open(fr))['frames']):
    bgr = cv2.imread(f'{seq}/mav0/cam0/data/{n}', cv2.IMREAD_COLOR)
    cv2.imwrite(f'{out}/{k:02d}.png', clahe.apply(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)))
print(cv2.__version__, k + 1)
