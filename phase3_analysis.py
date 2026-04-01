import os
import json
import glob
import pandas as pd
import numpy as np
import scipy.stats as stats
import matplotlib.pyplot as plt
from datetime import datetime
import platform
import argparse


def get_latest_run(os_name):
    runs_dir = os.path.join("experiments", os_name)
    if not os.path.exists(runs_dir):
        return None, None, None, None

    runs = sorted(
        [d for d in glob.glob(os.path.join(runs_dir, "*")) if os.path.isdir(d)],
        reverse=True
    )
    if not runs:
        return None, None, None, None

    latest_run = runs[0]
    csv_dir    = os.path.join(latest_run, "csv")
    plots_dir  = os.path.join(latest_run, "plots")
    manifest_path = os.path.join(latest_run, "manifest.json")

    return latest_run, csv_dir, plots_dir, manifest_path


def check_manifest(manifest_path, expected_depths=[1, 2, 3, 4]):
    if not os.path.exists(manifest_path):
        print("  [WARN] No manifest.json found. Cannot verify experiment completeness.")
        return

    with open(manifest_path) as f:
        manifest = json.load(f)

    completed = manifest.get("depths_completed", [])
    counts    = manifest.get("sample_counts", {})
    missing   = [d for d in expected_depths if d not in completed]

    print(f"  [INFO] Experiment   : {manifest.get('run_id')}")
    print(f"  [INFO] Created at   : {manifest.get('created_at')}")
    print(f"  [INFO] Last updated : {manifest.get('last_updated', 'N/A')}")
    print(f"  [INFO] Depths done  : {completed}")
    print(f"  [INFO] Sample counts: { {f'd={k}': v for k, v in counts.items()} }")

    if missing:
        print(f"  [WARN] Missing depths: {missing} — plots may be incomplete or skipped")
    else:
        print(f"  [OK]  All expected depths present.")


def run_analysis(os_name, run_id=None):
    if run_id:
        latest_run    = os.path.join("experiments", os_name, run_id)
        csv_dir       = os.path.join(latest_run, "csv")
        plots_dir     = os.path.join(latest_run, "plots")
        manifest_path = os.path.join(latest_run, "manifest.json")
        if not os.path.exists(latest_run):
            print(f"  [FAIL] Run '{run_id}' not found.")
            return
    else:
        latest_run, csv_dir, plots_dir, manifest_path = get_latest_run(os_name)

    if not csv_dir or not os.path.exists(csv_dir):
        print(f"  [FAIL] No CSV data found. Run phase3_scaling.py first.")
        return

    os.makedirs(plots_dir, exist_ok=True)

    print("============================================================")
    print("  PHASE 3 - SCALING ANALYSIS")
    print("============================================================")
    print(f"  [OK]  Run folder: experiments/{os_name}/{os.path.basename(latest_run)}/")
    print()
    check_manifest(manifest_path)

    # ── Load CSVs ────────────────────────────────────────────────────────
    depths, means, jitters = [], [], []
    print("\n  >> LOADING MEASUREMENTS")
    for d in [1, 2, 3, 4]:
        filepath = os.path.join(csv_dir, f"d_{d}_measurements.csv")
        if os.path.exists(filepath):
            df = pd.read_csv(filepath)
            
            # Use 'tctrl_ms' column if present (Phase 3 harness format)
            # otherwise fall back to first column (legacy format)
            if 'tctrl_ms' in df.columns:
                arr = df['tctrl_ms'].values
            else:
                arr = df.iloc[:, 0].values
                
            depths.append(d)
            means.append(arr.mean())
            jitters.append(arr.std())
            print(f"    - d={d}: {len(arr)} samples | mean={arr.mean():.4f} ms | std={arr.std():.4f} ms")
        else:
            print(f"    - d={d}: [MISSING]")

    if len(depths) < 2:
        print("\n  [FAIL] Need at least 2 depths to fit a model.")
        return

    # ── Linear regression on mean latency ────────────────────────────────
    slope, intercept, r_val, p_val, _ = stats.linregress(depths, means)
    r_sq = r_val ** 2

    # ── Power law on jitter ──────────────────────────────────────────────
    log_x = np.log(depths)
    log_y = np.log([max(j, 0.0001) for j in jitters])
    slope_j, intercept_j, _, _, _ = stats.linregress(log_x, log_y)

    print(f"\n  >> LINEAR REGRESSION (Mean Latency)")
    print(f"    - Model     : E[Tctrl] = {slope:.4f}*d + {intercept:.4f}")
    print(f"    - R-Squared : {r_sq:.4f}")
    print(f"    - p-value   : {p_val:.4e}")

    print(f"\n  >> POWER LAW (Jitter)")
    print(f"    - Model     : Jitter ∝ d^{slope_j:.4f}")

    # ── Plot 1: Mean latency scaling ─────────────────────────────────────
    x_range = np.linspace(0.8, 4.2, 100)

    plt.figure(figsize=(8, 6))
    plt.scatter(depths, means, color="royalblue", zorder=5, label="Measured Mean")
    plt.plot(x_range, slope * x_range + intercept, "r--",
             label=f"O(d) Fit  R²={r_sq:.3f}")
    plt.title(f"Control-Plane Latency vs Depth\n(Run: {os.path.basename(latest_run)})")
    plt.xlabel("Depth (d)")
    plt.ylabel("Mean Latency (ms)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    path1 = os.path.join(plots_dir, "scaling_mean.png")
    plt.savefig(path1, dpi=300)
    plt.close()
    print(f"\n  [OK]  Saved → {path1}")

    # ── Plot 2: Jitter power law ─────────────────────────────────────────
    plt.figure(figsize=(8, 6))
    plt.loglog(depths, jitters, "go", markersize=8, label="Measured Jitter")
    plt.loglog(x_range, np.exp(intercept_j) * x_range ** slope_j, "k--",
               label=f"Power Law  exponent={slope_j:.2f}")
    plt.title(f"Control-Plane Jitter (Power Law)\n(Run: {os.path.basename(latest_run)})")
    plt.xlabel("Log(Depth)")
    plt.ylabel("Log(Jitter ms)")
    plt.legend()
    plt.grid(True, which="both", alpha=0.3)
    plt.tight_layout()
    path2 = os.path.join(plots_dir, "scaling_jitter.png")
    plt.savefig(path2, dpi=300)
    plt.close()
    print(f"  [OK]  Saved → {path2}")

    # ── run_summary.txt ──────────────────────────────────────────────────
    summary_path = os.path.join(plots_dir, "run_summary.txt")
    with open(summary_path, "w") as f:
        f.write("============================================================\n")
        f.write("  PHASE 3 ANALYSIS SUMMARY\n")
        f.write("============================================================\n")
        f.write(f"  Run ID      : {os.path.basename(latest_run)}\n")
        f.write(f"  OS          : {os_name}\n")
        f.write(f"  Depths      : {depths}\n")
        f.write(f"  Slope       : {slope:.6f} ms/depth\n")
        f.write(f"  Intercept   : {intercept:.6f} ms\n")
        f.write(f"  R-Squared   : {r_sq:.6f}\n")
        f.write(f"  p-value     : {p_val:.4e}\n")
        f.write(f"  Jitter exp  : {slope_j:.6f}\n")
        f.write(f"  Generated   : {datetime.now().isoformat()}\n")
        f.write("============================================================\n")
    print(f"  [OK]  Saved → {summary_path}")
    print("============================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 3 - Scaling Analysis")
    parser.add_argument("--run-id", type=str, default=None,
                        help="Specific run ID to analyse (default: latest)")
    args = parser.parse_args()
    run_analysis(platform.system(), run_id=args.run_id)