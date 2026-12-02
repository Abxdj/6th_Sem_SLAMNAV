# PROPOSAL_FIX_BRIEF.md: making learned loop proposals reach verification

You are Claude Code on Anish's laptop (Ubuntu 20.04, ROS Noetic, RTX GPU).
- Repo: `~/mono-slam-cnn-loop-closure`. Work on a new branch `proposal-v2` created from `diagnosis`.
- ORB-SLAM3: `~/ORB_SLAM3`, a git clone at base `4452a3c` with the project patches uncommitted (diff md5 `54c642ba…`).
- Read `PROJECT_STATUS.md` and `results/diagnosis/DIAGNOSIS_REPORT.md` first. They're the ground truth for everything below.

## Why this exists

Every injection result so far comes from the design, not from what learned descriptors can do:
- **95% of ResNet18 proposals point at keyframes ORB-SLAM3 had already culled** (H8, 102 proposals, `[DIAG]` counters). The rest are covisible neighbours, which the covisibility gate rejects.
- **Proposals are temporal near-duplicates.** 126/128 matched a keyframe 100–220 ids back, just past `SKIP_RECENT=100`.
- **Injection goes into the loop list only, after DBoW2's candidate selection,** and `GetKeyFrameById` only searches the current map, so merge candidates are unreachable.
- **The descriptor is computed on the latest buffered frame,** not on the keyframe's own image.

The research question is **proposal vs verification**: can a learned descriptor propose true revisits that DBoW2 misses, and does ORB-SLAM3's verification accept them? Answering it needs a proposal path that can reach verification at all. Your job is to build that path, instrument it, and test it. Do not tune for a good-looking result.

## Changes (in this order; commit each separately)

### C1: Redirect culled keyframes (C++, `LoopClosing`)
- ORB-SLAM3 does not free culled keyframes. `SetBadFlag` keeps the object and re-parents it.
- Maintain a thread-safe `std::unordered_map<long unsigned int, KeyFrame*>` of every keyframe LoopClosing receives (populate in `InsertKeyFrame`).
- When an external candidate is bad, walk `GetParent()` until a good keyframe is found (cap at about 20 hops). Inject that keyframe, and log `[PROP] redirect a->b hops=n`. If none is found, log a `[PROP] drop culled` reason.
- **First verify in the source** that bad keyframes keep `mpParent` and are not deleted. If that's false, stop and report before designing an alternative.

### C2: Look up across all maps, and route to the merge list
- The lookup must search every map in the Atlas.
- If the candidate's map differs from the current keyframe's map, push it into `vpMergeBowCand`; otherwise push it into `vpLoopBowCand`.
- Log which list each candidate went to.

### C3: Keyframe image and timestamp
- Publish the keyframe timestamp alongside its id: either a new topic `/orb_slam3/new_keyframe` (`std_msgs/Float64MultiArray [id, stamp]`), or keep the old Int32 topic for compatibility and add the new one.
- In `ros_nodes/loop_closure_node.py`, keep a ring buffer of the last about 2 s of frames keyed by header stamp, and compute the descriptor on the frame whose stamp matches (±1 ms). If there's no match, log it and skip; never fall back silently.

### C4: Time-based exclusion in the node
- Replace `SKIP_RECENT=100` (a keyframe count) with an exclusion window in **seconds of sensor time** (`~exclude_recent_s`, default 30).
- Keep the keyframe-count version available as a parameter for back-comparison.
- Also add an optional culled-id topic, `/orb_slam3/culled_keyframe_id`, published where `SetBadFlag` is called from culling. The node then deletes those ids from its database. Treat this as optional: do C1 first and add this only if C1 leaves many redirects of 10 or more hops.

### C5: Per-proposal outcome accounting (permanent `[PROP]` log prefix, cheap)
Every proposal must end in exactly one reason, counted and printed in periodic `[PROP-STATS]` lines:
- `received`
- `redirected` (with hops)
- `not_found`
- `dup_with_dbow2`
- `to_loop_list`
- `to_merge_list`
- `abort_near` (ours only, separate from DBoW2's)
- `sim3_fail`
- `accepted_loop`
- `accepted_merge`

When a loop correction or merge happens, record whether its matched keyframe came from our queue. That is the attribution the paper needs.

Also fix the two harness issues from the diagnosis:
- `replay_bag.sh` should use `pgrep -x rosmaster`.
- The descriptor node should log with timestamps that sort correctly (`python3 -u`, or a single stream).

## Testing plan

**T0: build hygiene.**
- Work on ORB-SLAM3 branch `proposal-v2`, and commit the base project patches first, as commit 1, so the diff is reviewable.
- Rebuild with `make -C build ORB_SLAM3 2>&1 | grep -iE "error|Built target"`, then the ROS `Mono` build.
- Check that the `.so` and `Mono` mtimes advanced.

**T1: sanity on the Gazebo bag segment A** (560–800 s, `replay_bag.sh ... 0.5 560 240`), injection arm, 2 runs.
- Expected: `not_found` and `drop culled` near 0, redirects visible, every proposal accounted for.
- Check that the totals add up to `received`.

**T2: EuRoC V1_02 single-session**, 3 runs each of control, load-only and injection (`launch_euroc_eval.sh` or an equivalent harness with `MONITOR`-style drop logging).
- Report ATE, corrections, and the proposal outcome table.
- Expectation: no accuracy change, because single-session has no headroom. The goal is that the plumbing works.

**T3: multi-session EuRoC (the real experiment).**
- Play `MH_01` then `MH_05` (or `MH_02`→`MH_04`, whichever pair exists on disk) **in one ORB-SLAM3 process**, with a 5 s gap and a timestamp jump so Atlas starts a new map.
- Arms: control, load-only, dry, injection, 3 runs each to start.
- Measure: whether the maps merge, when, and whether the merge's matched keyframe came from our queue; ATE of the merged trajectory against concatenated ground truth (Sim3); and the proposal outcome table.
- **Ask Anish before** extending to 5+ runs per arm or starting any batch longer than 3 h.

**T4 (offline, no SLAM): proposal recall.**
- For one T3 run per arm, use the ground truth to list true cross-session revisits (position < 0.5 m and orientation < 45°) among keyframes.
- Compute the fraction that DBoW2 proposed (from logs) and the fraction ResNet18 would rank at top-1 (Recall@1) using the logged descriptors.
- This is Gate B: learned proposal recall must clearly exceed DBoW2's for the paper's premise to hold. Report it whichever way it comes out.

## Report: `results/proposal_v2/REPORT.md`

1. What changed: files, commits, and why.
2. Verification of C1 (do culled keyframes keep their parent?).
3. The proposal outcome tables for T1–T3.
4. The T3 merge results with attribution.
5. T4 recall numbers.
6. Every run listed (tag, arm, outcome, crash, drop %).
7. Plain verdict: does any learned proposal reach and pass verification, and does it cause a merge or loop that DBoW2 did not? Use the evidence labels: confirmed / suggestive / refuted / untested, each with n.

## Rules (same as the diagnosis brief, and still binding)

- **Exact-match edits only.** Never use line-number `sed`. Assert a single occurrence of each anchor.
- **Never overwrite or delete** results or bags. New run tags only.
- **One ROS master at a time.**
- **No `git push`.** Commit locally on `proposal-v2` in both repos.
- **Stop and report** if a build fails, three consecutive runs crash, or the disk drops below 10 GB.
- **Ask before** apt installs, launching Gazebo, or batches over 3 h.
- **Never compare a GPU-node arm only against a plain control.** Always include a load-only arm, because the diagnosis showed the node perturbs ORB-SLAM3 through compute alone.
- Use `rosbag` rate semantics for `replay_bag.sh`. The `evaluation/*_publisher.py` `speed_mult` is inverted: higher means slower.
