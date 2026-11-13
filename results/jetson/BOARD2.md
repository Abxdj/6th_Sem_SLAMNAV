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
