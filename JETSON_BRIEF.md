# JETSON_BRIEF.md: edge feasibility on the Jetson Orin Nano

You are Claude Code on Anish's **laptop** (Ubuntu 20.04, ROS Noetic, RTX GPU). The repo and ORB-SLAM3 are on this laptop as before; read `PROJECT_STATUS.md` first.

The target is a **college-owned Jetson Orin Nano Super 8 GB**, reached over SSH as `arjuna@172.17.35.93`. Run every Jetson command as `ssh arjuna@172.17.35.93 '...'`. Before you start, ask Anish to run `ssh-copy-id arjuna@172.17.35.93` once, so SSH never prompts for a password.

## Goal (descriptive, not a new experiment)

Show that the system runs on edge hardware, and measure it:
- descriptor latency per keyframe;
- ORB-SLAM3 tracking time per frame;
- input frame-drop %;
- peak RAM and GPU use;
- whether the cross-session merge still happens.

Use **one pair, MH_02→MH_05** (Part E, the strongest pair), with **3 control + 3 injection runs**. This is not a hypothesis test. The paper's statistics stay the desktop ones.

## What is already on the Jetson (verified by Anish, do not redo)

**Platform:**
- JetPack 6: L4T R36.4.7, Ubuntu 22.04, ROS 2 Humble on the host.
- Power mode MAXN_SUPER. 128 GB NVMe with about 31 GB free.

**Two decisions already made:**
- **ROS Noetic + CUDA in one container is not possible on JetPack 6.** The design is therefore split:
  - **Container:** ORB-SLAM3, roscore, the session publisher and the logger run inside a Noetic container (Ubuntu 20.04, CPU only). ORB-SLAM3 doesn't need the GPU.
  - **Host:** the ResNet18 node runs on the host in a venv with CUDA PyTorch. It talks ROS 1 to the container over `--net=host` using pure-Python rospy from rospypi.
- The round trip (host publish → container `rostopic echo`) has been **tested and works**.

**Host environment, all user-level:**
- Run `source ~/slamnav/ros1env.sh` first in every host shell. It:
  - strips Humble's `PYTHONPATH`, which otherwise shadows the ROS 1 message packages;
  - activates `~/ros1py`;
  - adds `~/slamnav/nvlibs/*` to `LD_LIBRARY_PATH`.
- Installed in `~/ros1py`:
  - rospy, std_msgs, sensor_msgs, rosgraph_msgs (rospypi);
  - torch 2.11.0 + torchvision 0.26.0 (`pypi.jetson-ai-lab.io/jp6/cu126`);
  - numpy 2.2.6.
- `~/slamnav/nvlibs/` holds cuDSS **0.7.1.4** (torch needs `libcudss.so.0`; cuDSS 1.x ships `.so.1` and must not be symlinked).
- `torch.cuda.is_available()` is True. ResNet18 FP32 is 6.7 ms per image (random input, clocks not locked).

**Leftover:** a test container named `noetic` (ours, running roscore). Stop it once your own container works: `docker stop noetic`.

## Shared-board rules (binding; the board is college property and others use it)

**Hard prohibitions:**
- **No sudo, no host apt, no edits to `~/.bashrc` or anything outside `~/slamnav`.** If something needs root, stop and tell Anish.
- **Never touch other people's containers or services:** the `cvat_*` stack, `ollama`, grafana, clickhouse, anything not created by you. No `docker stop`, `rm` or `prune` on anything you did not create. `docker system prune` is forbidden.
- **Don't run `arjuna-motor-ops`** or anything robot-related.

**Where things go:**
- Everything of ours lives in `~/slamnav/` and in containers or images you create. Name them with the `slamnav-` prefix.
- **Disk:** stop and report if free space on `/` drops below 8 GB.

**Timing runs need a clean machine.** At the last check:
- 11 CVAT containers were crash-looping (`Restarting (255)` every minute);
- grafana was using more than 100% CPU;
- ollama was running.

These would contaminate tracking time and frame drops. So:
- Builds, smoke tests and the descriptor-equality check can run now.
- The **6 timing runs only run when** `docker ps` shows no `cvat_*` container restarting or running, `ollama ps` shows no model loaded, and the GUI browser is closed. Anish will arrange a window with the board's admin.
- If the machine isn't clean, **do not run them; report and wait.**
- Before every timing run, Anish must have run `sudo jetson_clocks` on the Jetson (it resets on reboot). Check with `ssh ... 'cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq'`; the two values must be equal.

## Tasks (in order; commit each in the Jetson clone on branch `jetson`; no `git push`)

### J0: clone and plan

1. Clone the repo to `~/slamnav/repo` on the Jetson: copy it from the laptop with `rsync -a --exclude results/ --exclude '*.png'`, or `git clone` if the network allows. Create branch `jetson` from `proposal-v2` (`f368598`).
2. Write `results/jetson/PLAN_JETSON.md` **before any run**. It must contain:
   - the purpose (edge feasibility, descriptive, n = 3 per arm, no test);
   - the exact config: power mode, `jetson_clocks`, pair, arms, the τ in use, node md5s (original and Jetson);
   - what will be reported;
   - the clean-machine conditions above.

   Commit it.

### J1: Noetic build container

1. Write `~/slamnav/docker/Dockerfile`, `FROM ros:noetic-ros-base` (already pulled), so the build is reproducible:
   - **apt packages inside the image are fine:** build-essential, cmake, git, libeigen3-dev, libboost-all-dev, libssl-dev, libglew-dev, libepoxy-dev, libgl1-mesa-dev, `ros-noetic-cv-bridge` (pulls OpenCV 4.2), `ros-noetic-image-transport`, python3-numpy, tmux.
   - **Pangolin v0.6** from source (the version ORB-SLAM3 builds against).
2. Build it as image `slamnav-noetic`.
3. Run a persistent container `slamnav` with `--net=host -v ~/slamnav:/work`, with roscore inside. Set `ROS_IP=127.0.0.1` and `ROS_MASTER_URI=http://127.0.0.1:11311` in the container, and add the same two exports to `~/slamnav/ros1env.sh` on the host. This avoids hostname-resolution problems between host and container.
4. Use tmux **inside the container** for long-running processes. tmux is not on the host and must not be apt-installed there.

### J2: ORB-SLAM3 with our patch, inside the container

1. Clone upstream ORB-SLAM3 to `/work/ORB_SLAM3`, check out `4452a3c`, and apply `orb_slam3_patches/proposal_v2.patch` from the repo.
2. **Verify the result matches the laptop build:** run `git diff 4452a3c` here and on the laptop's `~/ORB_SLAM3` (at `9aad4f8`); the md5 sums must be equal. Confirm the `ros_mono.cc` resize removal is included.
3. Build with **`-j2`**. The 8 GB is shared between CPU and GPU, and others' services are using RAM.
4. **aarch64 fixes:** if `-march=native` fails, replace it with `-mcpu=native` and record the change.
   - **Allowed:** build-flag changes, recorded in `results/jetson/BUILD_NOTES.md`.
   - **Not allowed:** source changes beyond the patch. If one seems necessary, stop and report.
5. Build the ROS `Mono` node (Examples_old/ROS). Extract the vocabulary.
6. Check the `.so` and `Mono` modification times.

### J3: node adaptation (minimal diff)

`cv_bridge` is not available in the host venv. In a copy of `ros_nodes/loop_closure_node.py`, make these changes:
- **Replace only the image conversion with numpy:** `np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)[:, :msg.width]`.
- **Assert** `msg.encoding == 'mono8'`. If any other encoding arrives, stop and report; don't add conversions.
- **Change nothing else:** not the preprocessing, weights, τ (0.8768), exclusion window or topics.
- **Diff:** commit the diff against the original (md5 `781802e997edfb22b6d31bf08184ecf4`), with the new md5 in the report.

**How weights load:** check how the laptop node loads its weights. If it uses torchvision `IMAGENET1K_V1`, the cached file is already at `~/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth` on the Jetson. If it uses anything else, copy the identical file.

### J4: descriptor equality (gate before any timing)

1. Take 20 keyframe-sized images from MH_02 `cam0`.
2. Compute descriptors with the **laptop** node code (laptop GPU) and with the **Jetson** node code (Orin GPU), using identical preprocessing.
3. **Pass:** every image's cosine(laptop, Jetson) ≥ 0.999. Save `results/jetson/descriptor_equality.json`.
4. If it fails, stop. τ was calibrated on laptop descriptors and would not carry over.

### J5: data and harness

1. Copy EuRoC **MH_02 and MH_05** (only what the harness reads, plus ground truth) from the laptop to `~/slamnav/data/euroc/` with `rsync`. Find the paths in `run_euroc.sh`.
2. Mirror the **Part E harness exactly**, as described in `REPORT_XMAPE.md` and `run_euroc.sh`:
   - two sessions in one ORB-SLAM3 process;
   - `/orb_slam3/new_session` → `ChangeDataset`;
   - the same publisher, rate and gap;
   - `kf_logger.py`;
   - `[PROP]` accounting;
   - the C7 timing counters;
   - `SaveKeyFrameTrajectoryAllMapsTUM`.
3. **Where each piece runs:**
   - in the container: `euroc_session_publisher.py`, `kf_logger.py`, Mono;
   - on the host venv: the node only.
4. During every run, log host-side `tegrastats --interval 500 --logfile` without sudo; whatever counters it can read are enough.

### J6: smoke

Run one injection run of MH_02→MH_05 (not counted). Check all of the following:
- ORB-SLAM3 completes;
- `[PROP]` totals add up to `received`;
- the node logs a latency for each keyframe;
- a merge either happens or doesn't, and it is logged;
- no out-of-memory, and no `NvMapMemAlloc` error 12 storms.

If error-12 messages appear repeatedly, record the free RAM and report before going on.

### J7: timing runs (only on a clean machine; see the rules)

1. Run 6 runs, interleaved C, I, C, I, C, I, with new run tags only.
2. Before each run, record into the run log:
   - `docker ps`, `ollama ps` and `free -h`;
   - the power mode and the clock check;
   - the uptime.
3. Analyse with the existing tools:
   - cross-session merge yes/no via `posthoc_frag.py` (md5 `610bdb7a…`, frozen);
   - correctness at 2 m / 45° against ground truth;
   - descriptor latency per keyframe (median and p95, from the node's own timing: preprocessing plus forward pass, `cuda.synchronize`d);
   - tracking ms per frame (median and p95, from C7);
   - drop %;
   - peak RAM and GPU from tegrastats.

## Report: `results/jetson/REPORT_JETSON.md`

1. **Platform:** model, L4T, power mode, clock lock, the split architecture, and the background state during the runs.
2. **Build notes and deviations:** flags; the node diff with its md5.
3. **Descriptor-equality result.**
4. **Table per arm:** merges x/3 (cross-session, correct); descriptor ms/keyframe (median/p95); tracking ms/frame (median/p95); drop %; peak RAM; peak GPU %.
5. **Comparison with the laptop numbers,** clearly labelled as **different hardware, not a controlled comparison.**
6. **Every run listed:** tag, arm, outcome, crash, drop %, and background state.
7. **Plain verdict,** with evidence labels and n:
   - real-time feasible or not;
   - whether the merge behaviour matched the desktop's (MH_02→MH_05 desktop result: control 0/10, injection 10/10), with n = 3 stated plainly.

**Related work to cite when interpreting:** Jetson-ORB-SLAM3 (Roy et al., arXiv:2608.17874) already ran ORB-SLAM3 with CNN loop closure on an Orin Nano. Our contribution here is checking *our* proposal path on edge hardware. Don't claim novelty for edge deployment.

## Stop and report if

- a build fails after the allowed flag changes;
- descriptor equality fails;
- three consecutive runs crash;
- disk falls below 8 GB;
- anything needs sudo, or touches non-ours services;
- the machine isn't clean when J7 is due.

Ask before any batch over 2 hours. **Timebox: about a week.** If J2 isn't building by day 3, report so Anish can decide whether to drop the Jetson section.
