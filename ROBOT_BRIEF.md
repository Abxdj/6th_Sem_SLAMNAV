# ROBOT_BRIEF.md: two-session recording on the college robot, then replay

You are Claude Code on Anish's **laptop**, in the repo, on branch `jetson` (latest `f6c27f4`). Read these first: `results/jetson/HANDOFF.md`, `REPORT_JETSON.md`, `BUILD_NOTES.md` and `JETSON_BRIEF.md`. Their shared-board rules still apply unless this brief says otherwise.

**Robot:** the same board as J1–J7 (board 2), reached as `arjuna@<IP>`. **Anish gives you the IP each session; the hotspot changes it.**

**Permission:** the admin has given **full access to the robot**. You may now:
- run the robot's own ROS 2 stack (`~/arjuna_ws`, read and launch only);
- use the OAK camera and `/dev/ttyUSB0` (the LiDAR).

**Never edit anything in `~/arjuna_ws` or `~/WasteRobot`.** Our own launch files and configs live in `~/slamnav/robot/`.

**Who does what:**
- **Anish drives** the robot with the robot's own teleop, walking beside it. You never send drive commands (`/cmd_vel`).
- **You** start and stop the sensors and recording over SSH, when Anish says.

**Purpose:** a descriptive real-world check of the same method. It is not a new hypothesis test, and it gives the paper one figure plus a paragraph. It is also the KSCST deliverable.

---

## R0: post hoc check of the J7 r1 merge (laptop only; do this first)

The pre-registered verdict in REPORT_JETSON stays as written: r1 is **outside** the 2 m / 45° criterion.

In a separate `results/jetson/POSTHOC_JETSON.md`, clearly labelled post hoc:
- For J7 r1 (injection) and the two within-criterion merges, assess the **merged map's alignment** the same way as POSTHOC_E. Did the merge place session 2 correctly relative to ground truth (error at merge time, vs drift later)?
- Report the numbers plainly, whichever way they come out.
- Also mark the Jetson-ORB-SLAM3 citation as verified (Roy, Yadav, Jain, arXiv:2608.17874, Aug 2026).

Commit it, then report the result to Anish before R1.

---

## R1: sensor setup and plan (before any recording)

### 1. Plan file

Write `results/robot/PLAN_ROBOT.md` and **commit it before any recording**. It must state:
- **What this is:** descriptive, a few session pairs, no statistical test.
- **The fixed threshold:** τ = **0.8768**, unchanged from EuRoC, with **no re-tuning on robot data**. Thresholds don't transfer between datasets (a known finding of ours). So the node logs the top-1 similarity for **every** keyframe, and its precision and recall on robot data can be reported post hoc.
- **Arms:** control vs injection, 3 replays each per session pair, on the same Jetson setup as J7 (`Mono_noviewer`, clocks locked, fan at max, clean board).
- **Correctness criterion:** **2 m / 45°**, with the LiDAR path as the reference (see R4).
- **What will be reported:** merges per arm, correctness, proposal outcomes, and the timing numbers as in J7.

### 2. Camera

Launch `depthai_ros_driver` (already installed) from **our own** launch file and params, so that:
- **only the left mono camera (CAM_B, OV7251) streams,** at 640×480 and 30 fps;
- RGB, depth, the right camera and the IMU are off;
- it publishes the raw image plus camera info.

Use parameter names from the installed package's own config and docs; don't guess them. Then:
- **Check:** measure the actual rate with `ros2 topic hz`, and confirm the timestamps are host time (not device time).
- **Record:** the camera is on **USB 2**. Note it in the plan; one mono stream fits.

### 3. Calibration

Read the factory calibration with depthai. For CAM_B at 640×480: K, the 14-coefficient rational distortion model, and the hfov. Save the result to `results/robot/oak_calib.json`.

### 4. Camera-to-robot offset

**Ask Anish to measure, with a ruler, the camera's position and facing relative to the LiDAR centre** (forward, left, up in cm, and yaw), and record it in the plan.

### 5. LiDAR SLAM (the reference path)

Use the robot's own stack, `ros2 launch arjuna_slam slam_mapping.launch.py` (motors, odometry + EKF, RPLidar C1, slam_toolbox, RViz). **Read** `~/arjuna_ws/src/arjuna_slam/config/slam_toolbox_config.yaml` to learn the frame names and settings.

**Session 2 needs slam_toolbox in localization mode on session 1's map,** so that both reference paths share one map frame:
- Write our **own copy** of the config in `~/slamnav/robot/`. It must be identical to theirs except for localization mode and the map file.
- Session 1 ends with `serialize_map` (the slam_toolbox service) to `~/slamnav/robot/maps/<pair>_s1`.

Their launch file also starts RViz on the robot's display. If it can't be disabled with a launch argument, start the same nodes from **our own** launch file without RViz. Don't edit theirs.

### 6. Recording script

Write `~/slamnav/robot/record.sh <pair> <session>`, and commit a copy to `setup/robot/`. It records a ROS 2 bag of:
- left image + camera info;
- `/scan`;
- the odometry topic(s);
- `/tf` and `/tf_static`;
- slam_toolbox's pose topic, if it publishes one.

It also writes a `meta.txt`: date, time, session, the slam_toolbox mode and map file, `ros2 topic hz` for each topic, free disk, and temperatures. **Stop if free disk falls below 15 GB.**

### 7. Dry run

Record **30 seconds** with the robot standing still, then check:
- every topic is present at the expected rate;
- the TF tree reaches from `map` to the LiDAR frame;
- the image looks right (save one frame as a PNG for Anish).

Report to Anish before recording for real.

---

## R2: recording (Anish drives; you run the sensors)

**The protocol is in the plan.** Give it to Anish as a short checklist:
- **Where:** an indoor area with some texture (a corridor plus a lab or room), under constant lighting. **Avoid** long blank walls and glass.
- **How:** slow driving (about 0.3 m/s or less), smooth turns, and short pauses at corners.
- **Session 1, about 3–5 minutes:** a loop through the area. Save the map at the end.
- **Session 2, about 3–5 minutes, same day:** slam_toolbox in localization mode on map 1. Start from a different place, and plan the route so that:
  - **about half** retraces part of session 1;
  - **some stretches** are driven **in the opposite direction** (the low-overlap case where learned proposals helped on EuRoC);
  - the rest is new ground.
- **Record:** a rough sketch or description of both routes, for the paper.
- **Optional:** a second pair the same way, if the first one recorded cleanly and there's time.

**While recording:** watch the topic rates. If the LiDAR localization visibly fails in session 2 (the robot jumps on the map), **stop and redo it**. Reference paths that aren't in one frame are useless.

---

## R3: conversion (on the laptop, offline; cost isn't in the timed runs)

1. **Convert the ROS 2 bags to ROS 1** with the pip package `rosbags` (`rosbags-convert`), in a venv on the laptop.
2. **Undistort the images** with the full 14-coefficient model from `oak_calib.json`, using `cv2.getOptimalNewCameraMatrix` with alpha = 0 (no black borders). Write the new K with zero distortion.
   - **Check by eye** on 3 frames that straight edges come out straight, and save before/after PNGs.
3. **Write the ORB-SLAM3 config** `robot_mono.yaml`: the new K, zero distortion, the camera fps, and the same ORB extractor settings as the EuRoC config. Any change must be justified in BUILD_NOTES.
4. **Make the input match EuRoC:** produce two image folders plus timestamps per session in the same format `euroc_session_publisher.py` reads, so the existing harness runs unchanged.
5. **Extract the LiDAR reference path** for each session (`map` → LiDAR frame, transformed by the measured camera offset), at every image timestamp, into a TUM-format "ground truth" file per session.

---

## R4: replay and analysis (on the Jetson, clean board)

**Before running, Anish must:** lock the clocks and fan, and close the robot stack.

**Runs:** 3 control + 3 injection per session pair, interleaved, `Mono_noviewer`, the same harness as J7, plus the CLAHE step as in all our runs.

**Analysis (the J7 tools, plus the LiDAR reference in place of EuRoC GT):**
- **Merges:** per arm, cross-session merges (with `posthoc_frag` via the wrapper).
- **Correctness:** the matched keyframes' LiDAR-reference positions within **2 m / 45°**.
- **Proposal outcomes:** the full `[PROP]` accounting.
- **Timing:** descriptor ms, drop %, RAM, power.
- **Post hoc, labelled:** precision and recall of τ = 0.8768 on robot keyframes, using the logged similarities and the LiDAR reference.

**Report:** `results/robot/REPORT_ROBOT.md`, in the same structure as REPORT_JETSON:
- a plain verdict with evidence labels and n;
- one figure: both sessions' LiDAR paths on the map, with merge points marked.

---

## Rules (in addition to the Jetson brief)

- **Commit at each step** on `jetson` (or a new `robot` branch off it). **Fetch to the laptop and push** at each checkpoint.
- **Don't keep raw bags in git.** Store bags in `~/slamnav/robot/bags/` and copy them to the laptop; commit only small derived files (calibration, configs, reference paths, logs).
- **Don't move the robot.** Never publish `/cmd_vel`. **If anything looks unsafe** while Anish drives, say so, and the `/estop` command is:
  `ros2 topic pub --once /estop std_msgs/msg/Bool "{data: true}"`
- **Stop and report if:**
  - calibration or undistortion looks wrong;
  - session 2 localization fails;
  - free disk falls below 15 GB;
  - three replays crash;
  - anything would need editing `~/arjuna_ws`.
- **Ask before** any batch over 2 hours.
