# PLAN_ROBOT: two-session recording on the college robot, then replay on the Jetson

**Written and committed before any recording** (including the R1 dry run). Branch `jetson`. Brief: `ROBOT_BRIEF.md`.

## 1. What this is
- **A descriptive real-world check of the same method.** It is not a hypothesis test: no p-values. It gives the paper one figure and a paragraph, and is the KSCST deliverable.
- **Scale:** one session pair, a second one optionally if the first records cleanly. 3 control + 3 injection replays per pair.
- **Platform:** board 2, the same Jetson Orin Nano Super as J1–J7. The robot is driven by Anish with the robot's own teleop; I never publish `/cmd_vel`.

## 2. Fixed threshold, no re-tuning
- **τ = 0.8768**, unchanged from EuRoC. **No re-tuning on robot data.** Thresholds don't transfer between datasets (a known finding of ours), so the outcome at this τ is what gets reported.
- **Node unchanged:** `ros_nodes/loop_closure_node_jetson.py`, md5 `2c5fc64a…` (J7), args `_mode:=xmap _xmap_thresh:=0.8768`. It already logs the **top-1 cross-map similarity and candidate for every keyframe** that has an eligible keyframe in another map: `XMAP PROPOSAL … score=` when ≥ τ, `xmap best=… | no proposal` otherwise. It also dumps every descriptor (`descs.npz`). So precision and recall at τ on robot keyframes can be computed **post hoc**, labelled as such.

## 3. Arms and replay setup (same as J7)
- Control (`none`) vs injection (`resnet18`), **3 replays each per pair, interleaved C, I, C, I, C, I**, `Mono_noviewer`, speed 1.0, the J7 harness (`tools/jetson/run_euroc_jetson.sh`) with the CLAHE step as in all our runs.
- Clocks locked (`jetson_clocks`), fan at max, MAXN_SUPER, and a clean board by `bg_state.sh` before every run. **See §10:** the board currently fails "clean" because of a `brltty` log flood that needs sudo to stop.
- Input is converted offline on the laptop (R3) into the EuRoC folder format `euroc_session_publisher.py` reads, so the harness runs unchanged. The conversion cost is not in the timed runs.

## 4. Correctness criteria (both reported; the primary stays primary)
**Reference:** the LiDAR path, `map → laser` from slam_toolbox, transformed to the camera by the measured offset (§7), interpolated at every image timestamp, one TUM file per session. Both sessions share one `map` frame (session 2 is localization on session 1's map, §6).

- **Primary (pre-registered):** a cross-session merge is correct if its matched keyframes are within **2 m / 45°** on the LiDAR reference. This is the J7 / Part E definition. On a planar robot the angle is the heading (yaw) difference; roll and pitch are not observed by the 2D LiDAR and are taken as 0 on a flat floor.
- **Secondary (pre-registered, owner addition 2026-12-02):** the merged map's **alignment error at merge time**, by the POSTHOC_E method against the LiDAR reference:
  - s1-anchored Sim3 fitted to the session-1 KFs of the spanning map;
  - RMSE of session-2 KFs in the **0–5 s after the merge**;
  - computed with `tools/jetson/posthoc_jetson.py`, the frozen `posthoc_e.py` functions.
- **"Correct" means within the range Part E's merges showed (0.027–0.044 m), read as an upper limit: RMSE ≤ 0.044 m.** A merge aligned better than 0.027 m is not counted as incorrect; 0.027 m is reported for reference only.
- **Reference-noise rule:** the 0.044 m limit was measured against motion capture. The R1 dry run estimates the LiDAR reference's own noise. If it is above ~0.05 m, a looser secondary limit is proposed and **committed as an amendment before any real recording**.
- If a merge's 0–5 s window has fewer than 3 session-2 KFs, the secondary is "not evaluable" for that merge. It is reported as such, not as failed.

## 5. Camera (R1.2; measured 2026-12-02)
- **Hardware:** OAK-D-Lite-AF (MXID 194430108143067E00), **USB 2**: the driver reports "USB SPEED: HIGH" and sysfs 480 Mbps. One mono stream fits.
- **Driver:** `depthai_ros_driver` 2.12.2 from our own launch and params (`setup/robot/launch/oak_left.launch.py`, `setup/robot/config/oak_left.yaml`). Parameter names were taken from the installed package and its own runtime warnings:
  - `CamArray` pipeline;
  - RGB and right: `i_publish_topic: false` (`i_disable_node` requires `i_simulate_from_topic`, so it does not disable);
  - left: `i_resolution: "480P"`, `i_fps: 30.0`;
  - IMU off via **`pipeline_gen.i_enable_imu: false`** (`camera.i_enable_imu` alone left a 250 Hz IMU stream);
  - IR off; `rectify_rgb:=false`.
- **Verified:**
  - The device pipeline dump has only **`left_mono`** (plus the small system logger) as a device → host stream. RGB and right have no output stream; there are 0 IMU messages. `results/robot/oak_pipeline_dump.json`.
  - `/oak/left/image_raw`: 640×480 `mono8`, **29.99 Hz** (`ros2 topic hz`), no gaps > 1.5 frame periods in 10 s.
  - `/oak/left/camera_info` is published.
  - **Timestamps are host time:** the header stamp is 25–90 ms old on arrival (median ~26–29 ms). Device time would be offset by the device uptime.

## 6. LiDAR SLAM (the reference path) (R1.5)
- **Our launch:** the robot's own nodes, launched from `setup/robot/launch/robot_slam.launch.py`: `motor_driver`, `arjuna_odometry/odometry.launch.py` (wheel odometry, EKF, static TF, robot_state_publisher) and `rplidar_ros/rplidar_c1_launch.py` (`/dev/ttyUSB0`, frame `laser`, `/scan`), plus slam_toolbox 2.6.10, **without RViz**. `arjuna_slam/slam_mapping.launch.py` has no argument to disable RViz. Nothing in `~/arjuna_ws` is edited.
- **Session 1:** `async_slam_toolbox_node` with `slam_mapping.yaml`, **byte-identical** to `arjuna_slam/config/slam_toolbox_config.yaml` (md5 `0288f80a…`). It ends with `save_map.sh` → `/slam_toolbox/serialize_map` to `~/slamnav/robot/maps/<pair>_s1`.
- **Session 2:** `localization_slam_toolbox_node` with `slam_localization_<pair>.yaml`, made by `make_loc_config.py`. It is identical except `mode: localization` and an added `map_file_name: …/<pair>_s1`, and the diff is logged.
- **Frames** (robot config): `map → odom` (slam_toolbox) → `base_footprint` (EKF) → `base_link` (+0.15 m z) → `laser` (+0.125 m x, +0.22 m z).
- **Session-2 start pose (protocol, to be confirmed in the dry-run localization test):**
  - slam_toolbox localization needs an initial pose. With only mode and map file changed, it starts at the map origin, which is session 1's start pose.
  - So **session 2's LiDAR localization starts with the robot at session 1's start point.** Anish then drives to session 2's start place, and I log a start marker when he says "start".
  - The **replayed session-2 image sequence begins at that marker.** Frames from the transit are excluded from replay, but kept in the bag and the reference.
  - If the dry run shows that a start pose parameter is required, the minimal one (`map_start_at_dock: true`, i.e. session 1's first node) is added and recorded as an amendment.
- **Robot-side notes:**
  - `camera_link` is defined twice with different offsets: the static publisher has x 0.130, the URDF has x 0.0. We don't use it; the camera offset is measured (§7).
  - The EKF config lists `/bno055/imu`, but no node in the mapping launch publishes it.

## 7. Calibration and camera offset
- **Factory calibration** (`results/robot/oak_calib.json`, depthai 2.24, CAM_B, OV7251, 640×480):
  - K: fx 454.03, fy 454.08, cx 330.60, cy 223.68;
  - **14-coefficient** distortion (rational + thin prism + tilt): k1..k6 = −4.0586, 5.4671, −0.00055, −0.00015, −2.4142, −4.0578, 5.4644, −2.4117; s1..s4 = 0; τx 0.00284, τy −0.00742;
  - hfov 70.35° (spec 72.9°).
- ROS `camera_info` carries only the first 8 coefficients, so R3 undistorts with **all 14** from depthai.
- **Camera → LiDAR-centre offset:** **pending Anish's ruler measurement** (forward, left, up in cm, and yaw). It will be added here by amendment before R2.

## 8. Recording (R1.6, R2)
- *(Superseded by §12.1: two bags per session, ref and cam.)* `~/slamnav/robot/record.sh <pair> <s1|s2> [seconds]` (copy in `setup/robot/`) records a ROS 2 bag of:
  - `/oak/left/image_raw`, `/oak/left/camera_info`;
  - `/scan`;
  - `/odom`, `/odometry/filtered`;
  - `/tf`, `/tf_static`;
  - `/map`, `/map_metadata` (for the figure);
  - slam_toolbox's pose topic, if one is published.
- It also writes `<pair>_<session>_meta.txt`: date and time, session, slam_toolbox mode and map file, `ros2 topic hz` per topic, free disk, temperatures, config md5s and `ros2 bag info`.
- **It stops if free disk falls below 15 GB.** Bags stay in `~/slamnav/robot/bags/` and are copied to the laptop, not committed.
- **Bag size:** 640×480 mono8 at 30 Hz is about 9.2 MB/s, about 2.8 GB per 5-minute session. 63 GB is free.
- **Protocol for Anish (R2 checklist):**
  - **Where:** indoors with texture (a corridor plus a lab or room), constant lighting; avoid long blank walls and glass.
  - **How:** slow (≤ 0.3 m/s), smooth turns, short pauses at corners.
  - **Session 1 (3–5 min):** a loop through the area; save the map at the end.
  - **Session 2 (3–5 min, same day):** localization on map 1. Start the LiDAR at session 1's start point (§6), drive to a different start, say "start", then:
    - about half retraces session 1;
    - some stretches are driven in the opposite direction;
    - the rest is new ground.
  - A rough sketch or description of both routes, for the paper.
  - If localization visibly fails in session 2 (the robot jumps on the map): **stop and redo.**

## 9. What will be reported (`results/robot/REPORT_ROBOT.md`, REPORT_JETSON structure)
- **Merges per arm:** cross-session merges via the `posthoc_frag` wrapper.
- **Correctness:** primary and secondary (§4).
- **Proposal outcomes:** the full `[PROP]` accounting (level-1 sum = received).
- **Timing as in J7:** descriptor ms/KF (pre / h2d / fwd), tracking-CPU proxy, drop %, RAM, GPU, power, temperatures.
- **Post hoc, labelled:** precision and recall of τ = 0.8768 on robot keyframes.
- **One figure:** both sessions' LiDAR paths on the map, with merge points marked.
- **A plain verdict** with evidence labels and n.

## 10. Known environment issue (board 2, 2026-12-02)
- **`brltty`** (braille daemon, root, started by udev) has claimed the **CH340 USB-serial adapter** (`1a86:7523`). It is logging every byte it reads: about 143,700 journal lines in 2 minutes, with `systemd-journald` + `rsyslogd` at about 29 % of one core.
- Nothing in the robot stack uses the CH340: the motors are on I2C and the LiDAR is the CP210x at `/dev/ttyUSB0`. So driving is not affected.
- It adds CPU load and constant disk writes, and will likely make the R4 replays fail the clean-board check (load < 0.5).
- **Stopping it needs sudo** (owner or admin), e.g. stop and disable `brltty` and its udev rule, or unplug the CH340 if it is unused.

## 11. Amendments from the R1 dry run (2026-12-02, committed before any real recording)
1. **Session-2 start pose.** slam_toolbox 2.6.10 localization refuses to load a map without a start pose and does not support `map_start_at_dock` in localization (`dryrun/DRYRUN.md`). The session-2 config therefore differs from the robot's in **three** lines: `mode: localization`, `map_file_name`, and **`map_start_pose: [0.0, 0.0, 0.0]`** (session 1's start pose). The §6 protocol is unchanged: session 2's LiDAR starts with the robot placed at session 1's start point and heading. **Session 1's start point must be marked on the floor (tape, with a heading mark).**
2. **LiDAR reference noise.** The standing-still dry run gives exactly 0 mm, because slam_toolbox processes no scans without motion. It cannot decide the §4 noise rule. **Proposed motion repeatability test, before any real recording (needs Anish to drive, about 5 minutes):**
   - Tape a mark with a heading line. Start mapping on it, drive a slow loop of about 5–10 m, and stop back on the mark.
   - Repeat 3 times. Then serialize, restart in localization mode at the mark, and do the same 3 loops.
   - **Reference noise ≈ spread of `map → laser` at the returns** (it includes about 1 cm of placement error, so it is an upper bound).
   - If it is above about 0.05 m, a looser secondary limit is proposed and committed here before recording.
3. **Camera image looks wrong** (`dryrun/dry_s1_frame.png`): no sharp edges anywhere. The optical path (lens film or cap, smudge, obstruction) must be checked and a new frame confirmed before any recording.

## 12. Amendments (owner, 2026-12-02, committed before any real recording)
### 12.1 Session-2 camera start (separate bags)
- Each session is recorded as **two bags** (`record.sh <pair> <s1|s2> <ref|cam>`, which replaces the single bag in §8):
  - **ref:** `/scan`, `/odom`, `/odometry/filtered`, `/tf`, `/tf_static`, `/map`, `/map_metadata`, `/pose`;
  - **cam:** `/oak/left/image_raw`, `/oak/left/camera_info`.
- **Session 1:** ref and cam start together at session 1's start mark.
- **Session 2:**
  - the **ref bag starts at session 1's start mark** (localization `map_start_pose [0, 0, 0]`, §11);
  - Anish then drives to session 2's own start;
  - the **cam bag starts only there**, so session 2's first images are not the same view as session 1's start.
- The **camera start time** (ISO and epoch) is written to the cam meta and appended to the session's ref meta (`camera_start=`). The replayed session-2 image sequence is the whole cam bag; no frames are cut afterwards. This replaces the "start marker, frames before it excluded" wording in §6.

### 12.2 Planar reference: all reference comparisons in the plane
- The LiDAR reference is 2D (x, y, yaw), at every image timestamp, transformed to the camera by the measured offset (§7). **Camera height h is a constant** from the measured offset.
- **Primary (2 m / 45°):** distance between the matched keyframes' reference positions in **x–y**; angle = **|yaw difference|** wrapped to [0°, 180°]. The camera's yaw offset cancels in the difference.
- **Secondary (≤ 0.044 m, 0–5 s after the merge):** the POSTHOC_E s1-anchored method with a **planar alignment**:
  - Each keyframe's reference point is **(x, y, h)**. A Sim3 (Umeyama, the `umeyama_sim3` of `analyze_pv2.py`, as in POSTHOC_E) is fitted on the session-1 KFs of the spanning map against these points.
  - The error of each session-2 KF is the **x–y component** of the residual. The secondary value is the RMSE of those x–y errors in the 0–5 s window after the merge KF.
  - This is a planar variant of the frozen `posthoc_e.merge_profile`, which uses the full 3D residual. It will be a new, separately committed function that reuses the frozen `umeyama_sim3`, `assoc` and `kf_stamps`.
  - Part E's 0.044 m was a 3D residual against motion capture; an x–y residual is ≤ the 3D one, so the limit is marginally more lenient here. Stated, not adjusted.
- Own-fit numbers and the s1-anchored curve (reported descriptively, as in POSTHOC_E) use the same planar treatment.
