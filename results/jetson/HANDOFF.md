# HANDOFF (paused 2026-11-11 13:35 IST, by owner request)

## Exact step
**J2, ORB-SLAM3 rebuild against OpenCV 4.4 in the container.** At pause: third-party libs done (DBoW2, g2o; Sophus at 95%), main `libORB_SLAM3.so`, `Mono` and `Mono_noviewer` not yet built. Expected to complete unattended about 14:20–14:25 IST today.

Done: J0 (plan + decisions), J1 except the final roscore round-trip test, J3, D1, J4 (PASS), J5 data copy, posthoc_frag wrapper + equivalence check. J5 harness mirroring, J6, J7 not started.

## Running on the Jetson (left running, untouched at pause)
- Container **`slamnav`** (image `slamnav-noetic` `09efd40a98d2`), PID 1 `sleep infinity` = host PID **144394**.
- Inside it, tmux session **`build`**: host PIDs **146888** (tmux), **146889** (bash -c wrapper), **146891** (`bash /work/build_orbslam.sh`), **148653** (`make -j2`). Child compiler PIDs change continuously.
  - Log: **`~/slamnav/logs/orbslam_build2.log`** (`/work/logs/...` in the container). Ends with `=== BUILD_DONE` and `EXIT=<code>` when finished.
  - Earlier logs: `orbslam_build.log` (first attempt, failed on OpenCV 4.2), `orbslam_build2_aborted.log` (stale-build start, aborted).
- A few `<defunct>` make/cc1plus zombies from the aborted start: harmless (PID 1 `sleep` does not reap them); they disappear when the container is recreated.
- **No roscore is running** (the new container has not had one started yet).
- Nothing else of ours is running on the host. The old `noetic` container was removed by Anish.
- Disk: 18 GB free on `/` (floor 8 GB).

## Blocked, and on what
- **J7 timing runs:** clean machine. At the last checks the 11 `cvat_*` containers were crash-looping (`Restarting (255)`); grafana/clickhouse up. Needs the admin window, plus `sudo jetson_clocks` by Anish before each run.
- **J6 smoke:** needs the J2 build to finish and the J5 Jetson harness script (not yet written).
- Nothing currently blocked on permissions. **geometry_msgs: installed by Anish into `~/ros1py` (rospypi, 1.13.0.post2) — yes, it happened;** J4 ran after it and passed.

## Next 3 actions
1. **Check the build:** `grep -E "^===|^EXIT" ~/slamnav/logs/orbslam_build2.log`; review errors/warnings; record `libORB_SLAM3.so`, `Mono`, `Mono_noviewer` mtimes (must be after their sources) and `git diff 4452a3c | md5sum` (= `fa344910…`) in BUILD_NOTES; commit.
2. **Finish J1:** start roscore in the container under tmux (`tmux new -d -s core "source /opt/ros/noetic/setup.bash; roscore"`), re-run the host→container publish/echo round trip, commit.
3. **J5 harness:** write `tools/jetson/run_euroc_jetson.sh` mirroring `run_euroc.sh` exactly (container: roscore, `monitor.py`, `clahe_node.py _resize_width:=0 _resize_height:=0`, `kf_logger.py`, Mono or Mono_noviewer, `euroc_session_publisher.py 1.0 MH_02 MH_05`; host: `loop_closure_node_jetson.py _mode:=xmap _xmap_thresh:=0.8768`; host `tegrastats --interval 500 --logfile`), then the two J6 smoke runs (Mono on `:1` vs Mono_noviewer) to quantify the viewer's cost.

## Open items to report on later
- Optional: feed the container's own CLAHE output to the Jetson node and compare with the laptop descriptors (about 1 min), to measure the effect of the ±1 CLAHE differences.
- The laptop repo (branch `proposal-v2`) has untracked copies of `tools/jetson/*` (identical to those committed here); nothing was committed on the laptop.
