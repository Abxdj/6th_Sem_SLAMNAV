# CLAHE equality: laptop OpenCV 4.4.0 (x86) vs container OpenCV 4.4.0 (aarch64), 2026-11-11

Inputs: the 20 J4 frames (`j4_frames.json`). Tool: `tools/jetson/clahe_equal.py` (clahe_node steps: bgr8 imread, BGR2GRAY, CLAHE 2.0/(8,8)).

| stage | laptop vs container |
|---|---|
| raw PNG decode | identical |
| BGR decode | identical |
| BGR2GRAY | identical (EuRoC frames are grey, so grey = raw) |
| `clahe.apply` | **±1 in 107–203 px of 360,960 per image (~0.05%)**, max abs diff 1 on all 20 |

Per-image differing pixels: 199, 203, 203, 175, 160, 169, 157, 165, 201, 130, 159, 134, 127, 197, 199, 107, 141, 139, 135, 168.

Localisation: laptop CLAHE applied to the container's grey image reproduces the laptop's output exactly (0 px differ, images 0–2), so the difference is produced inside CLAHE on each platform (SIMD code path: NEON/carotene vs SSE/AVX). Recorded as the unavoidable ARM vs x86 SIMD difference.
**Effect on descriptors (measured on board 2, 2026-11-13; `BOARD2.md` J4):** the same Jetson node on Jetson-CLAHE vs laptop-CLAHE images gives min cosine **0.999999642** over the 20 frames; end to end (laptop node + laptop CLAHE vs Jetson node + Jetson CLAHE) min **0.999999464**. Both far above the 0.999 gate. Board 2 reproduces board 1's per-image pixel-difference counts exactly.
