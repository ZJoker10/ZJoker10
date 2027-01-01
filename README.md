<p align="center">
  <img src="assets/hero-arm.svg" alt="Animated 2-link robot arm solving inverse kinematics to trace the letters ZK in its workspace, with a fading end-effector trail" width="860" />
</p>

<h1 align="center">Zeyad Kandil</h1>

<!-- TODO: add expected graduation date -->
<p align="center">
  AI &amp; Robotics Engineer · M.Sc. candidate at Sapienza · Rome, Italy
</p>

<p align="center">
  <a href="#whoami">Whoami</a> &nbsp;·&nbsp;
  <a href="#featured-visuals">Featured visuals</a> &nbsp;·&nbsp;
  <a href="#contribution-skyline">Contribution skyline</a> &nbsp;·&nbsp;
  <a href="#featured-builds">Featured builds</a> &nbsp;·&nbsp;
  <a href="#more-builds">More builds</a> &nbsp;·&nbsp;
  <a href="#live-from-github">Live from GitHub</a> &nbsp;·&nbsp;
  <a href="#stack">Stack</a> &nbsp;·&nbsp;
  <a href="#connect">Connect</a>
</p>

---

## Whoami

```python
class ZeyadKandil:
    def __init__(self):
        self.name = "Zeyad Kandil"
        self.role = "AI & Robotics Engineer"
        self.location = "Rome, Italy"
        self.education = [
            "M.Sc. AI & Robotics @ Sapienza University of Rome",
            "B.Sc. Mechatronics Engineering",
        ]
        self.code = ["Python", "C++", "Java", "JavaScript", "GLSL"]
        self.stack = ["ROS 2", "MuJoCo", "PyTorch", "OpenCV", "FastAPI", "Docker"]
        self.focus = [
            "Machine Learning for Perception",
            "Inverse Kinematics",
            "Motion Control",
            "Remote Sensing",
        ]
```

I build systems that perceive, reason, and move — and I care that the claims are measured:
IoU on a held-out split, RMSE against a baseline, tests that fail when isolation breaks. Expand
any card below to see what shipped.

---

## Featured visuals

<p align="center">
  <img src="assets/remote-sensing-example.png" alt="Real WHU building segmentation example from remote-sensing-segmentation: aerial input tile, ground-truth mask, predicted probability map and predicted mask overlay" width="860" />
</p>

<p align="center">
  <sub>Committed example figure from <a href="https://github.com/ZJoker10/remote-sensing-segmentation/blob/main/docs/building_example.png"><code>remote-sensing-segmentation/docs/building_example.png</code></a> (input, ground truth, predicted probability, overlay). Not a live demo or a fresh run.</sub>
</p>

<p align="center">
  <img src="assets/ros-graph.svg" alt="ROS 2 Demo Doctor graph: /mujoco_sim_node publishing /joint_states_sim (sensor_msgs/JointState) and /ik_node serving the /compute_ik action (ik_arm/action/ComputeIK), checked read-only by ros2-demo-doctor, with 14 acceptance checks turning green to 14/14 passed" width="860" />
</p>

---

## Contribution skyline

<p align="center">
  <img src="assets/contributions-skyline.svg" alt="Isometric 3D skyline of GitHub contributions over the last 12 months, with bar height and cyan-to-amber color showing daily contribution intensity" width="860" />
</p>

<p align="center">
  <sub>Generated from the GitHub API by <a href="scripts/update_readme.py"><code>scripts/update_readme.py</code></a> and refreshed automatically by
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml">GitHub Actions</a> — no third-party stats service.</sub>
</p>

---

## Featured builds

<details open>
<summary><b>🛰️ Remote Sensing Segmentation: 0.884 IoU on WHU</b></summary>

PyTorch semantic segmentation pipeline with tiled 512 px inference and a local drag-and-drop
upload app. A ResNet34 U-Net reaches **0.8841 test IoU** (0.9385 F1) on WHU buildings; a two-head
model segments buildings and water together at **0.7064 water IoU** on LoveDA. Reports
per-building footprint areas and shadow-based height when a shadow actually exists. Everything
runs locally; no images leave the machine.

`Python` · `PyTorch` · `OpenCV` · WHU · LoveDA

[Repository](https://github.com/ZJoker10/remote-sensing-segmentation)

</details>

<details open>
<summary><b>🦾 ROS 2 Inverse Kinematics Arm: 6-DOF damped least squares + MuJoCo sim</b></summary>

A ROS 2 Jazzy `ik_arm` node for a 6-DOF arm: forward kinematics, numerical Jacobian and
SVD-based damped pseudo-inverse (Levenberg–Marquardt), exposed through `/target_pose`,
`/joint_commands`, `/joint_states`, `/ee_pose` and the `/compute_ik` action. Paired with
[`ik_sim`](https://github.com/ZJoker10/ik_sim), a MuJoCo backend with physics and visualize
modes; one launch file starts the arm and simulator together, and unreachable targets abort
cleanly without moving the arm.

`C++` · `ROS 2 Jazzy` · `MuJoCo` · `Eigen`

[Repository](https://github.com/ZJoker10/ik-arm-inverse-kinematics-ros2-node) · [MuJoCo simulation](https://github.com/ZJoker10/ik_sim)

</details>

<details open>
<summary><b>🩺 ROS 2 Demo Doctor: 14/14 acceptance checks · 47 unit tests</b></summary>

Reads one strict versioned YAML checklist and checks an expected node, a state topic (optionally
requiring fresh samples), and an optional action server, then writes a deterministic scrubbed
receipt in Markdown, JSON, or JUnit XML. Runs inside a loopback-only bubblewrap namespace with a
fail-closed isolation preflight; never publishes, calls services, sends action goals, changes
parameters, or touches processes. Exit codes: `0` pass · `1` unmet checks · `2` invalid/unevaluable.

`Python` · `ROS 2 Jazzy` · `bubblewrap` · 47 unit tests · 14/14 acceptance checks (with MuJoCo)

[Repository](https://github.com/ZJoker10/ros2-demo-doctor) · [v0.2.0 release](https://github.com/ZJoker10/ros2-demo-doctor/releases/tag/v0.2.0) · [Design & threat model](https://github.com/ZJoker10/ros2-demo-doctor/blob/main/docs/DESIGN.md) · [CI](https://github.com/ZJoker10/ros2-demo-doctor/actions/workflows/ci.yml)

</details>

<details open>
<summary><b>🚚 FleetOps: 3-service telemetry stack · 99.57% anomaly F1 (synthetic split)</b></summary>

A three-repository robot-fleet telemetry and operations suite:

- **[fleetops-backend](https://github.com/ZJoker10/fleetops-backend)** — Java 21 + Spring Boot API
  with REST and MQTT telemetry ingestion, alert rules, SSE live events, JWT RBAC, PostgreSQL and
  Prometheus metrics.
- **[fleetops-inference](https://github.com/ZJoker10/fleetops-inference)** — FastAPI + ONNX Runtime
  microservice for anomaly detection and Remaining Useful Life estimation, with scripted
  float32-vs-int8 quantisation benchmarks (99.57% anomaly F1 on a deterministic 1,200-sample
  held-out synthetic test split).
- **[fleetops-infra](https://github.com/ZJoker10/fleetops-infra)** — Docker Compose + Ansible
  stack with a Caddy TLS edge, Prometheus/Grafana/Loki observability, backups and tested restore
  drills.

`Java 21` · `Spring Boot` · `FastAPI` · `ONNX Runtime` · `PostgreSQL` · `MQTT` · `Docker Compose` · `Ansible` · `Prometheus` · `Grafana` · `Loki`

</details>

<details>
<summary><b>🤖 Trajectory Control for ROS 2: 5 motion planners at 100 Hz</b></summary>

C++ / ROS 2 Jazzy package with trapezoidal, cubic, quintic, 7-phase S-curve and multi-segment
planners sharing one base class, published at 100 Hz on `/joint_command` alongside full kinematic
state. Includes gtest unit tests, a live-node integration test, Google Benchmark timings and
GitHub Actions CI.

`C++` · `ROS 2 Jazzy` · `rclcpp` · `ament_cmake`

[Repository](https://github.com/ZJoker10/trajectory-control-ros2)

</details>

<details>
<summary><b>📉 Learned Tracking: 7× RMSE reduction, erased by a 2 kg payload</b></summary>

Benchmarks five analytic motion profiles against PD, computed-torque and time-varying LQR on a
MuJoCo planar two-link arm. With a correct model, computed torque and LQR cut RMSE about 7× versus
PD; a 2 kg unmodelled payload erases that gain (55× worse), and 10 ms of control latency flips the
ranking by about 19×. The failure is measured, not assumed — and that gap is the target for a
learned residual policy.

`C++` · `Python` · `MuJoCo` · `pybind11` · `LQR`

[Repository](https://github.com/ZJoker10/learned-tracking)

</details>

<details>
<summary><b>🦾 RoboRehab Exoskeleton: deterministic 1 kHz safety-first control</b></summary>

Real-time C++ control system for an affordable upper-limb rehabilitation exoskeleton built from
car window motors: deterministic 1 kHz loop, impedance and admittance control, E-stop, watchdog,
joint limits, torque saturation, thermal monitoring, misalignment compensation and async
telemetry. Safety is engineered into the control loop and tests, not just the documentation.

`C++` · Real-time control · Impedance control

[Repository](https://github.com/ZJoker10/rehab-exoskeleton)

</details>

<details>
<summary><b>🧠 Explainable MoE Inverse Kinematics: a negative result in end-effector space</b></summary>

Mixture-of-experts inverse kinematics for the PUMA 560, kept public as a metric-design lesson:
four MLP experts, hard top-1 routing via a straight-through estimator, k-means geometric
initialization and an oracle auxiliary loss. On 2000 fresh held-out targets evaluated with
MuJoCo forward kinematics, the MoE and a single-MLP baseline both reach **0% of targets within
10 mm and 10°** (median position error ≈250 mm), while multi-start damped least squares reaches
**94.75%** — even though DLS has worse joint-angle RMSE (1.74 vs 1.39 rad). The old 1.39 rad
headline was joint-space RMSE on a random split, which ranks the solvers backwards; the gating
heatmaps remain useful as an explainability demo.

`Python` · `PyTorch` · `PUMA 560` · MuJoCo · Interpretability

[Repository](https://github.com/ZJoker10/ik_moe)

</details>

---

## More builds

| Project | What it is | Stack |
|:--------|:-----------|:------|
| **[failure-mode-atlas](https://github.com/ZJoker10/failure-mode-atlas)** | Evidence-linked failure-mode atlas for a university robotics course — every claim cites a document and page; 17 rules, 27 entries, 82 tests, no LLM calls | Python |
| **[distilml](https://github.com/ZJoker10/distilml)** | Train, compare and explain ML models built from scratch in NumPy, with an interactive dashboard | Python · NumPy |
| **[vark-check](https://github.com/ZJoker10/vark-check)** | AI study agent that tests learning preferences instead of assuming them | Python |
| **[Drone_Lab_V2](https://github.com/ZJoker10/Drone_Lab_V2)** | NEXUS-7: a cyberpunk drone lab in Three.js with procedural models, PBR textures and custom shaders | JavaScript · Three.js |
| **[interactive-space-exploration](https://github.com/ZJoker10/interactive-space-exploration)** | WebGL space exploration and satellite deployment lab with a hierarchical orbital system and interactive GUI | JavaScript · Three.js |
| **[satellite-building-segmentation](https://github.com/ZJoker10/satellite-building-segmentation)** | Preserved SatMAE++ ViT-L + SwinUNet WHU notebook experiment; no committed artifact reproduces the earlier full-run score, and it is not comparable to the 0.8841 ResNet34 U-Net run | Jupyter Notebook · PyTorch |
| **[study-copilot](https://github.com/ZJoker10/study-copilot)** | Evidence-gated study assistant (ForgeHacks 2026): cited answers, checked quizzes and grades, adaptive study plan; 101 tests | Python · FastAPI |

---

## Live from GitHub

<p align="center">
  <img src="assets/stats-card.svg" alt="Zeyad's GitHub stats card: public repositories, contributions, active days and top languages by project" width="860" />
</p>

### Recently active repositories

<!-- AUTO:REPOS:START -->
| Repository | What it does | Language | Last push |
| :--- | :--- | :--- | :---: |
| [ZJoker10.github.io](https://github.com/ZJoker10/ZJoker10.github.io) | Interactive 3D portfolio and Fast-view CV for Zeyad Kandil | `TypeScript` | 2026-12-21 |
| [fleetops-inference](https://github.com/ZJoker10/fleetops-inference) | FastAPI + ONNX Runtime microservice for robot telemetry anomaly detection and Remaining Useful Life estimation with quantisation benchmarks. | `Python` | 2026-12-18 |
| [fleetops-infra](https://github.com/ZJoker10/fleetops-infra) | Production-style Docker Compose + Ansible infrastructure for FleetOps: Caddy TLS edge, Prometheus/Grafana/Loki observability, backups and tested restore drills. | `Shell` | 2026-12-18 |
| [fleetops-backend](https://github.com/ZJoker10/fleetops-backend) | Java 21 + Spring Boot fleet telemetry, alerting and live SSE API with JWT RBAC, PostgreSQL, MQTT and Prometheus. | `Java` | 2026-12-18 |
| [ros2-demo-doctor](https://github.com/ZJoker10/ros2-demo-doctor) | Bounded read-only checklist checker for ROS 2 graphs with scrubbed receipts | `Python` | 2026-12-18 |
| [remote-sensing-segmentation](https://github.com/ZJoker10/remote-sensing-segmentation) | Building and water segmentation on aerial/satellite imagery — 0.884 test IoU (WHU), 0.706 water IoU (LoveDA), tiled inference, shadow-based building height, and a local upload app | `Python` | 2026-12-18 |
<!-- AUTO:REPOS:END -->

### Recent public activity

<!-- AUTO:ACTIVITY:START -->
- **2026-12-20** · Pushed to [ZJoker10.github.io](https://github.com/ZJoker10/ZJoker10.github.io)
- **2026-12-19** · Created branch `main` in [ZJoker10.github.io](https://github.com/ZJoker10/ZJoker10.github.io)
- **2026-12-18** · Pushed to [fleetops-infra](https://github.com/ZJoker10/fleetops-infra)
- **2026-12-18** · Pushed to [ros2-demo-doctor](https://github.com/ZJoker10/ros2-demo-doctor)
- **2026-12-18** · Pushed to [fleetops-backend](https://github.com/ZJoker10/fleetops-backend)
<!-- AUTO:ACTIVITY:END -->

<p align="center">
  <sub>Auto-refreshed daily and on workflow changes by
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml">GitHub Actions</a>.
  <a href="https://github.com/ZJoker10?tab=repositories">See all repositories →</a></sub>
  <br/>
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml"><img src="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml/badge.svg" alt="Update profile README workflow status" /></a>
</p>

---

## Stack

- **Languages:** Python · C++ · Java · JavaScript · GLSL
- **Robotics & simulation:** ROS 2 Jazzy · MuJoCo · OpenCV · NumPy
- **ML & serving:** PyTorch · FastAPI · ONNX Runtime
- **Embedded & real-time:** C++ real-time control (RoboRehab, 1 kHz loop)
- **Infrastructure:** Docker Compose · Ansible · PostgreSQL · MQTT · Caddy · Prometheus · Grafana · Loki · GitHub Actions

---

<p align="center">
  <img src="assets/today.svg" alt="Today's Lissajous glyph, last-7-day contribution counts and derived parameters, labeled with the current frame date" width="860" />
</p>

<p align="center">
  <sub>Every visual is generated deterministically by committed Python scripts. No third-party stats service.</sub>
</p>

---

## Connect

<p align="center">
  <a href="https://www.linkedin.com/in/zeyadkandil/">LinkedIn</a> &nbsp;·&nbsp;
  <a href="https://github.com/ZJoker10">GitHub</a> &nbsp;·&nbsp;
  <a href="https://zjoker10.github.io">Portfolio</a> &nbsp;·&nbsp;
  <a href="https://zjoker10.github.io/cv/">CV — Fast view</a> &nbsp;·&nbsp;
  <a href="mailto:zeyadwael464@gmail.com">zeyadwael464@gmail.com</a>
</p>
