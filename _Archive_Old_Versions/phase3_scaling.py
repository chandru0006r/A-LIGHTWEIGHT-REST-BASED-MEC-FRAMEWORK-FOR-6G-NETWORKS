import os
import json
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

    base_dir  = os.path.join("experiments", os_name, run_id)
    csv_dir   = os.path.join(base_dir, "csv")
    plots_dir = os.path.join(base_dir, "plots")

    os.makedirs(csv_dir,   exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)

    # Write manifest on first creation
    manifest_path = os.path.join(base_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        manifest = {
            "run_id":            run_id,
            "os":                os_name,
            "created_at":        datetime.now().isoformat(),
            "depths_completed":  [],
            "sample_counts":     {}
        }
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"  [NEW] Experiment folder created → experiments/{os_name}/{run_id}/")

    return base_dir, csv_dir, plots_dir, run_id, manifest_path


def update_manifest(manifest_path, depth, n_samples):
    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    completed = manifest.get("depths_completed", [])
    counts    = manifest.get("sample_counts", {})

    if depth not in completed:
        completed.append(depth)
    completed = sorted(set(completed))

    counts[str(depth)] = counts.get(str(depth), 0) + n_samples

    manifest["depths_completed"] = completed
    manifest["sample_counts"]    = counts
    manifest["last_updated"]     = datetime.now().isoformat()

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)


def measure_depth(depth, port=8000, n_samples=500, run_id=None):
    os_name  = platform.system()
    base_url = f"http://127.0.0.1:{port}"

    print("============================================================")
    print("  PHASE 3 - SCALING MEASUREMENT HARNESS")
    print("============================================================")

    invoke_url = f"{base_url}/invoke"

    print(f"  [..]  Target depth : {depth}")
    print(f"  [..]  Samples      : {n_samples}")
    print(f"  [..]  Run ID       : {run_id or 'auto (timestamp)'}")
    print(f"  [..]  Waiting for endpoint health (200 OK)...")

    for i in range(30):
        try:
            r = requests.post(invoke_url, json={"args": []}, timeout=1)
            if r.status_code == 200:
                print(f"  [OK]  Endpoint alive.")
                break
        except:
            pass
        time.sleep(1)
    else:
        print(f"  [FAIL] Health check timed out after 30s. Is your server running on port {port}?")
        return

    print(f"  [..]  Measuring ({n_samples} calls)...")
    latencies = []
    for i in range(n_samples):
        try:
            start = time.perf_counter()
            resp  = requests.post(invoke_url, json={"args": []}, timeout=5)
            end   = time.perf_counter()

            if resp.status_code == 200:
                texec = resp.json().get("execution_time", 0) * 1000.0
                e2e   = (end - start) * 1000.0
                latencies.append(max(e2e - texec, 0.0001))
        except:
            pass

        # Progress indicator every 100 samples
        if (i + 1) % 100 == 0:
            print(f"  [..]  Progress: {i+1}/{n_samples} samples collected")

    if not latencies:
        print("  [FAIL] No data collected. Check server logs.")
        return

    # ── Resolve paths ───────────────────────────────────────────────────
    base_dir, csv_dir, _, actual_run_id, manifest_path = get_run_dir(os_name, run_id=run_id)
    csv_file = os.path.join(csv_dir, f"d_{depth}_measurements.csv")

    # ── Conflict guard ──────────────────────────────────────────────────
    if os.path.exists(csv_file):
        existing_count = len(pd.read_csv(csv_file))
        print(f"\n  [WARN] Data for d={depth} already exists in run '{actual_run_id}'")
        print(f"         Existing samples : {existing_count}")
        print(f"         New samples      : {len(latencies)}")
        print(f"         File             : {csv_file}")
        choice = input("\n  Action? [y = overwrite / n = abort / a = append] : ").strip().lower()

        if choice == "n":
            print("  [ABORT] Keeping existing data. Exiting.")
            return
        elif choice == "a":
            existing = pd.read_csv(csv_file)
            new_data = pd.DataFrame(latencies, columns=["Measurement_ms"])
            combined = pd.concat([existing, new_data], ignore_index=True)
            combined.to_csv(csv_file, index=False)
            total = len(combined)
            print(f"  [OK]  Appended. Total samples for d={depth}: {total}")
            update_manifest(manifest_path, depth, len(latencies))
            print(f"------------------------------------------------------------")
            print(f"  Mean Tctrl : {np.mean(combined['Measurement_ms'].values):.6f} ms")
            print(f"  Total Samples : {total}")
            print(f"  Run ID        : {actual_run_id}")
            return
        elif choice == "y":
            print("  [OK]  Overwriting existing data.")
        else:
            print("  [ABORT] Invalid choice. Keeping existing data.")
            return
    # ───────────────────────────────────────────────────────────────────

    pd.DataFrame(latencies, columns=["Measurement_ms"]).to_csv(csv_file, index=False)
    update_manifest(manifest_path, depth, len(latencies))

    print(f"------------------------------------------------------------")
    print(f"  Mean Tctrl    : {np.mean(latencies):.6f} ms")
    print(f"  Std Dev       : {np.std(latencies):.6f} ms")
    print(f"  Samples saved : {len(latencies)}")
    print(f"  CSV           : {csv_file}")
    print(f"  Run ID        : {actual_run_id}")
    print(f"============================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 3 - MEC Latency Measurement")
    parser.add_argument("--depth",   type=int, default=1,    help="Depth level to measure")
    parser.add_argument("--port",    type=int, default=8000,  help="Port of the running service")
    parser.add_argument("--samples", type=int, default=500,   help="Number of samples to collect")
    parser.add_argument("--run-id",  type=str, default=None,  help="Experiment name (e.g. exp1)")
    args = parser.parse_args()

    measure_depth(args.depth, args.port, n_samples=args.samples, run_id=args.run_id)