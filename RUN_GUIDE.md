# MEC Framework: Run Guide (Windows & Linux)

This guide provides step-by-step instructions for running the Multi-Access Edge Computing (MEC) Latency Framework from scratch on both Windows and Linux.

---

## 📋 Prerequisites

- **Python**: 3.8 or higher
- **C Compiler**: 
  - **Windows**: Not required (executables provided)
  - **Linux**: `gcc` installed (`sudo apt install build-essential`)
- **Docker & Docker Compose**: Required for **Baseline Scaling** (Depth 4).
- **Git**: To clone/manage the repository

---

## 🛠️ Installation & Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd A-Lightweight-REST_Based-MEC-Framework-for-Latency-Critical-6G-Applications
```

### 2. Create a Virtual Environment (Recommended)
**Windows:**
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r Implementation/requirements.txt
# Additional analysis tools
pip install pandas numpy matplotlib seaborn scipy
```

### 4. Build the "Fast Service" (Linux Only)
The framework uses a lightweight C executable to simulate workloads.
```bash
cd fast_service
gcc main.c -o fast_svc
chmod +x fast_svc
cd ..
```
*(Windows users skip this; `fast_svc.exe` is already pre-built in `fast_service/`)*

### 5. Automated Environment Health Check
To verify that your server and containers are running correctly before starting an experiment, use the health check script:
```bash
python check_health.py
```
*This will tell you at a glance which depths ($d=1, 2, 3, 4$) are currently online or offline.*

---

## 🚀 Running the Framework

Follow these steps in order to execute the experiments.

### Step 1: Start the MEC Control Plane (Server)
Open a terminal and run the server. This must remain running throughout the experiments.
```bash
# From the root directory
python Implementation/main.py
```
*The server will start at `http://0.0.0.0:8000`.*

### Step 2: Run the Baseline Experiment
Open a **new** terminal (keep the server running) and execute:
```bash
python live_experiment.py
```
*This script registers a service and measures the baseline control-plane overhead (Tctrl).*

### Step 3: Run Scaling Experiments (Multiple Depths)

#### A. Depth 1 (Proposed REST MEC Framework)
Run the lightweight control-plane experiment (uses `Implementation/main.py` started in Step 1).
```bash
python phase3_scaling.py --depth 1
```

#### B. Depth 4 (Baseline: Containerized/K8s-like Architecture)
This represents a deep control plane. To run it, you must first deploy the containerized baseline.

1.  **Build the Baseline Image**:
    ```bash
    cd docker_implementation
    docker build -t k8s-baseline-mec:latest .
    cd ..
    ```

2.  **Start the Baseline Service**:
    ```bash
    # Using Docker Compose (Starts service on port 8001)
    docker-compose -f docker_implementation/docker-compose.yml up -d
    ```

3.  **Run the Scaling Measurement**:
    ```bash
    # Connect to the baseline service on port 8001
    python phase3_scaling.py --depth 4 --port 8001
    ```

### Step 4: Generate Statistical Analysis & Plots
Once you have collected data for multiple depths (usually $d=1$ and $d=4$), generate the IEEE publication-ready analysis:
```bash
python phase4_stats.py
```
*This will perform normality tests, linear regression, and generate performance plots (CDF, Regression).*

---

## 🐋 Container & Cluster Management (Intermediate Depths)

The "Proposed MEC Framework" runs natively ($d=1$). To compare it against intermediate and deep control planes ($d=2, 3, 4$), use the following containerized setups.

### Baseline Image (One-Time Build)
Standardize all depth measurements using a single high-performance baseline image:
```bash
cd docker_implementation
docker build -t k8s-baseline-mec:latest .
cd ..
```

---

### **Depth 2: Standalone Docker (Port 8001)**
*Simulates a basic containerized service mapping host 8001 to container 8000.*

1.  **Startup**:
    ```bash
    docker run -d -p 8001:8000 --name mec-d2 k8s-baseline-mec:v1
    ```
2.  **Verify**:
    ```bash
    docker ps
    curl http://localhost:8001/invoke
    ```
3.  **Measurement**: `python live_experiments.py --depth 2` (Auto-detects Port 8001)
4.  **Cleanup**: `docker stop mec-d2 && docker rm mec-d2`

---

### **Depth 3: Lightweight K8s - K3d (Port 8002)**
*Simulates a lightweight orchestration layer (K3s) on Port 8002.*

1.  **Startup**:
    ```bash
    k3d cluster create mec-d3 --port "8002:8000@loadbalancer"
    kubectl apply -f k8s_depths/depth3.yaml
    ```
2.  **Verify**:
    ```bash
    kubectl get pods
    curl http://localhost:8002/invoke
    ```
3.  **Measurement**: `python live_experiments.py --depth 3` (Auto-detects Port 8002)
4.  **Cleanup**: `k3d cluster delete mec-d3`

---

### **Depth 4: Full Orchestration (Port 8003)**
*Simulates a deep, multi-layered control plane (Baseline).*

1.  **Startup**:
    ```bash
    # Apply depth 4 specific manifest
    kubectl apply -f k8s_depths/depth4.yaml
    
    # Expose to port 8003
    kubectl port-forward service/mec-depth4-svc 8003:8000
    ```
2.  **Verify**:
    ```bash
    kubectl get svc
    curl http://localhost:8003/invoke
    ```
3.  **Measurement**: `python live_experiments.py --depth 4` (Auto-detects Port 8003)
4.  **Cleanup**: `kubectl delete -f k8s_depths/depth4.yaml`

---

## 📊 Results & Artifacts

All data and visualizations are automatically organized by OS and Timestamp:

- **CSV Data**: `experiments/[OS]/[Timestamp]/csv/`
- **Visualizations**: `experiments/[OS]/[Timestamp]/plots/`
  - `scaling_regression.png`: Shows O(d) linear scaling.
  - `cdf_comparison_all.png`: Cumulative Distribution Function of latencies.

---

## 🧊 Troubleshooting

1.  **Port Conflict**: If port 8000 is in use, use `--port` flag:
    `python Implementation/main.py --port 8080` (Update experiment scripts accordingly).
2.  **Permission Denied (Linux)**: Ensure the `fast_svc` binary is executable (`chmod +x`).
3.  **ModuleNotFoundError**: Ensure you have activated your virtual environment and installed the requirements.
