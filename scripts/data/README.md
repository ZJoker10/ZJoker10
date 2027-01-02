# Generator source data

`whu_tile.jpg` and `whu_overlay.jpg` are 256x256 crops of real phase-1 output
panels from the `remote-sensing-segmentation` project's
`docs/building_example.png` (WHU test tile, 0.30 m/px):

- `whu_tile.jpg`: top-left input RGB panel, crop (12, 12, 524, 524) in the
  1060x1148 figure.
- `whu_overlay.jpg`: bottom-right overlay panel, crop (536, 580, 1048, 1092).

They are committed only as inputs for `scripts/gen_seg_reveal.py` and
`scripts/gen_profile_loop.py`; both generators need no network access and no
source-repo checkout for scene 1.

`ik_trajectory.json` holds 72 pose solutions from the real `ik_arm`
`RobotModel::solveIK` solver for the end-effector path
`x = 0.14 + 0.42t`, `y = 0.06 sin(2πt)`, `z = 0.34 + 0.34 sin(πt)` with identity
orientation. The probe uses fixed seed configurations with solver internal
random retries disabled (`max_retries=0`), so the file is deterministic:
72/72 poses converge, max position error `9.99716e-7 m`, max orientation error
`4.24609e-5 rad`. `scripts/gen_profile_loop.py` maps the joint vectors onto the
`ik_sim` MuJoCo `puma560.xml` model (joint axes 2, 3 and 5 carry the opposite
sign relative to the DH convention) and renders the trajectory.

`fleetops_trace.json` is an illustrative 84-point synthetic wear sweep scored
by the real `fleetops-inference` ONNX anomaly model (`artifacts/metadata.json`
threshold `0.10`): max anomaly score `0.9964087`, 11/84 points above
threshold. It does not replace the committed benchmark result of 99.57%
anomaly F1 on the deterministic 1,200-sample synthetic test split. Both scene
3 (scripted AirSculpt stroke, no webcam or hand data) and scene 4 (this
illustrative trace) are labelled on screen.
