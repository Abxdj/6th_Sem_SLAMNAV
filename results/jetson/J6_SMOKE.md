# J6 smoke runs (board 2, 2026-11-13; not counted)

Injection arm, MH_02 → MH_05, speed 1.0, node `2c5fc64a` (J3 + D1 + D1 extension), τ 0.8768, clocks locked (owner `jetson_clocks`: CPU 1.728 GHz ×6, GPU 1.02 GHz, EMC 3.199 GHz, MAXN_SUPER; fan pwm 255, auto control off). Analysis on the laptop over copies of the run dirs with the frozen `analyze_pv2.py`, `tables.py`, the `posthoc_frag` wrapper, and `tools/jetson/analyze_jetson.py` (outputs: `j6_jetson_analysis.json`, `j6_posthoc.json`, `pv2_summary.json` in each run dir).

## Brief checks — all pass
| check | XJ_smoke_viewer (Mono, viewer on :1) | XJ_smoke_noviewer (Mono_noviewer) |
|---|---|---|
| ORB-SLAM3 completes | exit 0, trajectories saved | exit 0, trajectories saved |
| `[PROP]` level-1 outcomes sum = received (`tables.py`) | 22 = 22 | 25 = 25 |
| node logs a latency per KF | 621 `[DESC-T]` / 621 KFs | 611 / 611 |
| merge logged | 1 `[PROP] accepted list=merge src=ext`, 1 "Merge finished" | same |
| merge cross-session, GT-correct (2 m / 45°) | yes, 1.5 m / 2.4° | yes, 1.8 m / 5.9° |
| no OOM, no `NvMapMemAlloc` / error 12, no traceback, no NO_FRAME | none | none |
| spanning-map ATE (Sim3) | 0.073 m | 0.077 m |
| background before run | clean | **not clean: load 1.85** (20 s after the viewer run); smoke only |

## Viewer cost (viewer on :1 is CPU-rendered by llvmpipe; see BUILD_NOTES)
| metric | Mono (viewer) | Mono_noviewer | difference |
|---|---|---|---|
| tracking CPU ms/frame, median / p95 (main-thread proxy, 2 s windows) | 28.3 / 40.5 | 27.8 / 40.2 | +0.5 / +0.3 |
| tracking CPU ms/frame, overall mean | 31.6 | 30.9 | +0.6 |
| Mono input drop % | 0.64 | 0.55 | +0.09 pt |
| Mono process CPU %, mean (all threads) | 177.5 | 134.7 | **+42.8 pt** (6 llvmpipe threads ≈ 11 CPU-s each) |
| all-core CPU mean (tegrastats) | 41.3 % | 31.2 % | +10.1 pt |
| descriptor ms/KF, median / p95 (excl. first) | 13.7 / 17.2 | 13.3 / 14.2 | p95 +3.0 (X server shares the GPU) |
| GR3D mean / peak | 11.7 % / 57 % | 1.7 % / 38 % | |
| RAM used peak (board) / Mono RSS peak | 4689 / 972 MB | 4579 / 818 MB | +110 / +154 MB |
| VDD_IN mean | 9.39 W | 8.79 W | +0.60 W |
| max temperature (any sensor) | 50.2 °C | 49.3 °C | none near throttling (≥ 90 °C flag; trips 70 / 99 °C) |

## Descriptor time split (D1 extension), Mono_noviewer run, ms per KF, median / p95 (excl. first)
| preprocessing (CPU: GRAY2RGB, PIL resize 224, normalise) | copy to GPU | forward (ResNet18 + normalise) | total |
|---|---|---|---|
| 4.9 / 5.6 | 0.31 / 0.34 | 7.8 / 8.5 | 13.3 / 14.2 |

First KF (CUDA warm-up): 338–345 ms. The earlier 6.7 ms benchmark was forward-only on random input with clocks not locked; the earlier 29 ms (J4) had clocks unlocked and an OpenCV build running. Each stage reading is preceded by `torch.cuda.synchronize()`, which the desktop node did not have (small added cost).

## Tracking metric: deviation from the brief
The brief asks for tracking ms/frame "from C7"; the C7 counters time loop closing only (place recognition, verification stages), not tracking. Without a source change (REGISTER_TIMES would be one), tracking is measured as **CPU ms per received frame of Mono's main thread** (the ROS image callback that runs `TrackMonocular`, incl. ORB extraction), from `/proc` per-thread CPU times sampled every 0.5 s (`thread_sampler.py`) and `/statistics` delivered counts per 2 s window. It is CPU time, not wall latency; at 20 Hz input the budget is 50 ms/frame. The laptop runs have no equivalent number.
