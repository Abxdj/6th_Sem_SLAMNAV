# LiDAR reference noise test (PLAN_ROBOT §11.2), 2026-12-02: STOPPED, reference broken by the robot's odometry

**Setup:** pair `noise`, session 1 (slam_toolbox mapping, config identical to the robot's), ref bag `~/robot_bags/noise_s1_ref` (laptop; 1823 s, 18,242 scans), marks in `noise_marks.csv`. Mark: a floor tile corner, with the robot's front-left corner on it and its left side along the grout line.

| sample | map → laser x, y (m) | yaw (°) | vs start |
|---|---|---|---|
| map_start | 0.1250, 0.0000 | 0.00 | — |
| map_ret1 | 0.0933, 0.0129 | 5.19 | 34.2 mm, 5.2° |
| map_ret2 | −2.3253, −1.1226 | −34.90 | **2695 mm, 34.9°** |

**Not a noise estimate.** After loop 2 the robot was physically back on the mark (Anish), but the reference was 2.7 m and 35° off.

## Cause, from the bag (`tools/jetson/noise_bag_analysis.py`, `noise_paths.png`)
- **`/bno055/imu` has no publisher.** The robot EKF (`arjuna_odometry/config/ekf.yaml`) fuses `/odom` with `/bno055/imu`, but no node in `slam_mapping.launch.py` (or anywhere in `~/arjuna_ws`) publishes it. So heading comes from the wheels alone.
- **The wheel odometry `/odom` is corrupted during motion:**
  - |v| up to 10.5 m/s;
  - |ω| p95 1564–1864 °/s, max 3012 °/s;
  - the odom yaw swings across ±180° in every driving burst (about 1050–1100 s and 1330–1430 s after map_start) and settles when the robot stops.
  - These values are physically impossible for this robot at walking pace: encoder or odometry glitches, not drift.
- **slam_toolbox** is seeded by this odometry with a ±0.25 m correlation window (`correlation_search_space_dimension: 0.5`). It cannot absorb the jumps: its `map → odom` correction stepped by up to 1.79 m / 21° at once, and its path is jagged.
- After two loops, odometry said 4.4 m and −30° from the start; slam_toolbox's result was 2.6 m and −35° off.
- The odometry comes from `arjuna_odometry/odometry_node` (ticks on `/FL_ticks`, `/FR_ticks` from `motor_driver` over I2C). **Fixing it means editing `~/arjuna_ws`: stop-and-report per the brief.**

**Owner note (2026-12-02):** Anish lifted and carried the robot partway through a loop earlier in this test. That contaminates loops 1–2 (wheel odometry and slam_toolbox both assume ground contact). It does not explain the physically impossible velocity and turn-rate spikes, which are diagnosed separately (`ODOM_DIAG.md`).
