# SLAM project status (13 Nov 2026)

**Repo:** github.com/Abxdj/6th_Sem_SLAMNAV.
- `master` and `proposal-v2` are at `f368598`.
- **`jetson`** holds all the Jetson work, latest `f6c27f4` (J7 + REPORT_JETSON). It's fetched to the laptop; push it if Claude Code hasn't (`git push origin jetson`).

**Desktop experimental phase: CLOSED.** 240 pre-registered runs (Parts B–F). Do not add runs.

| Part | Pair | Control | Load-only | Injection | Test |
|---|---|---|---|---|---|
| B | MH_02→MH_04 | 4/10 | 2/10 | 9/10 | p = 0.057 |
| C | 2 high-overlap pairs | 18/20 | 19/20 | 20/20 | null (ceiling) |
| E | 3 low-overlap pairs | 0/30 | 0/30 | 15/30 | CMH p = 7.7e-7; MH0105 verification-limited |
| D | V1_01→V1_03 | 7/10 | 6/10 | 10/10 | confounded by fragments |
| F | V1_01→V1_03 replication | 3/10 | 3/10 | 7/10 | p = 0.18, prediction held |

## Jetson edge check: DONE on board 2 (descriptive, n = 3 per arm)

**Board 2:** the robot's Orin Nano Super 8 GB, at `arjuna@<hotspot IP>` (10.172.73.38 on 13 Nov).
- Same JetPack 6 as board 1. Board 1 was returned.
- `arjuna` was added to the `docker` group, and Anish's SSH key is on the account. **Tell the admin.**

**Setup:** a Noetic container with ORB-SLAM3 (OpenCV 4.4 built from source, matching the laptop) and the host ResNet18 node (CUDA torch 2.11, cuDSS 0.7.1.4). It's all reproducible from `setup/` on branch `jetson`.

**J4 descriptor equality: PASS** on both boards. Lowest cosine 0.99999946 across the whole chain (laptop CLAHE + node vs Jetson CLAHE + node). τ = 0.8768 carries over.

**J7 (MH_02→MH_05, Mono_noviewer, clocks locked, fan at max, clean board):**

| | Control | Injection |
|---|---|---|
| Cross-session merges | 0/3 | 3/3 (2 ours, 1 DBoW2) |
| Within 2 m / 45° | — | 2/3. **Our r1 merge: 2.3 m / 2.6°, OUTSIDE the criterion** |
| Tracking CPU ms/frame, median / p95 | 27.4 / ~39 | 27.5 / ~40 (budget 50 ms at 20 Hz) |
| Descriptor ms/KF, median / p95 | — | 13.2 / 14.5 (pre 4.9 + copy 0.3 + forward 7.8) |
| Drop % | 0.53–0.60 | 0.53–0.58 (laptop ≤ 0.02) |
| Peak RAM / GPU | 3.9 GB / ≤ 24% | 4.9 GB / 33–35% |
| Power / max temperature | 8.6 W / 49.6 °C | 8.8 W / 49.6 °C |

**Verdict:** real-time feasible, and merge behaviour matches the desktop (control 0/10, injection 10/10 there).

**Deviations from the brief:**
- tracking is a CPU-time proxy, so the real-time claim rests on the drop rate;
- the timing runs used no viewer (the viewer costs about 0.4 of a core: CPU rendering in the container);
- the timing calls synchronize the GPU;
- OpenCV on ARM uses NEON where x86 uses IPP;
- CLAHE differs by ±1 px between ARM and x86, but its effect on the descriptors was measured as negligible.

**Handling the r1 merge:**
- **Keep the pre-registered verdict** (outside the criterion).
- **Next session:** a post hoc POSTHOC_JETSON.md, assessing the merged map's alignment against GT for r1 and the two good merges, in the style of POSTHOC_E.
- **The paper's safety claim must be reworded:** "no merge outside the criterion in 240 desktop runs; on the Jetson, 1 of 2 proposer merges was 2.3 m away (just outside the 2 m threshold, n = 3)", plus the post hoc result.

**Board state:** the `slamnav` container is idle. **Clocks are locked and the fan is at max until a reboot**, so tell the admin. HANDOFF.md has the cleanup steps.

## Robot recording (next; waiting for the admin's permission)

**The robot:**
- OAK-D Lite: left OV7251 **global-shutter mono 640×480** (CAM_B), on USB 2. The factory calibration is a 14-coefficient rational model, so undistort offline (fx ≈ fy ≈ 454, cx 330.6, cy 223.7).
- RPLidar C1 on `/dev/ttyUSB0`.
- Their stack is `~/arjuna_ws`: `ros2 launch arjuna_slam slam_mapping.launch.py` runs the motors over I2C, odometry + EKF, the LiDAR, slam_toolbox and RViz.
- Teleop: `ros2 run arjuna_controller teleop_node` (`+`/`-` speed, `e` estop). Emergency stop: `/estop`. The motors stop after 0.5 s without `/cmd_vel`.
- No Nav2 config, so **drive both sessions by hand over SSH.**

**Plan:**
1. Session 1: mapping. **Save the slam_toolbox map.**
2. Session 2: slam_toolbox in **localization mode on map 1**, on an overlapping route with some stretches driven in reverse.
3. Record: left mono + camera info, `/scan`, odometry, `/tf`, `/tf_static`.
4. Offline: convert to ROS 1 (`rosbags`), undistort, write the ORB-SLAM3 config, replay control vs injection, and check merge correctness against the LiDAR reference.

**Descriptive.** About 2–3 days. It's the KSCST deliverable (O2) and a figure for the paper.

**Ask the admin:** permission to run their stack, drive the robot and record, and when the robot is free.

## KSCST SPP (deadline 30 Nov, 5 PM; the guide submits)

Notes doc complete. Anish is writing the final text in his own words.

**Open items:**
- theme;
- SPP coordinator;
- facilities;
- prices;
- signatures;
- the ₹1,180 fee;
- the declaration clause.

**Update O1 (edge deployment):** frame it as checking the method on edge hardware (cite Jetson-ORB-SLAM3), and use the J7 numbers as preliminary results.

## Paper

**Schedule:** Sections III–V in November → full draft 20 Dec → guide review in January → **IROS, 1 Mar 2027**.

**Add:**
- a Jetson paragraph and table (J7, descriptive);
- the reworded safety claim;
- related work: Cioffi & Scaramuzza 2026, Jetson-ORB-SLAM3, SuperPoint-SLAM3, AnyLoc in DPV-SLAM.

**Still to do:** figure scripts (Fig. 2, Fig. 3, Table II).

## Resume

1. Laptop: `cd ~/mono-slam-cnn-loop-closure && claude`. Then: "Continue from results/jetson/HANDOFF.md", plus the POSTHOC_JETSON request.
2. The hotspot IP may change, so give Claude Code the current one.
3. Get the admin's answer on recording with the robot.
