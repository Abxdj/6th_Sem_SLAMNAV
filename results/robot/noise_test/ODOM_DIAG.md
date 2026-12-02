# Odometry diagnostic (2026-12-02, 11:43–11:45; bag `~/robot_bags/diag_odom` on the laptop, 150 s)

**Procedure:** robot stack running (our launch, mapping mode). Recorded `/FL_ticks`, `/FR_ticks`, `/BL_ticks`, `/BR_ticks` (20 Hz), motor currents, `/odom`, `/odometry/filtered`, `/cmd_vel`, `/scan` and `/tf` while Anish drove about 1 m straight, slowly, then turned about 90° left in place, slowly. `/cmd_vel` was 13 discrete teleop commands (0.3 m/s × 7, then 0.59 rad/s × 6), so motion came in bursts (driver `cmd_timeout` 0.5 s).
**Tools:** `tools/jetson/odom_diag.py`, `tools/jetson/ekf_check.py`. Plot: `odom_diag.png`.

## Raw ticks: clean
| wheel | net ticks | metres (r 0.0625 m, 740 ticks/rev) | max |Δ| per 50 ms | |Δ| > 100 | sign changes |
|---|---|---|---|---|---|
| FL | 1404 | 0.745 | 34 | 0 | 1 (straight, then turn) |
| FR | 3497 | 1.856 | 34 | 0 | 0 |
| BL | 1479 | 0.785 | 34 | 0 | 1 |
| BR | 3198 | 1.697 | 35 | 0 | 0 |

No jumps, no wrap-around, and steps within the physical limit (≈ 47 per 50 ms at 0.5 m/s). **The encoder readings over I2C are fine.** No kernel I2C or USB errors during the test or the noise test (the only earlier event: the LiDAR port "disabled by hub (EMI?)" at 10:58:04, before the noise test).

## Wheel odometry `/odom` (`arjuna_odometry/odometry_node`)
- **Pose matches the ticks:**
  - FL/FR with the differential-drive formula (track 0.4 m) give 1.300 m forward and **159.1°**;
  - `/odom` net change is 1.277 m and **159.1°**, against the **~90° actually turned**.
  - This is a **systematic over-count of rotation**: skid-steer wheel slip makes the effective track wider than 0.4 m. The exact factor will be fixed once the actual angle is measured.
- **The pose zig-zags:**
  - yaw "travelled" is 463° for a net 159°, and the largest single step is 3.2°;
  - `/odom` publishes at about 38.5 Hz, roughly twice the 20 Hz tick rate.
  - **Inferred, not read in their code:** the node probably updates once per wheel-topic message, so the pose moves with one side's ticks and then corrects with the other's.
- **The twist field is unusable:** |v| up to 6.24 m/s and |ω| up to 1788 °/s, with 156 samples above 180 °/s. These are velocities computed over those half-updates, not physical motion. (Correction to NOISE_TEST.md: its "physically impossible" velocities are this artefact; the encoders themselves are fine.)

## EKF `/odometry/filtered` (`robot_localization`, `ekf.yaml`) makes it worse
- The EKF fuses `/odom` x, y, yaw, **vx and vyaw** (`odom0_config`), and nothing else: **`/bno055/imu` has no publisher.**
- The vyaw spikes kick its heading:

| bag | stream | net yaw | total yaw travelled | max step | steps > 5° | max |yaw rate| |
|---|---|---|---|---|---|---|
| diag | `/odom` | 159.1° | 463° | 3.2° | 0 | 1788 °/s |
| diag | EKF | 159.1° | 660° | **7.9°** | 12 | 616 °/s |
| noise test | `/odom` | −30.1° | 3315° | 3.4° | 0 | 3012 °/s |
| noise test | EKF | −30.1° | 4255° | **14.7°** | **122** | 1012 °/s |

- The EKF output is the `odom → base_footprint` TF slam_toolbox uses as its scan-matching seed (±0.25 m window). Heading jumps of up to 15° between 20 Hz samples, plus a rotation over-count of roughly 1.8×, are what corrupted the noise-test reference.
- The −30° net heading after physically returning aligned to the mark is the over-count plus the carrying (NOISE_TEST.md note).

## IMU and CH340 (read-only)
- **No BNO055 driver** is installed (`ros2 pkg list`: only `imu_filter_madgwick`, `rviz_imu_plugin`; no BNO055 Python library).
- **No BNO055 config** anywhere in `~/arjuna_ws`: no serial port, no I2C address (0x28/0x29), no `ttyCH*`. Its only trace is the EKF topic name `/bno055/imu`.
- **CH340 (`1a86:7523`):**
  - It reports only "USB Serial" (no manufacturer or serial number), and no kernel driver is bound (no `ch341`, no tty).
  - `85-brltty.rules` gives it to brltty's Baum driver. brltty (root, PID 482) held it and logged every byte until **10:54:30**, when that process ended; the flood has stopped.
  - **What it was sending:** an unsolicited stream of short repeating groups with a newline (`0A`) about every 11 bytes, e.g. `E7 A9 42 EC … E7 94 42 EC 0A`. That looks like **a microcontroller printing text lines, read at the wrong baud rate.**
  - **It is not a BNO055 in UART mode**, which only answers requests. It might be a board reading an IMU and printing; this is unconfirmed, and reading it needs the `ch341` driver bound at the right baud rate (sudo).
