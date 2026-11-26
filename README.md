### Zeyad Kandil

**AI & Robotics engineer** — computer vision, robot control, and autonomous systems.

M.Sc. AI & Robotics @ Sapienza University of Rome · B.Sc. Mechatronics Engineering

I build systems that perceive and act: segmentation models that run on real
imagery, controllers that stay safe when the plant misbehaves, and simulators
that make the behaviour visible. Every project below reports a number the repo
can reproduce, including the ones that came out worse than expected.

---

## Selected work

| Project | What it does | Measured result |
|:--|:--|:--|
| **[remote-sensing-segmentation](https://github.com/ZJoker10/remote-sensing-segmentation)** | Building and water segmentation from aerial/satellite imagery, with a local upload app and shadow-derived building heights | **0.884 test IoU** buildings (WHU), **0.706 IoU** water (LoveDA) |
| **[satellite-building-segmentation](https://github.com/ZJoker10/satellite-building-segmentation)** | SatMAE++ ViT-L encoder with a SwinUNet decoder, SAM pseudo-labels and GNN topology refinement | **0.8083 test IoU** (WHU); unfreezing the encoder bought **+0.25 IoU** |
| **[learned-tracking](https://github.com/ZJoker10/learned-tracking)** | Benchmark of analytic motion profiles against PD, computed-torque and LQR control on a MuJoCo two-link arm | Compared under payload, friction and latency mismatch |
| **[trajectory-control-ros2](https://github.com/ZJoker10/trajectory-control-ros2)** | Five trajectory planners for ROS 2 Jazzy — trapezoidal, cubic, quintic, S-curve and multi-segment — as a composable node | Unit + integration tests, Google Benchmark timings, CI |
| **[rehab-exoskeleton](https://github.com/ZJoker10/rehab-exoskeleton)** | Safety-first control for a DIY upper-limb rehab exoskeleton built from repurposed car window motors | 1 kHz deterministic loop, impedance/admittance control, E-stop, watchdog, thermal limits |
| **[distilml](https://github.com/ZJoker10/distilml)** | Train, compare and explain classical ML models — written from scratch in NumPy | No sklearn in the implementation path |

## Also here

- **[ik-arm-inverse-kinematics-ros2-node](https://github.com/ZJoker10/ik-arm-inverse-kinematics-ros2-node)** — 6-DOF inverse kinematics via an SVD-based damped pseudo-inverse, as a ROS 2 action server.
- **[failure-mode-atlas](https://github.com/ZJoker10/failure-mode-atlas)** — a grounded-evidence pipeline that maps what a course's exams are built to catch, and refuses any claim it cannot cite to a page. Team entry for BESTech Student Tech Clash 2026.
- **[vark-check](https://github.com/ZJoker10/vark-check)** — a study agent that *tests* a learner's preferences instead of assuming them.
- **[interactive-space-exploration](https://github.com/ZJoker10/interactive-space-exploration)** — WebGL/Three.js orbital system with an articulated deployable satellite.
- **[Drone_Lab_V2](https://github.com/ZJoker10/Drone_Lab_V2)** — a procedural cyberpunk drone lab: no imported 3D assets, everything generated in code.

---

## Toolbox

`Python` · `C++` · `PyTorch` · `ROS 2` · `OpenCV` · `NumPy` · `Go` · `JavaScript` · `Three.js` · `GLSL` · `Docker` · `Linux`

---

## Contact

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Zeyad_Kandil-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/zeyadkandil/)
[![Email](https://img.shields.io/badge/Email-Zeyadwael464@gmail.com-EA4335?style=flat-square&logo=gmail&logoColor=white)](mailto:Zeyadwael464@gmail.com)

<sub>Most repos here document what I measured and what failed, not just what worked. If a number looks optimistic, the evaluation script is in the repo — run it.</sub>
