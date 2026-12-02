# R1 dry run (board 2, 2026-12-02, robot standing still; pair name `dry`)

Bags on the laptop at `~/robot_bags/dry_s1`, `dry_s2` (265 / 264 MB, not in git). Metadata: `dry_s1_meta.txt`, `dry_s2_meta.txt`.

## Session 1 (mapping), 30 s
| topic | rate (`ros2 topic hz`, 6 s) | count in bag (29.5 s) |
|---|---|---|
| `/oak/left/image_raw` | 29.5 Hz | 883 (≈ 30 Hz) |
| `/oak/left/camera_info` | ≈ 30 Hz | 884 |
| `/scan` | 10.0 Hz | 286 |
| `/odom` | 40.7 Hz | 1177 |
| `/odometry/filtered` | 17.6 Hz | 585 (≈ 20 Hz; EKF configured for 50 Hz: robot stack, not used for the reference) |
| `/tf` | 110 Hz | 3186 |
| `/tf_static` | — | 3 |
| `/map`, `/map_metadata` | 1 Hz | 31 each |
| `/pose` | — | **0**: advertised by slam_toolbox, but published only when it processes a scan, i.e. after motion |

- **TF:** `map → laser` exists: (0.125, 0, 0.37) m = `base_link` +0.15 m, `laser` +0.125 m x / +0.22 m z (robot URDF).
- `save_map.sh dry` → `serialize_map` result 0: `maps/dry_s1.posegraph` (6.9 MB), `.data`.

## Session 2 (localization on dry_s1), 30 s
- **A start pose is required** (`localization_start_pose_errors.txt`):
  - with only `mode` + `map_file_name`: `Map starting pose not specified. Set either map_start_pose or map_start_at_dock.`;
  - with `map_start_at_dock: true`: `Starting localization at first node (dock) is correctly not supported.`
- **Working config:** `map_start_pose: [0.0, 0.0, 0.0]`, session 1's start pose (the map origin is where mapping started). Diff vs the robot's config: `dry_s2_loc_config.diff` (mode, `map_file_name`, `map_start_pose`). This is the amendment in PLAN_ROBOT §11.
- Session 1's map loaded (`/map` 206 × 147 cells at 0.05 m); `map → laser` at (0.125, 0, 0.37).
- Rates: image 30.0 Hz, `/scan` 9.97, `/odom` 39.9, `/odometry/filtered` 20.0, `/map` 1.0, `/tf` 76.
- `/pose`: 0 messages (no motion).

## LiDAR reference noise: NOT estimable from this dry run
- `map → laser` sampled at 20 Hz for 30 s in each session (`dry_s*_tf_noise.txt`): std 0.0 mm, yaw 0.000°.
- This is **uninformative, not a noise estimate.** With the robot still, odometry doesn't change and slam_toolbox processes no new scans (`minimum_travel_distance: 0.1`, `minimum_travel_heading: 0.1`), so the transform is exactly constant.
- **A motion test is needed** (PLAN_ROBOT §11).

## Camera image: LOOKS WRONG, stop and report
- `dry_s1_frame.png`: 640×480 mono8, mean 139. It shows no sharp edges at all: washed-out bright blobs at the top, a smooth grey gradient, heavy speckle noise.
- This is not what a working OV7251 sees indoors. It suggests something diffuse in front of the lens (a protective film or cap, a smudge) or a surface very close to the camera.
- The stream itself is fine (rate, size, timestamps). The optical path needs checking before any recording.

## Camera image after the lens check (2026-12-02)
`lens2_frame.png` (after Anish checked the lens): sharp, well exposed, mean 135. It shows a meeting room (whiteboard, TV, table with wood grain, chair) with crisp, straight edges. **The optical problem is resolved.** Note for route choice: much of this view is blank wall and whiteboard, so textured areas are preferred (protocol §8).
