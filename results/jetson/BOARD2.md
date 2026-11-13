# Board 2 (replacement Orin Nano Super), from 2026-11-13

The first board was returned after `dd4a5c2`. Board 2: `arjuna@10.172.73.38` over a phone hotspot; Orin Nano Super, L4T R36.4.7, Ubuntu 22.04, Humble, Docker 29.9.2, MAXN_SUPER. Fresh: no `~/slamnav`. Everything is rebuilt from `results/jetson/setup/`, not re-derived.

## Host side (done 2026-11-13)
- Repo: sparse clone of branch `jetson` @ `dd4a5c2` (as on board 1).
- **Deviation, path only:** venv at **`~/slamnav/ros1py`** (board 1: `~/ros1py`, made by Anish), to keep everything inside `~/slamnav`. No `python3-venv`/`ensurepip` on this board (host apt not allowed), so `python3 -m venv --without-pip` + pip bootstrapped with the system pip 22.0.2 (`--target` into the venv); venv pip 26.3.
- Venv packages, pinned to board 1 versions: rospy 1.15.11, genpy 0.6.14, std_msgs 0.5.13.post0, sensor_msgs 1.13.0.post3, geometry_msgs 1.13.0.post2, rosgraph_msgs 1.11.3.post2 (rospypi); torch 2.11.0, torchvision 0.26.0 (jetson-ai-lab jp6/cu126); numpy 2.2.6, pillow 12.3.0.
- cuDSS 0.7.1.4 (`libcudss-linux-aarch64-0.7.1.4_cuda12-archive.tar.xz`, NVIDIA redist, sha256 `f283c31b…a750b8`) in `~/slamnav/nvlibs`. cuSPARSELt not needed (torch imports without it).
- `~/slamnav/pylibs`: opencv-python-headless 4.10.0.84.
- `rosfs/python_logging.conf` = official Noetic file (from laptop `/opt/ros/noetic`), md5 `b4772bc1…` (same as board 1).
- **Deviation, path only:** `TORCH_HOME=~/slamnav/torch`; `resnet18-f37072fd.pth` copied from the laptop, md5 `e0b1c919…` (same as board 1).
- `ros1env.sh` = board 1 version with the venv path changed and `TORCH_HOME` added (`setup/ros1env.sh` updated).
- Check: torch 2.11.0, `cuda.is_available()` True, cv2 4.10.0 from pylibs, numpy 2.2.6, sensor_msgs/geometry_msgs import, `resnet18(pretrained=True)` loads.
- A pre-existing `~/.cache/torch/kernels` (dated 2026-08-05, not ours) was left untouched.

## ORB-SLAM3 source (done 2026-11-13)
- Upstream `4452a3c` sent as a git bundle from the laptop `~/ORB_SLAM3` over the hotspot LAN (saves mobile data); patch applied. **`git diff 4452a3c` md5 = `fa344910684d6125bf7c3366541f09ae`** (unchanged). `ros_mono.cc`: 0 `resize` calls.
- Mono_noviewer package restored from `setup/`: `ros_mono_noviewer.cc` md5 `3dc7a081…`, `CMakeLists.txt` `24c2861a…`; diff vs `ros_mono.cc` is the one viewer-flag line.
- Dockerfile (`d4298705…`) and `build_orbslam.sh` (`41b9b74d…`) restored unchanged.

## Docker access
- Initially blocked (`arjuna` not in the `docker` group); fixed by Anish on 2026-11-13. No containers or images of others existed on this board.

## J1 (done 2026-11-13 13:20)
- Display checked before starting the container: one X socket `/tmp/.X11-unix/X1`, `who` shows arjuna's desktop session on `:1` → container gets the X mount and `DISPLAY=:1`. `xhost +local:` deferred to the J6 viewer smoke run (it lasts only for the desktop session).
- Image `slamnav-noetic` `083ce25a6c1e` (4.38 GB) built from `setup/Dockerfile` (md5 `d4298705…`, unchanged) with `--network=host`; log `~/slamnav/docker/build_opencv.log`, no errors.
- Container `slamnav`: `--net=host -v ~/slamnav:/work -v /tmp/.X11-unix:/tmp/.X11-unix -e DISPLAY=:1 -e ROS_IP=127.0.0.1 -e ROS_MASTER_URI=http://127.0.0.1:11311`.
- Checks (same as board 1): Python cv2 4.4.0 (`/usr/local`), `cv_bridge` from `/opt/cv_bridge_ws`, `libcv_bridge.so` links only 4.4 libs; build info: NEON FP16, GTK+ 3.24.20, TBB 2020.1, Eigen 3.3.7, Lapack NO, carotene HAL; Pangolin, tmux present.
- roscore in container tmux session `core`. Round trip (`setup/roundtrip.sh`): host venv rospy publishes `std_msgs/String` and `sensor_msgs/Image` (mono8); container `rostopic echo` receives both.

## J2 (done 2026-11-13 13:41)
Built in the container from `setup/build_orbslam.sh` (`-j2`). Three build-environment fixes were needed at the ROS step (board 1 never reached it); none touches the patched tree (`git diff 4452a3c` md5 still **`fa344910…`**) or the `.cc` sources:
1. **`ros-noetic-tf` added to the image** (new last apt layer; Dockerfile md5 now `4b7ffaf1…`). The ROS example `manifest.xml` (and Mono_noviewer's) depends on `tf`; ros-base lacks it. Version 1.13.4-1focal.20250520, same release as the laptop. `ros_mono.cc` does not use tf.
2. **Sophus headers installed to `/usr/local/include/sophus`** (`make install` in `Thirdparty/Sophus/build`, added to `build_orbslam.sh`, md5 now `e06ab3cd…`). As on the laptop, whose `/usr/local/include/sophus` is byte-identical to `Thirdparty/Sophus/sophus` (`diff -rq` empty). The ROS example CMakeLists has no `Thirdparty/Sophus` include dir; `ImuTypes.h` needs `sophus/se3.hpp`. Lives in the container: re-run on container recreation.
3. **Mono_noviewer include path:** its `CMakeLists.txt` (md5 now `c47e7d89…`) also lists `/work/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3`, so the unchanged `#include "../../../include/System.h"` resolves as in the original package (which gets it via `${PROJECT_SOURCE_DIR}`). `ros_mono_noviewer.cc` still differs from `ros_mono.cc` by the one viewer-flag line.

| file | mtime | md5 |
|---|---|---|
| sources (`src/*.cc`, `ros_mono.cc`, `ros_mono_noviewer.cc`) | 12:44:17–12:44:19 | — |
| `Thirdparty/DBoW2/lib/libDBoW2.so` | 13:16:30 | |
| `Thirdparty/g2o/lib/libg2o.so` | 13:23:40 | |
| `lib/libORB_SLAM3.so` | 13:31:37 | `3ce7df6e1a107619f91fe4f833404d0a` |
| `Examples_old/ROS/ORB_SLAM3/Mono` | 13:39:22 | `99b2519be55759724f7065825db5dfb0` |
| `mono_noviewer/ORB_SLAM3_noviewer/Mono_noviewer` | 13:40:51 | `0cc38164c5b60e933ea89f424bfed531` |

All binaries are newer than all sources (no stale binary).
- **Flags:** `-march=native` accepted by GCC 9.4 on aarch64 for every target; no flag changes.
- **Warnings** (1643, first full build `logs/orbslam_build_notf.log`): all known cosmetic kinds — Eigen `AlignedBit` deprecated (942), `-Wreorder` incl. KannalaBrandt8, `-Wsign-compare` incl. ImuTypes, unused `t_track`/`t_resize`/`t_rect`. No others.
- **Links** (ROS env sourced): Mono and Mono_noviewer link only OpenCV **4.4** libs (calib3d, core, features2d, flann, highgui, imgcodecs, imgproc), `/opt/cv_bridge_ws` cv_bridge (4.4), `/usr/local` Pangolin, `/work/ORB_SLAM3/lib/libORB_SLAM3.so`; 0 "not found". (Without ROS sourced, `libORB_SLAM3.so` shows ROS libs as not found: the patch links ROS into the core library, as on the laptop.)
- **EuRoC.yaml** md5 `f4d516b5…` = laptop = Part E `yaml_md5`.
- **Startup check** (`logs/j2_start_check.log`): Mono_noviewer with ORBvoc.txt + EuRoC.yaml loads settings and vocabulary, starts the KF-id publisher, and on SIGINT saves both trajectories and prints `[PROP-FINAL]` / `[FINAL STATS]` (all 0, no input). No segfault.

## J4 (done 2026-11-13 13:50): descriptor equality PASS, plus the CLAHE extension
Inputs: the 20 committed J4 frames (`j4_frames.json`; regenerated with the committed `j4_prep.py`, frame list identical). Laptop node `781802e9` on the laptop RTX 3060 (CUDA); Jetson timed node `3b0c5144` (J3+D1) on board 2's Orin GPU; both `_mode:=xmap _xmap_thresh:=0.8768`; fed by the committed `j4_feed.py`; compared with the committed `j4_compare.py`. Files: `board2_j4/`.

| comparison | what it isolates | min cosine | median | pass (≥ 0.999, 20/20) |
|---|---|---|---|---|
| **A** laptop node + laptop-CLAHE vs Jetson node + laptop-CLAHE | hardware/software stack (the J4 gate) | **0.999999821** | 0.999999881 | **PASS** |
| **B** Jetson node + laptop-CLAHE vs Jetson node + Jetson-CLAHE | the ±1 px CLAHE (NEON vs x86 SIMD) difference | **0.999999642** | 0.999999881 | **PASS** |
| **C** laptop node + laptop-CLAHE vs Jetson node + Jetson-CLAHE | end to end, as in a real run | **0.999999464** | 0.999999821 | **PASS** |

- Laptop-CLAHE PNGs were byte-identical on both machines (md5 per file). Jetson-CLAHE made in the container (`clahe_equal.py`, OpenCV 4.4.0 aarch64).
- CLAHE pixel differences on board 2 are **identical to board 1** (same per-image counts 199…168, max abs 1): deterministic, platform-level.
- A is the same as board 1 (min 0.99999982).
- `[DESC-T]` (20 per run): first KF 1069 / 375 ms (CUDA warm-up), rest median 28.6 / 29.2 ms. **Not timing results:** clocks not locked, no clean-machine check; recorded only to show the timing lines work.
