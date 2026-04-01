# MEC Framework Port Configuration

This document specifies the target ports for the different control-plane depths ($d$) in the MEC research experiments.

| Depth ($d$) | Platform | Port | Endpoint URL |
| :--- | :--- | :--- | :--- |
| **1** | **REST MEC (FastAPI)** | `8000` | `http://127.0.0.1:8000/invoke` |
| **2** | **Docker Swarm** | `8001` | `http://127.0.0.1:8001/invoke` |
| **3** | **K3s** | `8002` | `http://127.0.0.1:8002/invoke` |
| **4** | **Kubernetes (Bare-metal)** | `8003` | `http://127.0.0.1:8003/invoke` |

## Usage
When running `live_experiments.py`, ensure the `--port` argument matches the depth you are measuring:

```powershell
# Example: Measuring Depth 1
python live_experiments.py --depth 1 --port 8000 --samples 500 --run-id exp1

# Example: Measuring Depth 4
python live_experiments.py --depth 4 --port 8003 --samples 500 --run-id exp1
```

> [!CAUTION]
> Depth 4 ($d=4$) measurements **MUST** be performed on a bare-metal `kubeadm` installation. Using Minikube or other virtualized local clusters will introduce virtualization overhead that invalidates the orchestration latency model.
