# HANDOFF (updated 2026-12-02 11:52 IST, board 2 = the robot)

## State
- **Jetson J0–J7: complete** (`REPORT_JETSON.md`). **R0 done:** `POSTHOC_JETSON.md`. The J7 r1 merge was accurate at merge time (0.037 m); the pre-registered verdict "outside 2 m" stands. The Jetson-ORB-SLAM3 citation is verified by the owner.
- **Robot (`ROBOT_BRIEF.md`): R1 in progress, NO real recording yet.**
  - `results/robot/PLAN_ROBOT.md` is committed with amendments §11–§12:
    - session-2 `map_start_pose [0, 0, 0]`;
    - separate ref and cam bags; session 2's camera starts at its own start;
    - all reference comparisons planar;
    - secondary criterion ≤ 0.044 m.
  - **Camera:** OK. OAK-D-Lite left OV7251 only, 640×480 at 30 Hz, host timestamps. The image is good after the lens check (`results/robot/dryrun/lens2_frame.png`).
  - **Calibration:** done (`results/robot/oak_calib.json`, 14 coefficients).
  - **Dry run:** done in both mapping and localization modes (`results/robot/dryrun/DRYRUN.md`).
  - **Noise test: STOPPED.** The LiDAR reference was corrupted by the robot's odometry (`results/robot/noise_test/NOISE_TEST.md`, `ODOM_DIAG.md`):
    - raw encoder ticks are clean;
    - `arjuna_odometry/odometry_node` gives a zig-zag pose with a spiky twist and over-counts rotation about 1.8× (159° for about 90°);
    - the EKF fuses those twist spikes, giving heading jumps of up to 15°;
    - there is no IMU (no `/bno055/imu` publisher, no BNO055 driver or config).

## Decision taken: option 3 (approved by Anish 2026-12-02), NOT STARTED
**Our own odometry node in `~/slamnav/robot/`** replaces the robot's `odometry_node` + EKF for the reference. `~/arjuna_ws` is not edited.
- Reads `/FL_ticks`, `/FR_ticks`, `/BL_ticks`, `/BR_ticks` (20 Hz).
- Updates **once per complete tick set** (all four wheels for the same cycle), so no per-topic half-updates.
- Differential-drive model with left = mean(FL, BL) and right = mean(FR, BR); wheel radius 0.0625 m and 740 ticks/rev from the robot config; **effective track width from calibration**.
- Publishes `/odom` and the `odom → base_footprint` TF. **No EKF.**
- Our launch keeps from the robot stack: `motor_driver`, the robot's `static_transform_publisher` and `robot_state_publisher` (same executables, same config), `rplidar_c1_launch.py`, and slam_toolbox with the **byte-identical** config. It drops their `odometry_node` and `ekf_node`.
- **Before any recording:** a PLAN_ROBOT amendment (§13) pre-registering this deviation, the node's md5 and the calibrated track width. Commit it first.

### Calibration plan (needs Anish, about 5 min)
1. Our stack up (new launch). Record raw ticks plus `/scan`.
2. Anish turns the robot in place, slowly, **two full turns left**, with a tape mark for the start and end heading. Then two full turns right.
3. Effective track = (right − left wheel distance) / (actual angle, 4π rad per direction); average the two directions.
4. Cross-check against the scan-to-scan rotation from `/scan` (optional), and against the diagnostic: 159.1° from ticks for about 90° (actual angle still to be reported by Anish).
5. Also a straight-line check: about 3 m along tile rows, with actual distance from the tile count vs the ticks (checks the wheel radius).

### Noise test rerun (PLAN_ROBOT §11.2), after calibration
- Tile-corner mark: the robot's front-left corner on the corner, left side along the grout line. **No lifting or carrying during the test.**
- Scripts are ready on the robot: `~/slamnav/robot/noise_mark.py <csv> <label>` and `noise_summary.py <csv>`.
- **Mapping:** `map_start`, then 3 slow loops of about 5–10 m back to the mark (`map_ret1–3`), with a ref bag recording throughout.
- `save_map.sh noise2` → **localization** (`robot_up.sh noise2 s2`) at the mark: `loc_start`, then 3 loops (`loc_ret1–3`).
- Decision rule (§4): if the reference noise is above about 0.05 m, propose a looser secondary limit and commit it before recording. Then the **offset measurement** (camera vs LiDAR centre: forward, left, up in cm, plus yaw) → PLAN amendment → R1.7 is complete → R2.

## Running on the robot (board 2; IP changes per hotspot session, last 10.47.192.38)
- **Nothing of ours.** Checked 2026-12-02 11:51:
  - no ROS 2 launches, nodes, bags or samplers of ours;
  - the ros2 CLI daemon (started by our `ros2` commands) was stopped;
  - the `slamnav` Docker container has been exited for 2 weeks.
- **Still running, not ours:** `teleop_twist_keyboard` (PID 13536), started by Anish. The motor driver is stopped, so it drives nothing.
- **Disk:** 62 GB free. Bags in `~/slamnav/robot/bags/` (839 MB: `dry_s1`, `dry_s2`, `noise_s1_ref`, `diag_odom`), all copied to the laptop at `~/robot_bags/`. Map: `~/slamnav/robot/maps/dry_s1.*`.

## Notes for the next session
- **SSH host key:** the robot's ECDSA key is `SHA256:NSuRZGvs…`. Add a new IP only if the key matches (`ssh-keyscan` + compare); see this session's log.
- **Robot scripts** (copies in `setup/robot/`), all run on the robot from `~/slamnav/robot/`:
  - `robot_up.sh <pair> <s1|s2>` / `robot_down.sh`;
  - `record.sh <pair> <s1|s2> <ref|cam> [s]` / `stop_record.sh [ref|cam|all]`;
  - `save_map.sh <pair>`;
  - `oak_test.sh`, `oak_stop.sh`, `grab_frame.py`.
- **slam_toolbox ignores SIGINT on stop:** `robot_down.sh` follows up with TERM, then KILL.
- **Quoting:** write remote scripts locally and `scp` them. An apostrophe inside `ssh '...'` breaks the command.
- **Laptop:** the `jetson` worktree is `~/mono-slam-jetson` (the main checkout stays on `proposal-v2`). Bag-analysis venv: `~/robot_venv` (rosbags 0.9.23).
- **Push:** the permission check blocks `git push` from this session; Anish pushes (`git -C ~/mono-slam-jetson push origin jetson`).
- **Board environment:**
  - brltty grabs the CH340 (`85-brltty.rules`). Its log flood stopped at 10:54:30 when root brltty exited, but it may return on replug or reboot. It needs sudo to disable, and the board must be clean for R4.
  - The robot's camera_link TF is defined twice; we don't use it.
  - The EKF config expects a nonexistent `/bno055/imu`.

## Older items (Jetson)
1. Fold the Jetson table (REPORT_JETSON §4–§7) into the paper as a descriptive edge-feasibility paragraph (n = 3, different hardware).
2. Decide how the r1 merge (2.3 m / 2.6°, outside 2 m; accurate at merge per POSTHOC_JETSON) affects the desktop "no wrong proposal led to a merge" wording.
3. Clean up when the board is returned: `docker rm -f slamnav`, `docker rmi slamnav-noetic ros:noetic-ros-base`, remove `~/slamnav` (after the branch is fetched).
