import os
import requests
import time
import pandas as pd
import numpy as np
from datetime import datetime
import platform
import argparse

def get_run_dir(os_name, run_id=None):
    if run_id is None:
        run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    
    # FLAT STRUCTURE: experiments/Windows/[Timestamp]
    base_dir = os.path.join("experiments", os_name, run_id)
    csv_dir = os.path.join(base_dir, "csv")
    plots_dir = os.path.join(base_dir, "plots")
    
    os.makedirs(csv_dir, exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)
    
    return base_dir, csv_dir, plots_dir, run_id

def save_csv(run_id, os_name, e2e_mean, tctrl_mean, tctrl_p99, tctrl_std, texec_mean, overhead_pct):
    _, csv_dir, _, _ = get_run_dir(os_name, run_id)
    filepath = os.path.join(csv_dir, "live_experiment_summary.csv")
    
    with open(filepath, "w", encoding='utf-8') as f:
        f.write("Metric,Value\n")
        f.write(f"Timestamp,{datetime.now().isoformat()}\n")
        f.write(f"E2E_Mean_ms,{e2e_mean:.6f}\n")
        f.write(f"Tctrl_Mean_ms,{tctrl_mean:.6f}\n")
        f.write(f"Tctrl_P99_ms,{tctrl_p99:.6f}\n")
        f.write(f"Tctrl_Std_ms,{tctrl_std:.6f}\n")
        f.write(f"Texec_Mean_ms,{texec_mean:.6f}\n")
        f.write(f"Tctrl_Overhead_Pct,{overhead_pct:.2f}\n")
    
    print(f"  [OK] Summary saved -> {filepath}")

def run_experiment(port=8000, n_samples=500):
    os_name = platform.system()
    base_url = f"http://127.0.0.1:{port}"
    
    print("============================================================")
    print("  PHASE 2 - BASELINE EXPERIMENT (FLAT TIMESTAMPED)")
    print("============================================================")
    
    reg_url = f"{base_url}/api/v1/services"
    svc_name = f"baseline-svc-1-{int(time.time())}"
    fast_cmd = os.path.abspath("fast_service/fast_svc.exe")
    
    try:
        requests.post(reg_url, json={"name": svc_name, "command": fast_cmd})
        invoke_url = f"{base_url}/api/v1/services/{svc_name}/invoke"
    except:
         print("  [FAIL] MEC server unreachable.")
         return

    print(f"  [..]  Measuring ({n_samples})...")
    e2e_times, texec_times = [], []
    for _ in range(n_samples):
        try:
            start = time.perf_counter()
            resp = requests.post(invoke_url, json={"args": []}, timeout=5)
            end = time.perf_counter()
            
            if resp.status_code == 200:
                e2e_times.append((end - start) * 1000.0)
                texec_times.append(resp.json().get("execution_time", 0) * 1000.0)
        except: pass

    if not e2e_times:
        print("  [FAIL] No data.")
        return

    tctrl = np.array(e2e_times) - np.array(texec_times)
    _, _, _, run_id = get_run_dir(os_name)
    save_csv(run_id, os_name, np.mean(e2e_times), np.mean(tctrl), np.percentile(tctrl, 99), np.std(tctrl), np.mean(texec_times), (np.mean(tctrl)/np.mean(e2e_times))*100)
    
    print(f"------------------------------------------------------------")
    print(f"  Tctrl Mean: {np.mean(tctrl):.6f} ms")
    print(f"  Run ID: {run_id}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run_experiment(args.port)
