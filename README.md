```
 ______ _______   _____ ______   _   __  ___   _   _______ _____ _     
|___  /|  ___\ \ / / _ \|  _  \ | | / / / _ \ | \ | |  _  \_   _| |    
   / / | |__  \ V / /_\ \ | | | | |/ / / /_\ \|  \| | | | | | | | |    
  / /  |  __|  \ /|  _  | | | | |    \ |  _  || . ` | | | | | | | |    
./ /___| |___  | || | | | |/ /  | |\  \| | | || |\  | |/ / _| |_| |____
\_____/\____/  \_/\_| |_/___/   \_| \_/\_| |_/\_| \_/___/  \___/\_____/
```

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=500&size=22&duration=3000&pause=500&color=00F7FF&center=true&vCenter=true&width=640&lines=AI+%26+Robotics+Engineer;ROS+2+%C2%B7+MuJoCo+%C2%B7+PyTorch;Mechatronics+%7C+Perception+%7C+Control;Building+things+that+move+and+think" alt="Typing SVG" />
</p>

<p align="center">
  <a href="#whoami">Whoami</a> &nbsp;·&nbsp;
  <a href="#live-stats">Live stats</a> &nbsp;·&nbsp;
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
        self.code = ["Python", "C++", "Go", "JavaScript", "GLSL"]
        self.stack = ["ROS 2", "MuJoCo", "PyTorch", "OpenCV", "Three.js", "Docker"]
        self.focus = [
            "Machine Learning for Perception",
            "Inverse Kinematics",
            "Motion Control",
            "Remote Sensing",
        ]
        self.mood = "Building things that move and think 🤖"

    def whoami(self) -> str:
        return f"{self.name} — {self.role} · {self.location}"
```

I build systems that perceive, reason, and move — and I care that the claims are measured:
IoU on a held-out split, RMSE against a baseline, tests that fail when isolation breaks. Expand
any card below to see what shipped.

---

## Live stats

<p align="center">
  <img src="assets/stats-card.svg" alt="Zeyad's GitHub stats card: public repositories, contributions, active days and top languages by project" width="860" />
</p>

<p align="center">
  <img src="assets/contributions.svg" alt="GitHub contribution calendar for the last 12 months" width="856" />
</p>

<p align="center">
  <sub>Generated from the GitHub API by <a href="scripts/update_readme.py"><code>scripts/update_readme.py</code></a> and refreshed automatically by
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml">GitHub Actions</a> — no third-party stats service.</sub>
</p>

<p align="center">
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml">
    <img src="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml/badge.svg" alt="Update profile README workflow status" />
  </a>
</p>

---

## Featured builds

<details>
<summary><b>🩺 ROS 2 Demo Doctor</b> — bounded, read-only preflight for ROS 2 graphs</summary>

Reads one strict versioned YAML checklist and checks an expected node, a state topic (optionally
requiring fresh samples), and an optional action server, then writes a deterministic scrubbed
receipt in Markdown, JSON, or JUnit XML. Runs inside a loopback-only bubblewrap namespace with a
fail-closed isolation preflight; never publishes, calls services, sends action goals, changes
parameters, or touches processes. Exit codes: `0` pass · `1` unmet checks · `2` invalid/unevaluable.

`Python` · `ROS 2 Jazzy` · `bubblewrap` · 47 unit tests · 14/14 acceptance checks (with MuJoCo)

[Repository](https://github.com/ZJoker10/ros2-demo-doctor) · [v0.2.0 release](https://github.com/ZJoker10/ros2-demo-doctor/releases/tag/v0.2.0) · [Design & threat model](https://github.com/ZJoker10/ros2-demo-doctor/blob/main/docs/DESIGN.md)

[![CI](https://github.com/ZJoker10/ros2-demo-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/ZJoker10/ros2-demo-doctor/actions/workflows/ci.yml)

</details>

<details>
<summary><b>🛰️ Remote Sensing Segmentation</b> — buildings and water from aerial imagery, locally</summary>

PyTorch semantic segmentation pipeline with tiled 512 px inference and a local drag-and-drop
upload app. A ResNet34 U-Net reaches **0.8841 test IoU** (0.9385 F1) on WHU buildings; a two-head
model segments buildings and water together at **0.7064 water IoU** on LoveDA. Reports
per-building footprint areas and shadow-based height when a shadow actually exists. Everything
runs locally; no images leave the machine.

`Python` · `PyTorch` · `OpenCV` · WHU · LoveDA

[Repository](https://github.com/ZJoker10/remote-sensing-segmentation)

</details>

<details>
<summary><b>🌍 Satellite Building Segmentation</b> — SatMAE++ ViT-L + SwinUNet, 0.8083 test IoU</summary>

Hybrid SatMAE++ ViT-L encoder and SwinUNet decoder for building footprint extraction, with SAM
pseudo-labels and optional GNN topology refinement. **0.8083 test IoU on WHU** with a multi-scale
decoder that upsamples from 16×16 back to 256×256 with encoder skip connections.

`Jupyter Notebook` · `PyTorch` · `SatMAE++` · `SwinUNet`

[Repository](https://github.com/ZJoker10/satellite-building-segmentation)

</details>

<details>
<summary><b>🤖 Trajectory Control for ROS 2</b> — five motion planners in one composable node</summary>

C++ / ROS 2 Jazzy package with trapezoidal, cubic, quintic, 7-phase S-curve and multi-segment
planners sharing one base class, published at 100 Hz on `/joint_command` alongside full kinematic
state. Includes gtest unit tests, a live-node integration test, Google Benchmark timings and
GitHub Actions CI.

`C++` · `ROS 2 Jazzy` · `rclcpp` · `ament_cmake`

[Repository](https://github.com/ZJoker10/trajectory-control-ros2)

</details>

<details>
<summary><b>📉 Learned Tracking</b> — when classical control fails confidently</summary>

Benchmarks five analytic motion profiles against PD, computed-torque and time-varying LQR on a
MuJoCo planar two-link arm. With a correct model, computed torque and LQR cut RMSE about 7× versus
PD; a 2 kg unmodelled payload erases that gain (55× worse), and 10 ms of control latency flips the
ranking by about 19×. The failure is measured, not assumed — and that gap is the target for a
learned residual policy.

`C++` · `Python` · `MuJoCo` · `pybind11` · `LQR`

[Repository](https://github.com/ZJoker10/learned-tracking)

</details>

<details>
<summary><b>🦾 RoboRehab Exoskeleton</b> — safety-first 1 kHz control from repurposed window motors</summary>

Real-time C++ control system for an affordable upper-limb rehabilitation exoskeleton built from
car window motors: deterministic 1 kHz loop, impedance and admittance control, E-stop, watchdog,
joint limits, torque saturation, thermal monitoring, misalignment compensation and async
telemetry. Safety is engineered into the control loop and tests, not just the documentation.

`C++` · Real-time control · Impedance control

[Repository](https://github.com/ZJoker10/rehab-exoskeleton)

</details>

<details>
<summary><b>🧠 Explainable MoE Inverse Kinematics</b> — 1.39 rad RMSE with interpretable routing</summary>

Mixture-of-experts inverse kinematics for the PUMA 560: four MLP experts, hard top-1 routing via
a straight-through estimator, k-means geometric initialization and an oracle auxiliary loss. It
matches the single-MLP baseline (**1.39 vs 1.40 rad RMSE**) while exposing gating heatmaps, and
ships an interactive portfolio with a 2D gating slice viewer.

`Python` · `PyTorch` · PUMA 560 · Interpretability

[Repository](https://github.com/ZJoker10/ik_moe)

</details>

---

## More builds

| Project | What it is | Stack |
|:--------|:-----------|:------|
| **[ik-arm-inverse-kinematics-ros2-node](https://github.com/ZJoker10/ik-arm-inverse-kinematics-ros2-node)** | ROS 2 node for 6-DOF arm IK: forward kinematics, numerical Jacobian, SVD-based damped pseudo-inverse (Levenberg–Marquardt), action interface and tests | C++ · ROS 2 |
| **[ik_sim](https://github.com/ZJoker10/ik_sim)** | MuJoCo arm simulator companion for the IK node | Python · MuJoCo |
| **[failure-mode-atlas](https://github.com/ZJoker10/failure-mode-atlas)** | Evidence-linked failure-mode atlas for a university robotics course — every claim cites a document and page; 17 rules, 27 entries, 82 tests, no LLM calls | Python |
| **[distilml](https://github.com/ZJoker10/distilml)** | Train, compare and explain ML models built from scratch in NumPy, with an interactive dashboard | Python · NumPy |
| **[vark-check](https://github.com/ZJoker10/vark-check)** | AI study agent that tests learning preferences instead of assuming them | Python |
| **[Drone_Lab_V2](https://github.com/ZJoker10/Drone_Lab_V2)** | NEXUS-7: a cyberpunk drone lab in Three.js with procedural models, PBR textures and custom shaders | JavaScript · Three.js |
| **[interactive-space-exploration](https://github.com/ZJoker10/interactive-space-exploration)** | WebGL space exploration and satellite deployment lab with a hierarchical orbital system and interactive GUI | JavaScript · Three.js |

---

## Live from GitHub

### Recently active repositories

<!-- AUTO:REPOS:START -->
| Repository | What it does | Language | Last push |
| :--- | :--- | :--- | :---: |
| [fleetops-inference](https://github.com/ZJoker10/fleetops-inference) | FastAPI + ONNX Runtime microservice for robot telemetry anomaly detection and Remaining Useful Life estimation with quantisation benchmarks. | `Python` | 2026-12-18 |
| [fleetops-infra](https://github.com/ZJoker10/fleetops-infra) | Production-style Docker Compose + Ansible infrastructure for FleetOps: Caddy TLS edge, Prometheus/Grafana/Loki observability, backups and tested restore drills. | `Shell` | 2026-12-18 |
| [fleetops-backend](https://github.com/ZJoker10/fleetops-backend) | Java 21 + Spring Boot fleet telemetry, alerting and live SSE API with JWT RBAC, PostgreSQL, MQTT and Prometheus. | `Java` | 2026-12-18 |
| [ros2-demo-doctor](https://github.com/ZJoker10/ros2-demo-doctor) | Bounded read-only checklist checker for ROS 2 graphs with scrubbed receipts | `Python` | 2026-12-18 |
| [remote-sensing-segmentation](https://github.com/ZJoker10/remote-sensing-segmentation) | Building and water segmentation on aerial/satellite imagery — 0.884 test IoU (WHU), 0.706 water IoU (LoveDA), tiled inference, shadow-based building height, and a local upload app | `Python` | 2026-12-18 |
| [satellite-building-segmentation](https://github.com/ZJoker10/satellite-building-segmentation) | Building footprint segmentation with a SatMAE++ ViT-L encoder and SwinUNet decoder — SAM pseudo-labels, GNN refinement, 0.8083 test IoU on WHU | `Jupyter Notebook` | 2026-12-18 |
<!-- AUTO:REPOS:END -->

### Recent public activity

<!-- AUTO:ACTIVITY:START -->
- **2026-12-18** · Pushed to [ros2-demo-doctor](https://github.com/ZJoker10/ros2-demo-doctor)
- **2026-12-18** · Created branch `fix/ik-action-failure-safety` in [ik-arm-inverse-kinematics-ros2-node](https://github.com/ZJoker10/ik-arm-inverse-kinematics-ros2-node)
- **2026-12-18** · Pushed to [remote-sensing-segmentation](https://github.com/ZJoker10/remote-sensing-segmentation)
- **2026-12-18** · Created branch `feat/synthetic-no-checkpoint-preview` in [remote-sensing-segmentation](https://github.com/ZJoker10/remote-sensing-segmentation)
- **2026-12-18** · Pushed to [ik_sim](https://github.com/ZJoker10/ik_sim)
<!-- AUTO:ACTIVITY:END -->

<p align="center">
  <sub>Auto-refreshed daily and on workflow changes by
  <a href="https://github.com/ZJoker10/ZJoker10/actions/workflows/update-readme.yml">GitHub Actions</a>.
  <a href="https://github.com/ZJoker10?tab=repositories">See all repositories →</a></sub>
</p>

---

## Stack

<p align="center">
  <img src="https://img.shields.io/badge/Python-FF6B6B?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/C++-00F7FF?style=for-the-badge&logo=c%2B%2B&logoColor=black" alt="C++" />
  <img src="https://img.shields.io/badge/Go-FFD93D?style=for-the-badge&logo=go&logoColor=black" alt="Go" />
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
  <img src="https://img.shields.io/badge/GLSL-5586A4?style=for-the-badge&logo=opengl&logoColor=white" alt="GLSL" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/ROS_2-6F2DA8?style=for-the-badge&logo=ros&logoColor=white" alt="ROS 2" />
  <img src="https://img.shields.io/badge/MuJoCo-FF6B6B?style=for-the-badge&logoColor=white" alt="MuJoCo" />
  <img src="https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white" alt="PyTorch" />
  <img src="https://img.shields.io/badge/OpenCV-00F7FF?style=for-the-badge&logo=opencv&logoColor=black" alt="OpenCV" />
  <img src="https://img.shields.io/badge/NumPy-FFD93D?style=for-the-badge&logo=numpy&logoColor=black" alt="NumPy" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Three.js-FFD93D?style=for-the-badge&logo=threedotjs&logoColor=black" alt="Three.js" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Linux" />
  <img src="https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white" alt="GitHub Actions" />
</p>

---

## Connect

<p align="center">
  <a href="https://www.linkedin.com/in/zeyadkandil/">
    <img src="https://img.shields.io/badge/LinkedIn-00F7FF?style=for-the-badge&logo=linkedin&logoColor=black" alt="LinkedIn" />
  </a>
  <a href="https://github.com/ZJoker10">
    <img src="https://img.shields.io/badge/GitHub-FF6B6B?style=for-the-badge&logo=github&logoColor=white" alt="GitHub" />
  </a>
  <a href="https://github.com/ZJoker10/ros2-demo-doctor">
    <img src="https://img.shields.io/badge/ROS_2_Demo_Doctor-FFD93D?style=for-the-badge&logo=ros&logoColor=black" alt="ROS 2 Demo Doctor" />
  </a>
</p>

<p align="center">
  <sub><i>"The best way to predict the future is to build it." — probably some robot</i></sub>
  <br/>
  <img src="https://komarev.com/ghpvc/?username=ZJoker10&style=flat-square&color=00F7FF" alt="Profile views" />
</p>
