# MEC Scaling Study: Formal Latency Validation for 6G

This repository validates the claim that **Control-Plane Depth ($d$)** is a fundamental latency parameter in MEC. By measuring four distinct levels of architectural abstraction, we prove that increasing orchestration complexity linearly increases latency overhead.

---

## 🏗️ Architectural Workflow

This diagram shows how your **Docker Image** is shared across different **Control-Plane Depths ($d$)** to measure atmospheric "orchestration tax."

```mermaid
graph TD
    subgraph Build_Phase ["1. Build Phase (One-Time)"]
        Source[Python Code + FastAPI] --> DB[Docker Build]
        DB --> Image["📦 Image: k8s-baseline-mec:latest"]
    end

    subgraph Experiment_Depths ["2. Measurement Depths (The Comparison)"]
        
        direction TB
        
        D1["<b>d=1: Proposed REST MEC</b><br/>(Flat / Host Logic)"]
        
        subgraph Layers_d2 ["d=2: Standalone Docker"]
            Docker[Docker Engine] --> C2[Pod/Container]
        end
        
        subgraph Layers_d3 ["d=3: Lightweight K8s (K3s/K3d)"]
            K3s[K3s API Server] --> Sched3[Scheduler] --> C3[Pod/Container]
        end
        
        subgraph Layers_d4 ["d=4: Full Orchestration (Baseline)"]
            GW[Gateway] --> K8s[K8s Controller] --> Sched4[Scheduler] --> C4[Pod/Container]
        end
        
        Image --> D1
        Image --> Layers_d2
        Image --> Layers_d3
        Image --> Layers_d4
    end

    subgraph Results ["3. Analysis Phase"]
        D1 & Layers_d2 & Layers_d3 & Layers_d4 --> CSV["📊 CSV Data"]
        CSV --> Stats["📈 Statistical Regression (O(d) Proof)"]
    end

    style D1 fill:#e1f5fe,stroke:#01579b
    style Layers_d4 fill:#ffebee,stroke:#b71c1c
    style Image fill:#fff9c4,stroke:#fbc02d
```

---

## 🐋 Docker vs. 🏗️ Kubernetes: Why we use them?

### **Docker (The Engine)**
*   **What**: Tools used to package your code into an **Image**.
*   **Why**: To ensure that the "code being tested" is exactly the same, whether it's running in a simple pod or a complex cluster.
*   **How**: We use `docker build` to create the workload once.

### **Kubernetes (The Baseline)**
*   **What**: An **Orchestrator** that manages clusters of containers across multiple layers.
*   **Why**: Kubernetes represents the **"Deep Control Plane"** baseline. We use it to show that features like scaling, healing, and service mesh come at a high latency cost ($d=3$ and $d=4$).
*   **How**: We use `k3d` (Lightweight K8s) to simulate these management layers on a single computer.

---

## ⚡ Standard Workflow (3-Stage Pipeline)

For the most accurate results for your paper, follow the new Phase 3/4 pipeline:

### **Stage 1: Data Collection**
Ensure all depths ($d=1, 2, 3, 4$) are online, then run the measurement harness for each:

```powershell
# All commands should use the same --run-id to group them
python live_experiments.py --depth 1 --samples 500 --run-id exp1
python live_experiments.py --depth 2 --samples 500 --run-id exp1
python live_experiments.py --depth 3 --samples 500 --run-id exp1
python live_experiments.py --depth 4 --samples 500 --run-id exp1
```

### **Stage 2: Regression Analysis**
Validate the O(d) linear scaling claim and O(√d) jitter scaling:

```powershell
python phase3_analysis.py --run-id exp1
```

### **Stage 3: Statistical Hardening**
Generate publication-quality metrics (Bootstrap CI, Cohen's d, Welch's t-test) and ECDF plots:

```powershell
python phase4_stats.py --run-id exp1
```

---

## 🧪 Detailed Setup (Manual)

### Term 1: Build Image
```bash
docker build -t k8s-baseline-mec:v1 ./docker_implementation
```

### Term 2: Depth 1 (REST MEC)
```powershell
# Port 8000 (Default)
python Implementation/main.py --port 8000
```

### Term 3: Depth 2 (Docker Swarm)
```powershell
# Port 8001 (Mapped in docker-compose.yml)
docker stack deploy -c docker_implementation/docker-compose.yml mec-d2
```

### Term 4: Depth 3 (Lightweight K3s)
```powershell
# Port 8002 (Mapped via LoadBalancer)
k3d cluster create mec-d3 --port "8002:8000@loadbalancer"
kubectl apply -f k8s_depths/depth3.yaml
```

### Term 5: Depth 4 (Kubernetes Bare-metal)
```powershell
# Port 8003 (Example using Port-Forwarding or NodePort 30003)
kubectl apply -f k8s_depths/depth4.yaml
kubectl port-forward service/mec-depth4-svc 8003:8000
```

---

## 🔍 Validation
Wait **30 seconds**, then run:
```bash
python validate_measurements.py --run-id exp1
```
This ensures all CSVs are in the correct format and the manifest is complete.

---

## 📊 Results Summary
Check `experiments/[OS]/exp1/plots/` for:
- `scaling_mean.png`: Linear regression of means.
- `scaling_jitter.png`: Power-law fit of jitter.
- `cdf_comparison_all.png`: ECDF for all depths.
- `run_summary.txt` & `phase4_summary.txt`: Tabular results for your paper.


---

## 🔄 How to RESTART the Project
If you want to run the experiment again or if you hit an error:

1.  **Cleanup**: Run the commands in **Step 0**.
2.  **Restart**: Follow **Step 1** again.
3.  **Check**: Run **Step 2** to confirm everything is back.
