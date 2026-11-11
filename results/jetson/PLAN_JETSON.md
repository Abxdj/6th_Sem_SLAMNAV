# PLAN_JETSON: edge feasibility on the Jetson Orin Nano Super

**Written before any run.** Branch `jetson` from `proposal-v2` @ `f368598`.

**Clone method (deviation from the brief's rsync):** the laptop working tree is 16 GB outside `results/` (mostly untracked `bags/`), against 27 GB free on the Jetson. The repo was instead cloned from GitHub (`--filter=blob:none`) with a sparse checkout that excludes `results/` (except `results/jetson/`) and `*.png`. The md5s of the node, the patch and `posthoc_frag.py` were checked and equal the laptop's.

## Purpose
Show the proposal path runs on edge hardware and measure what it costs. Descriptive only:
- one pair, **MH_02 → MH_05** (Part E's strongest pair);
- **n = 3 per arm** (control `none`, injection `resnet18`);
- **no hypothesis test.** The paper's statistics stay the desktop ones (Part E: control 0/10, injection 10/10).
- Not a novelty claim: Jetson-ORB-SLAM3 (Roy et al., arXiv:2608.17874) already ran ORB-SLAM3 with CNN loop closure on an Orin Nano.

## Exact configuration
| item | value |
|---|---|
| board | Jetson Orin Nano Super 8 GB, L4T R36.4.7 (JetPack 6), Ubuntu 22.04 host |
| power mode | MAXN_SUPER (checked with `nvpmodel -q` before each run) |
| clocks | `sudo jetson_clocks` run by Anish before each timing run; checked: `scaling_cur_freq == cpuinfo_max_freq` on cpu0 |
| architecture | container `slamnav` (image `slamnav-noetic`, ros:noetic-ros-base, CPU only, `--net=host`): roscore, `euroc_session_publisher.py`, `clahe_node.py`, `kf_logger.py`, `monitor.py`, Mono. Host venv `~/ros1py`: `loop_closure_node.py` (Jetson copy) on CUDA |
| ORB-SLAM3 | upstream `4452a3c` + `orb_slam3_patches/proposal_v2.patch` (md5 `fa344910684d6125bf7c3366541f09ae`, equal to laptop `git diff 4452a3c` at `9aad4f8`) |
| pair / speed / gap | MH_02_easy → MH_05_difficult, speed 1.0, GAP_S 5.0 (as in `XMAPE_TEST.plan`) |
| arms | `none` (control) and `resnet18` (injection). No load-only arm |
| node args | `_mode:=xmap _xmap_thresh:=0.8768` (τ = 0.8768, frozen from `calibration_xmap.json`) |
| node md5, original | `781802e997edfb22b6d31bf08184ecf4` |
| node md5, Jetson | _filled in by an amendment commit after J3, before J4_ |
| weights | torchvision `ResNet18_Weights.IMAGENET1K_V1` (`pretrained=True`), file `resnet18-f37072fd.pth`, md5 `e0b1c919e74f9a193d36871d9964bf7d` on both laptop and Jetson. `pretrained=True` still loads under torchvision 0.26 (checked) |
| frozen harness md5s | `euroc_session_publisher.py` 4f818778…, `kf_logger.py` 93a10cf4…, `clahe_node.py` e56ab29f…, `monitor.py` bd28b70d…, `posthoc_frag.py` 610bdb7a…, `run_euroc.sh` 38dc4404… (reference) |
| run order | C, I, C, I, C, I; new run tags `XJ_MH0205_r{1..3}_{none,resnet18}` |

**Known platform differences, recorded not controlled:** aarch64 vs x86_64; OpenCV 4.2 (container cv_bridge) vs 4.4 (laptop); torch 2.11 / cu126 vs 2.4.1 / cu121; any build-flag change (see `BUILD_NOTES.md`).

## Gates before timing runs
1. J2: patched tree's `git diff 4452a3c` md5 equals the laptop's.
2. J4: cosine(laptop, Jetson) ≥ 0.999 on all 20 MH_02 images. Fail → stop.
3. J6 smoke run passes (completes, `[PROP]` totals = received, a latency per KF, merge logged, no OOM, no error-12 storm).

## Clean-machine conditions (each timing run, logged into the run directory)
- `docker ps`: no `cvat_*` container running or restarting;
- `ollama ps`: no model loaded;
- GUI browser closed;
- `jetson_clocks` check passes; power mode MAXN_SUPER;
- `free -h`, `uptime` recorded;
- free space on `/` ≥ 8 GB.

If any fails: no run, report and wait.

## What will be reported (`REPORT_JETSON.md`)
Per arm, n = 3:
- cross-session merges x/3, and correct at 2 m / 45° (`posthoc_frag.py`, frozen);
- descriptor ms/KF, median and p95 (preprocessing + forward, `cuda.synchronize`d; see open decision D1);
- ORB-SLAM3 tracking ms/frame, median and p95 (C7 counters);
- input frame drop % (`monitor.py` / Mono received vs published);
- peak RAM and peak GPU % (host `tegrastats --interval 500`).

Plus every run listed (tag, arm, outcome, crash, drop %, background state) and a laptop comparison labelled **different hardware, not a controlled comparison**.

## Owner decisions (2026-11-11)
- **D1, approved, timing only.** In the Jetson copy of the node, the existing preprocessing and forward pass (`extract_descriptor`) are wrapped in `time.perf_counter()`, with `torch.cuda.synchronize()` before each reading. One line per keyframe: `[DESC-T] kf=<id> ms=<x>`. No computed value, topic, threshold or control flow changes. Committed separately, with its diff. The report states that the synchronize adds a small cost the desktop node did not have. J4 runs with this timed version of the node.
- **D2, approved.** `clahe_node.py` and `monitor.py` run in the container; `python3-psutil` is added to the image. Topic wiring mirrors Part E exactly: publisher → `/camera/rgb/image_raw` → `clahe_node` → `/camera/image_raw` → Mono **and** the descriptor node (the node takes the CLAHE image, as on the laptop). psutil in the container cannot see the host node; system-wide CPU and GPU come from tegrastats.
- **OpenCV.** The laptop `clahe_node` ran on OpenCV **4.4.0** (`/usr/local` cv2 and the rebuilt `~/cv_bridge_ws`), not 4.2. The container runs 4.2 (focal `ros-noetic-cv-bridge`). CLAHE parameters are hardcoded and identical (`clahe_node.py` md5 `e56ab29f…`). Recorded as a platform difference; CLAHE output equality between laptop 4.4 and container 4.2 is checked byte-wise on the J4 images and reported.
