# REPORT_JETSON: edge feasibility of the proposal path on a Jetson Orin Nano Super

**Date:** 2026-11-13. **Descriptive, not a hypothesis test.** n = 3 per arm, one pair (MH_02 → MH_05). The paper's statistics stay the desktop ones (Part E). Plan: `PLAN_JETSON.md`; build: `BUILD_NOTES.md`, `BOARD2.md`; smoke: `J6_SMOKE.md`. Analysis outputs: `j7_jetson_analysis.json`, `j7_posthoc.json`, `j7_tables.md`, `pv2_summary.json` in each run dir.

**Related work.** Jetson-ORB-SLAM3 (Roy et al., arXiv:2608.17874; cited as given in `JETSON_BRIEF.md`, not independently verified here) already ran ORB-SLAM3 with CNN loop closure on an Orin Nano. **No novelty is claimed for edge deployment;** this report only checks *our* proposal path on edge hardware.

## 1. Platform
- **Board 2** (board 1 was returned after setup; J1–J4 redone on board 2, see `BOARD2.md`): NVIDIA Jetson Orin Nano Engineering Reference Developer Kit Super, 8 GB (7.6 GB visible), L4T R36.4.7 (JetPack 6), Ubuntu 22.04, ROS 2 Humble on the host (not used, not touched).
- **Power and clocks:** MAXN_SUPER; `sudo jetson_clocks` by Anish. Checked before every run (`bg_state_before.txt`): CPU 6 × 1.728 GHz (cur = max), GPU 1.02 GHz (cur = max). EMC 3.199 GHz (owner-reported; not readable without root). Fan pwm 255, automatic control off (owner).
- **Split architecture:** container `slamnav` (ROS Noetic, Ubuntu 20.04, CPU only, OpenCV 4.4.0 built from source as on the laptop, `--net=host`) runs roscore, `euroc_session_publisher.py`, `clahe_node.py`, `kf_logger.py`, `monitor.py` and ORB-SLAM3 `Mono_noviewer`; the host venv (rospypi rospy, torch 2.11.0 / CUDA) runs only the descriptor node. ROS 1 between them over loopback.
- **Background state during J7:** all 6 runs started on a **clean** machine by the automated check (`tools/jetson/bg_state.sh`): only our container running, no ollama model loaded, no robot / ROS 2 / browser processes, 1-min load < 0.5, clocks locked, MAXN_SUPER, disk ≥ 8 GB. arjuna's desktop session on `:1` was logged in but idle. Full state before and after each run is in the run dirs.

## 2. Build notes and deviations (details: `BUILD_NOTES.md`, `BOARD2.md`)
- **ORB-SLAM3:** upstream `4452a3c` + `proposal_v2.patch`; `git diff 4452a3c` md5 `fa344910…` = laptop. **No build-flag changes** (`-march=native` works on aarch64).
- **Build-environment fixes, build-only:** `ros-noetic-tf` in the image; Sophus headers installed to `/usr/local/include/sophus` (as on the laptop); include path in the Mono_noviewer CMakeLists.
- **OpenCV 4.4.0** from source, same options as the laptop where possible; IPP off and NEON instead of SSE/AVX (**ARM vs x86 SIMD is an unavoidable platform difference**). LAPACK off on both.
- **Mono_noviewer (deviation from the laptop setup, owner decision):** `ros_mono.cc` copy differing only in the viewer flag (`true` → `false`). Rendering from the container falls back to llvmpipe (CPU), so the timing runs use viewer off. J6 measured the viewer's cost (+43 pt Mono CPU, +0.5 ms tracking CPU per frame, +0.09 pt drops).
- **Node:** `ros_nodes/loop_closure_node_jetson.py`, md5 **`2c5fc64a955ba2605714b96628e4aec0`** (original `781802e9…`). Diffs:
  - J3 (`node_J3.diff`, md5 → `a0b4af15…`): `cv_bridge` → numpy conversion plus a `mono8` assert;
  - D1 (`node_J3_D1.diff`, → `3b0c5144…`): `[DESC-T]` per-KF timing;
  - D1 extension (`node_D1ext.diff`, → `2c5fc64a…`): split into preprocessing / copy to GPU / forward pass. Descriptors bit-identical to `3b0c5144` (`board2_j4/D1EXT_CHECK.md`).
  - **Every timing reading is preceded by `torch.cuda.synchronize()`, a small cost the desktop node did not have.**
  - Preprocessing, weights (`IMAGENET1K_V1`, md5 `e0b1c919…`), τ = 0.8768, exclusion window and topics are unchanged.
- **Tracking time (deviation from the brief):** the C7 counters time loop closing, not tracking. Tracking is reported as **CPU ms per received frame of Mono's main thread** (the ROS callback running `TrackMonocular`), from `/proc` per-thread CPU times (`thread_sampler.py`, 0.5 s) and `/statistics` delivered counts (2 s windows). It is CPU time, not wall latency. No laptop equivalent exists.
- **Monitoring:** psutil in the container cannot see the host node, and `monitor.py`'s `nvidia-smi` GPU sampling does not exist on Jetson (its resource rows are empty). System-wide CPU, RAM, GPU (GR3D), power and temperatures come from host `tegrastats --interval 500`.
- **Host paths (board 2):** venv `~/slamnav/ros1py` and `TORCH_HOME=~/slamnav/torch`, to keep everything inside `~/slamnav`.

## 3. Descriptor equality (gate before timing)
| comparison (20 MH_02 frames, ≥ 0.999 on every image) | board 1 | board 2 |
|---|---|---|
| laptop node vs Jetson node, same (laptop) CLAHE images | min 0.99999982, PASS | min 0.99999982, PASS |
| Jetson node, Jetson-CLAHE vs laptop-CLAHE images | — | min 0.99999964, PASS |
| end to end: laptop node + laptop CLAHE vs Jetson node + Jetson CLAHE | — | min 0.99999946, PASS |

CLAHE itself differs by ±1 in about 0.05 % of pixels between x86 and ARM (`CLAHE_EQUALITY.md`; identical counts on both boards). The effect on descriptors is negligible.

## 4. Results per arm (J7, n = 3 each, all `Mono_noviewer`, speed 1.0)
| | control (`none`) | injection (`resnet18`) |
|---|---|---|
| **cross-session merges** | **0/3** | **3/3** (2 from our proposer, 1 from DBoW2) |
| … of which GT-correct (2 m / 45°) | — | **2/3**: DBoW2 1.7 m / 2.5°; ours 1.98 m / 5.4°. **Ours in r1: 2.3 m / 2.6°, outside the criterion** |
| descriptor ms/KF, median / p95 (all 3 runs pooled, excl. first KF; n = 1914) | — | **13.2 / 14.5** (pre 4.9 / 5.6; copy to GPU 0.31 / 0.34; forward 7.8 / 8.7) |
| first KF (CUDA warm-up) | — | 383–422 ms |
| tracking CPU ms/frame, median / p95 (per run) | 27.4 / 39.7; 27.6 / 38.9; 27.1 / 39.2 | 27.5 / 40.2; 27.4 / 39.7; 27.5 / 39.9 |
| place recognition ms/KF (C7 `us_detect_total / n_detect_calls`), per run (median) | 10.42, 9.65, 9.86 (**9.86**) | 10.12, 9.75, 9.33 (**9.75**) |
| Mono input drop % | 0.53, 0.60, 0.60 | 0.55, 0.53, 0.58 |
| peak RAM used (board, of 7620 MB) | 3979, 3768, 3805 MB | 4827, 4856, 4936 MB |
| Mono RSS peak | 946, 801, 805 MB | 1053, 1086, 1122 MB |
| peak GPU (GR3D) / mean | 20, 24, 0 % / ≤ 0.2 % | 35, 33, 33 % / 1.0–1.3 % |
| Mono CPU % (all threads, mean) | 142.2, 141.4, 141.0 | 142.5, 134.7, 139.2 |
| board power VDD_IN, mean | 8.78, 8.49, 8.43 W | 8.78, 8.61, 8.90 W |
| max temperature, any sensor | 49.6, 48.6, 48.3 °C | 49.3, 49.0, 49.6 °C |
| near throttling (≥ 90 °C; trips 70 / 99 °C) | none | none |
| ATE Sim3: session 1 / session 2 (control); spanning map (injection) | 0.036 / 0.066; 0.039 / 0.060; 0.038 / 0.052 m | 0.093; 0.062; 0.119 m |

`[PROP]` accounting: level-1 outcomes sum to `received` in every injection run (23 = 23, 21 = 21, 15 = 15; `j7_tables.md`). In r2 our proposer offered the same pair DBoW2 had already queued (`drop_dup_with_dbow2 = 1`); DBoW2's copy was verified and merged, and is attributed to DBoW2.

Real-time budget at 20 Hz input is 50 ms per frame. Tracking CPU p95 ≈ 40 ms; one descriptor per KF ≈ 13 ms on the GPU host process, off the tracking thread.

## 5. Comparison with the laptop (Part E, MH_02 → MH_05): **different hardware, not a controlled comparison**
| | laptop (Part E, n = 10/arm) | Jetson (J7, n = 3/arm) |
|---|---|---|
| cross-session merges, control / injection | 0/10 / 10/10 (9 ours, 1 DBoW2) | 0/3 / 3/3 (2 ours, 1 DBoW2) |
| our proposer's merges within 2 m / 45° | 9/9 (1.36–1.98 m) | 1/2 (1.98 m in; 2.3 m out) |
| place recognition ms/KF, median, control / injection | 4.44 / 4.52 | 9.86 / 9.75 (≈ 2.2× slower) |
| Mono input drop % | 0–0.02 % (all 90 Part E runs) | 0.53–0.60 % (both arms) |
| ATE, control session 1 / 2, median | 0.038 / 0.058 m | 0.038 / 0.060 m |
| ATE, injection spanning map, median | 0.071 m | 0.093 m |
| descriptor ms/KF | not measured (desktop node had no timing) | 13.2 / 14.5 (median / p95) |
| tracking time | not measured | 27.4 / ~40 ms CPU per frame (proxy) |

Platform differences behind these numbers: ARM vs x86 (SIMD, compilers); 6 × 1.728 GHz Cortex-A78AE vs the laptop CPU; Orin GPU vs RTX 3060 Laptop; torch 2.11 / cu126 vs 2.4.1 / cu121; Mono_noviewer vs Mono with the viewer; and the extra synchronize calls in the timed node.

## 6. Every run
| tag | arm | Mono | outcome | crash | drop % | background before |
|---|---|---|---|---|---|---|
| XJ_smoke_viewer (J6, not counted) | injection | Mono (viewer :1) | cross-session merge, ours, 1.5 m / 2.4° | no (exit 0) | 0.64 | clean |
| XJ_smoke_noviewer (J6, not counted) | injection | Mono_noviewer | cross-session merge, ours, 1.8 m / 5.9° | no (exit 0) | 0.55 | not clean: load 1.85 |
| XJ_MH0205_r1_none | control | Mono_noviewer | no merge (1 DBoW2 loop) | no (exit 0) | 0.53 | clean |
| XJ_MH0205_r1_resnet18 | injection | Mono_noviewer | cross-session merge, **ours, 2.3 m / 2.6° (outside 2 m)** | no (exit 0) | 0.55 | clean |
| XJ_MH0205_r2_none | control | Mono_noviewer | no merge | no (exit 0) | 0.60 | clean |
| XJ_MH0205_r2_resnet18 | injection | Mono_noviewer | cross-session merge, DBoW2, 1.7 m / 2.5° | no (exit 0) | 0.53 | clean |
| XJ_MH0205_r3_none | control | Mono_noviewer | no merge | no (exit 0) | 0.60 | clean |
| XJ_MH0205_r3_resnet18 | injection | Mono_noviewer | cross-session merge, ours, 1.98 m / 5.4° | no (exit 0) | 0.58 | clean |

No out-of-memory, no `NvMapMemAlloc` / error 12, no tracebacks, no shutdown segfault (all exits 0). One `NO_FRAME` in r3 injection (KF 321: frame not in the node's buffer), so 639/640 KFs have a descriptor.

## 7. Verdict
- **Real-time feasible: yes** (measured, n = 3 per arm, clean machine, clocks locked).
  - ORB-SLAM3 plus the ResNet18 proposer keeps up with 20 Hz EuRoC input. Tracking CPU per frame is about 27 ms median and 40 ms p95, within the 50 ms budget.
  - The descriptor costs about 13 ms per keyframe (p95 14.5 ms) in a separate GPU process.
  - Peak board RAM is 4.9 of 7.6 GB, GPU peaks at 35 %, and the board draws about 8.8 W, with no thermal throttling (max 49.6 °C).
  - Input drops are small but not zero: 0.53–0.60 % in both arms vs ≤ 0.02 % on the laptop. They are counted at Mono's subscriber (`/camera/image_raw` → `/Mono`) and occur at the same rate in control, so the descriptor node does not cause them.
  - Place recognition per KF is about 2.2× slower than on the laptop (C7).
- **Merge behaviour matched the desktop's direction** (measured, **n = 3 per arm, too few for any test**).
  - Control made no cross-session merge (0/3), as on the desktop (0/10); injection made one in every run (3/3), as on the desktop (10/10).
  - Two of the three injection merges came from our proposer and one from DBoW2. The desktop split was 9 ours, 1 DBoW2.
- **One difference to report plainly:** one of our proposer's merges (r1) was 2.3 m / 2.6° from its match by GT. That is outside the pre-registered 2 m / 45° criterion, at a near-identical viewing angle. On the desktop all 9 of our proposer's merges were within it. With n = 1 this is an observation, not a rate. It must be kept in mind for the desktop "safety" claim (it was not a merge to a wrong place in angle, but it fails the distance criterion as defined).
- **Evidence labels:** "feasible" rests on measured CPU, GPU, RAM, temperature and drop numbers from 6 clean runs plus 2 smoke runs. The tracking figure is a CPU-time proxy (stated deviation). The merge comparison is descriptive, n = 3.
