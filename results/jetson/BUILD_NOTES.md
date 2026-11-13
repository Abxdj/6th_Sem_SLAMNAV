# BUILD_NOTES: Jetson build and deviations

**Board 2 (from 2026-11-13): see `BOARD2.md` for its J1/J2 record, the three build-environment fixes (ros-noetic-tf, Sophus header install, Mono_noviewer include path), mtimes and md5s.** Sections below were written on board 1 and still describe the setup.

Setup files are copied into `results/jetson/setup/` (originals live outside the repo in `~/slamnav/`).

## Board 2 build-environment fixes at the ROS step (J2, 2026-11-13): build-only, no source changes beyond the patch
`git diff 4452a3c` md5 stays `fa344910684d6125bf7c3366541f09ae`; no `.cc`/`.h` file is edited. Details, mtimes and md5s in `BOARD2.md`.
1. **`ros-noetic-tf` added to the image** (one apt layer; Dockerfile md5 `4b7ffaf1…`). The ROS example `manifest.xml` (and the Mono_noviewer one) lists `tf`; ros-base lacks it. Same release as the laptop (1.13.4-1focal.20250520). `ros_mono.cc` does not use tf.
2. **Sophus headers installed to `/usr/local/include/sophus`** (`make install` in `Thirdparty/Sophus/build`, in `build_orbslam.sh`, md5 `e06ab3cd…`). Mirrors the laptop, whose `/usr/local/include/sophus` is byte-identical to `Thirdparty/Sophus/sophus`. Needed because the example CMakeLists has no Sophus include dir. Container-local: re-run `build_orbslam.sh` after recreating the container.
3. **Mono_noviewer include path:** its `CMakeLists.txt` (md5 `c47e7d89…`) also lists `/work/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3`, so the unchanged `#include "../../../include/System.h"` resolves as in the original package. `ros_mono_noviewer.cc` still differs from `ros_mono.cc` by the one viewer-flag line.

## Platform split
- **Container `slamnav`** (image `slamnav-noetic`, `FROM ros:noetic-ros-base`, Ubuntu 20.04, CPU only), `--net=host`, `-v ~/slamnav:/work`, `-v /tmp/.X11-unix:/tmp/.X11-unix`, `DISPLAY=:1`, `ROS_IP=127.0.0.1`, `ROS_MASTER_URI=http://127.0.0.1:11311`. Runs ORB-SLAM3 (Mono / Mono_noviewer), roscore, publisher, `clahe_node.py`, `kf_logger.py`, `monitor.py` (D2).
- **Host venv `~/ros1py`** (Ubuntu 22.04, JetPack 6): the descriptor node only, CUDA PyTorch.
- **psutil in the container cannot see the host node.** System-wide CPU and GPU come from host `tegrastats`.

## Image (`setup/Dockerfile`, md5 `d429870558fa3531ce19ca53d5c77f19`)
- `docker build --network=host`: the default bridge network has no DNS on this board ("Temporary failure resolving").
- apt in image: build tools, Eigen, Boost, GLEW/epoxy/GL, `ros-noetic-cv-bridge`, `ros-noetic-image-transport`, `libopencv-dev` (4.2, unused by our builds), `python3-numpy`, `python3-psutil` (D2), tmux; GTK3, TBB, image codecs, python3-dev, xvfb (installed, not used: see Display).
- **Pangolin v0.6** from source.
- **OpenCV 4.4.0 from source (Option A, owner-approved)**, `/usr/local`, Python 3 bindings. Matches laptop `~/opencv` @ `c3bb57afea`: Release, no contrib, GTK3 (3.24.20), TBB 2020.1, Eigen 3.3.7, Lapack NO (as laptop), CUDA/OpenMP off, FAST_MATH off.
  - **Modules built (BUILD_LIST):** core, imgproc, imgcodecs, videoio, highgui, features2d, flann, calib3d, python3. These are what laptop `Mono` links (calib3d, core, features2d, flann, highgui, imgcodecs, imgproc), what `cv_bridge` links (core, imgcodecs, imgproc), and what the Python nodes use; videoio is a highgui dependency.
  - **LAPACK, checked 2026-11-13: same on both, no difference.** `Lapack: NO` in `getBuildInformation()` for laptop Python cv2, laptop C++ (`/usr/local/bin/opencv_version --verbose`), and container Python and C++. The laptop was configured `WITH_LAPACK=ON` but CMake found no CLAPACK/LAPACKE headers (`Atlas_CLAPACK_INCLUDE_DIR-NOTFOUND`, `LAPACK_IMPL=Unknown`), so LAPACK was not used; neither `libopencv_core.so.4.4` links LAPACK/BLAS. OpenCV uses its internal solvers on both.
  - **Differs from laptop, unavoidable on aarch64:** IPP off (x86-only; laptop IPP 2020.0.0); SIMD baseline NEON FP16 + carotene HAL vs laptop SSE3 + AVX/AVX2/AVX512 dispatch. **ARM vs x86 SIMD is an unavoidable platform difference.**
  - **Differs, no effect on used code:** tests/perf tests off (laptop on); FFmpeg off (laptop on; no video I/O used).
  - `pkg-config opencv4` still reports 4.2.0 (apt `.pc`); CMake finds 4.4 via `HINTS /usr/local`.
- **cv_bridge** rebuilt: ros-perception/vision_opencv `noetic` @ `cfabf72` (laptop `~/cv_bridge_ws` commit), Release, `catkin_make --pkg cv_bridge`, against `/usr/local` 4.4. `libcv_bridge.so` links only 4.4 libs. Scripts must `source /opt/cv_bridge_ws/devel/setup.bash` (as laptop `run_euroc.sh` sources `~/cv_bridge_ws`).

## OpenCV equality checks
- **CLAHE (laptop 4.4 x86 vs container 4.4 ARM)**, 20 J4 frames (`tools/jetson/clahe_equal.py`): raw decode, BGR decode and BGR2GRAY identical; **`clahe.apply` differs by ±1 in 107–203 of 360,960 px per image (~0.05%)**. Located: laptop CLAHE on the container's grey image reproduces the laptop output exactly, so the difference is inside CLAHE (SIMD path). Recorded as the ARM/x86 SIMD difference. Its effect on descriptors is not yet measured (J4 fed both nodes laptop-CLAHE images).

## ORB-SLAM3 (J2)
- Upstream `4452a3c` + `orb_slam3_patches/proposal_v2.patch`; `git diff 4452a3c` md5 **`fa344910684d6125bf7c3366541f09ae`** = laptop `~/ORB_SLAM3` @ `9aad4f8`. `ros_mono.cc` resize removal included (0 `resize` calls, as laptop).
- Build script `setup/build_orbslam.sh` (md5 `41b9b74d…`): upstream `build.sh` order, but **`-j2`** everywhere (upstream uses unbounded `make -j`). ROS example: only target `Mono` built.
- **`-march=native`:** accepted by GCC 9.4 on aarch64 for every target (board 2 full build); no flag change.
- First build attempt (OpenCV 4.2) failed at `find_package(OpenCV 4.4)`; after Option A, all build outputs were wiped as container root (`setup/rebuild_clean.sh`) and rebuilt.
- Board 2: built, mtimes/md5s/warnings in `BOARD2.md` (J2).

## Mono_noviewer (owner decision: J7 timing runs use viewer off) — DEVIATION from laptop setup
- Separate rosbuild package `~/slamnav/mono_noviewer/ORB_SLAM3_noviewer/` (copied to `setup/mono_noviewer/`); the patched tree is untouched.
- `src/ros_mono_noviewer.cc` (md5 `3dc7a081b9fed844dba96c43d458a414`) vs `ros_mono.cc` (md5 `3829417b26a9d7b59f4df7f3422c9f5e`): one line, `ORB_SLAM3::System::MONOCULAR,true` → `false` (diff in `setup/mono_noviewer/ros_mono_noviewer.diff`).
- `CMakeLists.txt` (board 1 md5 `24c2861a…`; board 2 md5 `c47e7d89…` after fix 3 above): copy of the example's, `${PROJECT_SOURCE_DIR}/../../../` → `/work/ORB_SLAM3/`, only target `Mono_noviewer`. `manifest.xml`: description renamed only.

## Display
- Real X display is **`:1`** (not `:0`). `xhost +local:` run as arjuna (no sudo).
- GL from the Noetic container renders with **llvmpipe (CPU)** under both runc and nvidia runtimes (`glxinfo -B`): focal Mesa has no Tegra driver. So the viewer on `:1` is CPU-rendered, like xvfb. Hence Mono_noviewer for J7; J6 smoke quantifies the viewer's cost (Mono on `:1` vs Mono_noviewer).

## Host venv additions (all inside `~/slamnav`, except geometry_msgs)
- `~/slamnav/pylibs`: `opencv-python-headless==4.10.0.84` (pip `--target --no-deps`). The node's unchanged preprocessing calls `cv2.cvtColor(GRAY2RGB)` (pure channel copy, verified).
- **`geometry_msgs` 1.13.0.post2 installed into `~/ros1py` by Anish** (rospypi, option A), because `sensor_msgs.msg` imports it; without it the node cannot start. My own pip attempt was blocked by the permission check.
- **rospy logging fix:** rospypi `rospy` ships no `python_logging.conf`, so `loginfo` was silently dropped (no `[DESC-T]`, no node counts). `ros1env.sh` now sets `ROS_PYTHON_LOG_CONFIG_FILE` to the official Noetic file copied from the container (`~/slamnav/rosfs/python_logging.conf`, md5 `b4772bc1…`), and `ROS_HOME`/`ROS_LOG_DIR` under `~/slamnav/rosfs`.
- `ros1env.sh` (md5 `9bb7683e…`; original saved as `ros1env.sh.bak`): `ROS_IP=127.0.0.1`, `ROS_MASTER_URI=http://127.0.0.1:11311`, `PYTHONPATH=~/slamnav/pylibs`, the logging vars.

## Node (J3 + D1)
- `ros_nodes/loop_closure_node_jetson.py`, md5 **`3b0c5144a9c4c38a34b4b548d7989433`** (original `781802e9…`). Diffs: `node_J3.diff`, `node_J3_D1.diff`.
- **D1 note for the report:** `torch.cuda.synchronize()` before each timing reading adds a small cost the desktop node did not have.
