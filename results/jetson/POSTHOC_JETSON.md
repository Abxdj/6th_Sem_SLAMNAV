# POST HOC: merged-map alignment of the J7 merges (not pre-registered)

**Status:** everything here is **post hoc**, asked for by the owner in `ROBOT_BRIEF.md` (R0) on 2026-12-02, after the J7 results (`f6c27f4`).
- It changes nothing in `REPORT_JETSON.md`. **The pre-registered verdict stands:** the J7 r1 merge is **outside** the 2 m / 45° criterion (2.30 m / 2.6°).
- It reads only the committed J7 run dirs. Nothing was re-run. No p-values.

**Method: the POSTHOC_E one, unchanged.**
- Script: `tools/jetson/posthoc_jetson.py`, a thin wrapper over the **frozen** `tools/proposal_v2/posthoc_e.py` (md5 `11cf838c…`, checked at run time). It calls that module's own `diff`, `assoc`, `own_fit` and `merge_profile` exactly as `posthoc_e.main()` does. `main()` itself hardcodes the Part E run dirs, so it is not called.
- Output: `results/jetson/posthoc_jetson.json`.
- **s1-anchored error:** one Sim3 fitted to the session-1 KFs of the final spanning map and applied to all KFs; session-2 error in windows relative to the merge KF.
- **Own-fit:** separate Sim3 fits to session-2 KFs before and after the merge (shape error and scale of each segment).
- **Caveat (as in POSTHOC_E):** only the final trajectory is saved, so all of this is measured in the post-merge, post-optimisation map. There is no snapshot of the map just after the merge.
- **Unmerged baseline:** POSTHOC_E defines it as the own-fit RMSE of the session-2 segment after a nominal 31.5 s. That computation was never committed as code, so the wrapper reproduces it.

**Reproduction checks against POSTHOC_E (Part E, MH0205), before use**

| check | POSTHOC_E | this wrapper |
|---|---|---|
| MH0205 r1: merge 1.77 m / 2.2°, at 31.5 s | s2 before 0.086, 0–5 s 0.032, 5–20 s 0.090, 20 s→end 0.177; own-fit 0.015 / 0.057; scale 1.409 → 1.415 | **identical** (0.0864, 0.0319, 0.0899, 0.1768; 0.0145 / 0.0569; 1.409 → 1.415) |
| MH0205 unmerged sessions, own-fit after 31.5 s | 20 runs, median 0.054, max 0.118 | **identical** (20, 0.054, 0.118) |

## J7 merges: error at the merge vs drift later

Error columns are RMSE in m after the Sim3 to GT. The Jetson maps have a different arbitrary monocular scale (about 6) from the laptop ones (about 1.4); errors in metres are comparable, scales are not.

| run | merge source | merge KF pair, dist m / angle ° (pre-registered check) | merge at s into s2 | s1-anchored error: s2 before merge | **0–5 s after** | 5–20 s after | 20 s → end | max in s2 | own-fit pre / **post** merge | own-fit scale pre → post |
|---|---|---|---|---|---|---|---|---|---|---|
| **XJ r1** | ext (ours) | **2.30 / 2.6 (outside 2 m)** | 31.1 | 0.207 | **0.037** | 0.094 | 0.245 | 0.443 | 0.047 / **0.073** | 5.992 → 6.202 |
| XJ r2 | dbow2 | 1.70 / 2.5 (within) | 31.7 | 0.052 | **0.031** | 0.081 | 0.147 | 0.279 | 0.013 / **0.057** | 6.163 → 6.109 |
| XJ r3 | ext (ours) | 1.98 / 5.4 (within) | 31.4 | 0.163 | **0.044** | 0.187 | **0.423** | 0.740 | 0.032 / **0.072** | 6.265 → 6.280 |

**s1-anchored error over time, 10 s bins relative to the merge (m)**

| run | −30 | −20 | −10 | 0 | +10 | +20 | +30 | +40 | +50 | +60 | +70 | +80 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XJ r1 | 0.29 | 0.28 | 0.14 | 0.05 | 0.10 | 0.27 | 0.37 | 0.23 | 0.08 | 0.10 | 0.22 | 0.27 |
| XJ r2 | 0.06 | 0.05 | 0.05 | 0.06 | 0.08 | 0.18 | 0.17 | 0.15 | 0.08 | 0.05 | 0.08 | 0.04 |
| XJ r3 | 0.22 | 0.22 | 0.13 | 0.09 | 0.20 | 0.48 | 0.65 | 0.43 | 0.14 | 0.12 | 0.24 | 0.21 |

**Unmerged session 2 on the Jetson** (J7 control, own-fit after 31.5 s): r1 0.062, r2 0.058, r3 0.056. Part E MH0205: median 0.054, max 0.118.

**Reference ranges from POSTHOC_E (Part E, laptop)**
- 0–5 s after the merge, all 15 merges: 0.027–0.044 m.
- Post-merge own-fit: good runs 0.052–0.094; degraded runs 0.20–0.56.
- 20 s → end: good MH0205 runs 0.125–0.296; degraded MH0205 r2 0.842.
- Peak of the 10 s curve: good runs 0.16–0.43; degraded 0.84–1.45.

## Reading (post hoc, descriptive, n = 3)
1. **The r1 merge placed session 2 correctly.**
   - Its error in the first 5 s after the merge is **0.037 m**, inside the 0.027–0.044 m of all 15 Part E merges and between the two within-criterion Jetson merges (0.031, 0.044).
   - Its post-merge own-fit (0.073 m) is in the Part E "good" range (0.052–0.094), and its later hump (peak 0.37 m at +30 s) is within the good runs' 0.16–0.43 m.
   - So the 2.30 m is **the distance between the two matched cameras**, which viewed the same place 2.3 m apart at nearly the same heading (2.6°). It is not an alignment error of the merged map. The pre-registered criterion measures that camera distance, so the verdict (outside) stands. This reading only says what the outside-criterion merge did to the map.
2. **All three merges were accurate at the merge** (0.031–0.044 m in 0–5 s), as in Part E. Error grows later and partly recovers by +50 s, the same hump shape as POSTHOC_E (the second revisit region).
3. **r3 drifted more after its merge than r1 and r2**, although r3's merge was within the criterion:
   - 20 s → end 0.423 m, peak 0.65 m at +30 s. That is above every Part E "good" MH0205 run (≤ 0.296 / ≤ 0.43), but below the degraded MH0205 r2 (0.842 / 1.45).
   - Its post-merge own-fit (0.072 m) is still in the good range, so the segment's shape stayed good while its placement in the session-1 frame drifted. This matches r3's highest spanning-map ATE in J7 (0.119 m).
4. **Scale:** pre → post changes are +3.5 % (r1), −0.9 % (r2) and +0.2 % (r3), within POSTHOC_E's −3.1 % to +6.4 %.
5. **Unmerged Jetson sessions** (0.056–0.062 m) match Part E's (median 0.054). Every post-merge own-fit (0.057–0.073 m) is within the range of unmerged sessions on the laptop (max 0.118 m).

## Citation
**Jetson-ORB-SLAM3:** Roy, Yadav, Jain, arXiv:2608.17874, August 2026. **Verified** (owner, `ROBOT_BRIEF.md`, 2026-12-02). This replaces the "cited as given, not independently verified" note in the "Related work" paragraph of `REPORT_JETSON.md`; that report is otherwise unchanged.
