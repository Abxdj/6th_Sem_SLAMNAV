# DIAGNOSIS_BRIEF.md: Gazebo calibration and mapping diagnosis

You are Claude Code running on Anish's Ubuntu 20.04 laptop (`Zephyrus`, RTX GPU, ROS Noetic).
Repo: `~/mono-slam-cnn-loop-closure` (branch `audit-snapshot`). ORB-SLAM3 source: `~/ORB_SLAM3` (patched, base commit `4452a3c`).

Your job is to find out **why ORB-SLAM3 maps the recorded Gazebo drive badly**, to test each hunch below with evidence, and to understand the earlier "node running changes behaviour" result. You run experiments, watch them, and write a report.

The human is a final-year student. They want evidence, not reassurance. Every claim in your report must say how many runs support it and whether it is confirmed, suggestive or untested.

---

## 1. System facts (already verified; don't re-derive them)

**Pipeline.**
- `rosbag play bags/drive1.bag` publishes `/camera/image_raw` (mono8, 640x480).
- ORB-SLAM3 `Mono` (ROS node, `~/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3`) reads that topic. Tracking publishes `std_msgs/Int32` keyframe ids on `/orb_slam3/new_keyframe_id`.
- The optional `ros_nodes/loop_closure_node.py` (ResNet18, adaptive P98 threshold, `SKIP_RECENT=100` keyframes, warm-up 60) publishes `Int32MultiArray [current_kf, matched_kf]` on `/loop_closure/candidate_kfids`.
- LoopClosing injects those pairs after `DetectNBestCandidates` (loop list only).

**Harness.** `scripts/replay_bag.sh <none|resnet18|resnet18_dry|dino|efficientnet> <bag> <tag> [rate] [start_s] [duration_s]`
- The env var `YAML=` overrides the config. If it's missing, patch it in (see §6).
- Output goes to `results/gazebo_ab/<tag>_<mode>/{meta.txt,mono.log,desc.log,KeyFrameTrajectory.txt}`.
- The script refuses to run if a ROS master is up or the output folder exists.
- `rate 0.5` is half speed. One full replay takes about 55 min.
- `resnet18_dry` remaps the node's output to `/loop_closure/dry_run`, so it runs the node with zero injection. The remap has been verified.

**Log lines worth parsing in `mono.log`:**
- `Creation of new map with id: N`
- `Merge finished`
- `*Loop detected`
- `LoopClosing: injected external candidate KF a for current KF b`
- `[ABORT-NEAR] candidate KF a vs current KF b`
- `[STATS] ...`
- `[FINAL STATS] ...` (often lost, because the node segfaults at shutdown on every run; trajectory data is still saved)
- `Sophus ensure failed ... Scale factor must be greater-equal epsilon` (a crash during a merge or loop Sim3)

**`desc.log`:**
- `LOOP CLOSURE: KF a matches KF b | score=... | adaptive_thresh=...`
- `KF n | best=... | thresh=... | no proposal`

**Bag.** `bags/drive1.bag` is 15.5 GB. It holds only `/camera/image_raw`: 107,938 frames over about 27 min, roughly 67 msg/s. There is **no ground truth** (no `/odom`, no model states), so ATE is impossible on Gazebo.

**Camera.** The robot is the TurtleBot3 **Waffle** (not the Pi). Its camera is 1920x1080 with `horizontal_fov=1.3439`, downscaled to 640x480 (non-uniformly: 3x horizontally, 2.25x vertically).
- That gives fx≈402, fy≈536.4, which matches `config/turtlebot3_waffle.yaml` (fx 403, fy 536.4). The intrinsics are believed correct.
- `Camera.fps: 30`, `nFeatures: 2000`, `iniThFAST: 5`, `minThFAST: 1`. ORB-SLAM3's defaults for the two FAST thresholds are 20 and 7.
- `config/turtlebot3_waffle_fast20.yaml` is the same file with FAST 20/7.

**Results so far, replaying the same bag at 0.5x:**

| Arm | n | Maps created (mean) | Merges (mean) | Loop corrections (mean) |
|---|---|---|---|---|
| Control | 10 | 5.1 | 0.2 | 2.5 |
| Dry (node runs, output discarded) | 5 | 4.2 | 1.2 | 2.0 |
| Injection | 5 | 4.0 | 1.6 | 2.0 |

- Merges: node running vs control p=0.0014; injection vs dry p=0.49. So the effect comes from **the node running**, not from injected information.
- Dry runs crashed partway in 2 of 5 (one Sophus, one unknown); controls crashed 0 of 10.
- Of 128 ResNet18 proposals in the injection runs, 120 matched a keyframe only 100–220 keyframes back. These are temporal near-duplicates just outside `SKIP_RECENT`, not revisits.
- 22 of the 128 proposals were injected (17%). All of them were rejected by the covisibility check, and 0 corrections came from injection.

**Elsewhere, for context.** After removing a 640x480 resize bug in `ros_mono.cc`, live KITTI 00 matches standalone ORB-SLAM3: median ATE 9.40 m live against 8.86 m standalone, n=3 each. The live pipeline is fine on real data; the problem is specific to Gazebo.

---

## 2. Hypotheses to test (the human's and ours)

Rank each one in the final report as **confirmed / refuted / suggestive / untested**, with numbers.

| ID | Hypothesis | How to test | What would confirm it |
|---|---|---|---|
| H1 | **Low FAST thresholds (5/1)** fill each frame with weak, noisy corners, so matching is poor and tracking is lost repeatedly | Replay the failure segment with FAST 5/1, 12/5 and 20/7, 3 times each | Maps created and tracking-loss events fall clearly as the thresholds rise |
| H2 | **Low texture** in the Gazebo world: too few real corners | Count ORB keypoints per frame offline (OpenCV ORB with matching parameters) on frames sampled across the bag and around failures. Look at the frames. | Failures cluster where keypoint counts are low or the view is flat or blank |
| H3 | **Turning in place** (pure rotation, no parallax) causes tracking loss in monocular SLAM | Timestamp map-creation events (§4), extract frames around them, and estimate inter-frame motion (dense optical flow: is the flow field a uniform horizontal shift, i.e. rotation, rather than expanding, i.e. translation?) | Most new-map events follow rotation-dominant motion |
| H4 | **Frame rate and duplicates.** About 67 msg/s from a camera that probably renders at 30 Hz suggests **duplicated or near-identical frames**. That gives zero parallax and keyframe spam (about 5,000 keyframes per run), and also contradicts `Camera.fps: 30` | Hash consecutive frames (exact duplicates), compute mean absolute difference (near-duplicates), and get the true unique-frame rate. Then replay with duplicates dropped, or throttled to 30 Hz (`topic_tools throttle` or a small republisher), with `Camera.fps` set to match | A large share of duplicates; dropping them reduces maps and keyframes |
| H5 | **Resource contention.** Running a GPU network beside ORB-SLAM3 changes its timing, which explains the "node running" effect | Log CPU per process and GPU use (`pidstat -u -p ALL 2`, `nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv -l 2`) in a control segment and a dry segment. Add a **load-only arm** that consumes similar GPU and CPU without subscribing to keyframes (e.g. a script running ResNet18 inference in a loop on random tensors at the node's rate) | The load-only arm reproduces the dry-arm shift in maps and merges |
| H6 | **Is the bag already CLAHE-processed?** The bag topic `/camera/image_raw` is what the CLAHE node used to publish live. If the frames are CLAHE'd, then CLAHE plus low thresholds amplifies noise. If they're raw, replay differs from the live pipeline | Inspect the histograms and local contrast of frames. Check `rosbag info` and connection headers (`callerid`) for which node published the topic | Clear identification of the publisher and the processing state |
| H7 | **Sophus scale crash.** A degenerate Sim3 during merges under poor tracking | Count occurrences across all `results/gazebo_ab/*/mono.log`, and check what preceded each crash | Characterisation only: no fix expected |
| H8 | **Why 83% of proposals were never injected.** Possibly the matched keyframe was culled before lookup, `GetKeyFrameById` only searches the current map, or `NewDetectCommonRegions` returned early | Read `src/LoopClosing.cc` and work out the code paths. If you need evidence, add **clearly marked, temporary** counters on a separate git branch of ORB_SLAM3 (see §6) | A breakdown of the drop reasons, by count |
| H9 | **The "calibration is correct" claim itself** | If Gazebo can be launched headless (`roslaunch turtlebot3_gazebo turtlebot3_world.launch gui:=false`, `TURTLEBOT3_MODEL=waffle`), echo the camera's `camera_info` once and compare K, resolution and `update_rate` with the yaml. Ask the human before launching Gazebo. | K matches. Note the true render rate. |

The human suspected that "the video was slowed down so too many points were tracked". Playback rate does **not** change per-frame feature counts, so treat that version as refuted by design unless you find evidence otherwise. Test the underlying intuition through H1 and H4 instead, and explain it kindly in the report.

---

## 3. Plan and time budget (aim for at most 6 hours of machine time)

**Phase 0: sanity (about 10 min).**
- Confirm the paths and that `Mono` is built: `ls -l ~/ORB_SLAM3/Examples_old/ROS/ORB_SLAM3/Mono`.
- Confirm no ROS master is running, and that there's disk space (`df -h ~`). ROS logs live in `~/.ros/log`.
- Read `scripts/replay_bag.sh`, `ros_nodes/loop_closure_node.py` and the config yamls.

**Phase 1: offline bag analysis, no SLAM (about 45 min). Covers H2, H4 and H6.**
- Read the bag with the `rosbag` Python API and `cv_bridge`/numpy.
- Compute: the true message rate; the share of exact and near-duplicate frames; ORB keypoints per frame on a sample of about 1 in 20 frames (OpenCV `ORB_create(nfeatures=2000, fastThreshold=5)` and `=20`); mean intensity and contrast over time.
- Save plots to `results/diagnosis/` (keypoints over time, duplicate rate over time).
- Save a contact sheet of about 12 representative frames, including the flattest ones. **Look at them yourself.**

**Phase 2: one instrumented full control replay (about 60 min).**
- Run with the monitor from §4.
- Output: an event timeline (map creations, merges, loops, crashes) on bag time, overlaid on the Phase 1 plots. Use it to pick **2–3 failure segments**, each 3–6 min of bag time.

**Phase 3: targeted segment replays (about 3 h).**
- Use `start_s` and `duration_s` to replay only the failure segments.
- Repeat **3 times** per configuration:
  - **H1:** FAST 5/1 (baseline), 12/5, 20/7.
  - **H4:** duplicate-dropped or 30 Hz throttled, with `Camera.fps` matching.
  - **H5:** control vs dry vs load-only, logging CPU and GPU.
- Use new tags such as `diag_<segment>_<config>_r<k>`. Never reuse a tag.

**Phase 4: offline log forensics (about 30 min). Covers H3, H7 and H8.**

**Phase 5: report.**

If something is surprising, stop and investigate rather than finishing the plan blindly. If a phase shows a hypothesis is moot (e.g. 0% duplicates), skip its replays and say so.

---

## 4. Live monitoring (build this first, in `tools/diag/`)

Write `tools/diag/monitor.py`. It runs alongside a replay and writes `events.csv` and `resources.csv` into the run folder:
- **Events.** Tail `mono.log` and `desc.log` and stamp each event line with wall time. Also subscribe to `/clock` if available; otherwise record the `rosbag play` start time so you can map wall time to bag time (bag time = (wall − play_start) × rate + start_s).
  - Event types: `new_map`, `merge`, `loop_detected`, `injected`, `abort_near`, `proposal`, `sophus_crash`, `lost` (any `Fail to track` / `LOST` / `Reseting` line).
- **Keyframe rate.** Subscribe to `/orb_slam3/new_keyframe_id`: count keyframes per 10 s and record the id gaps.
- **Resources.** Every 2 s: CPU% of the `Mono` and descriptor processes (`psutil`), and GPU util/memory (`nvidia-smi` query).
- **Summary.** At the end, print counts per event type and the number of keyframes per map. Also produce a top-down trajectory plot of `KeyFrameTrajectory.txt` (x vs z, coloured by time). Note that it may only contain the final map.

Integrate the monitor without breaking `replay_bag.sh`'s existing behaviour. Either add an opt-in `MONITOR=1` env var, or write a wrapper `tools/diag/run_diag.sh` that calls `replay_bag.sh` and starts and stops the monitor.

---

## 5. Report: `results/diagnosis/DIAGNOSIS_REPORT.md`

1. A one-paragraph verdict on why Gazebo mapping is poor. Name the dominant cause if the evidence supports one.
2. A table of H1–H9: verdict, the key numbers, n runs, and evidence (file paths to plots and logs).
3. What this means for the earlier A/B results (control/dry/injection). Are they still interpretable?
4. A recommended Gazebo configuration (yaml values, playback or throttle settings). Say whether the existing bag can still be used, or whether a re-record is needed: textured world, forward motion with gentle turns, about 30 Hz, and `/odom` or `/gazebo/model_states` recorded for ground truth.
5. A list of every run made: tag, config, segment, outcome, and whether it crashed.
6. Anything you found that contradicts the facts in §1.

Keep the report plain and specific. Mark interpretations as interpretations.

---

## 6. Rules (these are non-negotiable)

- **Do not modify `~/ORB_SLAM3`** unless you need H8 counters. Before touching it:
  - Run `git -C ~/ORB_SLAM3 stash list` and `git -C ~/ORB_SLAM3 status`.
  - Create branch `diag-counters`, add only prints and counters prefixed `[DIAG]`, and rebuild with `make -C build ORB_SLAM3 2>&1 | grep -iE "error|Built target"` followed by the ROS `Mono` build.
  - Check the `.so` and binary **mtimes** to confirm the build took. Silent stale builds have cost us hours before.
  - When finished, switch back, rebuild, and confirm that `git diff` matches the pre-change state. Record everything in the report.
- **Never use `sed -i 'Nd'`** or line-number deletes on source. Use exact-match replacements that assert a single occurrence.
- **Never overwrite or delete** anything in `results/` or `bags/`. Never reuse run tags.
- **One ROS master at a time.** After each run, confirm that `pgrep -f rosmaster` is empty before starting the next.
- **No `git push`.** Commit locally only to a new branch `diagnosis`, and only your tools, plots and report. Keep the bag and large images out (`.gitignore` already excludes `bags/`; keep contact sheets under 2 MB).
- **Speed semantics:** `replay_bag.sh` rate 0.5 means half speed (rosbag `-r`). This is NOT the same as the `speed_mult` argument in `evaluation/*_publisher.py`, where higher means slower.
- **Ask the human before** launching Gazebo (H9), installing system packages with apt, or any step that takes more than 90 min of uninterrupted machine time beyond the plan.
- **Stop and report** if a build fails, the disk drops below 10 GB free, or three consecutive runs crash.
- The 15.5 GB bag is slow to read. Iterate with `rosbag.Bag.read_messages(start_time=..., end_time=...)`; don't load it into memory.
