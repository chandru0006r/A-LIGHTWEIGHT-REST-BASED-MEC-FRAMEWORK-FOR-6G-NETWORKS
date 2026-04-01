import os
import json
import glob
import pandas as pd
import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import platform
import argparse

plt.switch_backend("Agg")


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

    latest_run    = runs[0]
    csv_dir       = os.path.join(latest_run, "csv")
    plots_dir     = os.path.join(latest_run, "plots")
    manifest_path = os.path.join(latest_run, "manifest.json")

    return latest_run, csv_dir, plots_dir, manifest_path


def check_manifest(manifest_path, expected_depths=[1, 2, 3, 4]):
    if not os.path.exists(manifest_path):
        print("  [WARN] No manifest.json found.")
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
        print(f"  [WARN] Missing depths: {missing} — some statistics will be skipped")
    else:
        print(f"  [OK]  All expected depths present.")


def bootstrap_ci(d1_data, d4_data, n_boot=10000):
    if len(d1_data) == 0 or len(d4_data) == 0:
        return None, None, None
    n1, n4   = len(d1_data), len(d4_data)
    idx1     = np.random.randint(0, n1, size=(n_boot, n1))
    idx4     = np.random.randint(0, n4, size=(n_boot, n4))
    means1   = np.mean(d1_data[idx1], axis=1)
    means4   = np.mean(d4_data[idx4], axis=1)
    valid    = means1 > 0
    if np.sum(valid) < n_boot * 0.9:
        return 0, 0, 0
    ratios   = means4[valid] / means1[valid]
    ci_lo, ci_hi = np.percentile(ratios, [2.5, 97.5])
    return np.mean(d4_data) / np.mean(d1_data), ci_lo, ci_hi


def cohens_d(a, b):
    n1, n2   = len(a), len(b)
    std1, std2 = np.std(a, ddof=1), np.std(b, ddof=1)
    pooled   = np.sqrt(((n1-1)*std1**2 + (n2-1)*std2**2) / (n1+n2-2))
    return abs(np.mean(b) - np.mean(a)) / pooled if pooled > 0 else 0


def main(run_id=None):
    os_name = platform.system()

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
        print("  [FAIL] No CSV data found. Run phase3_scaling.py first.")
        return

    os.makedirs(plots_dir, exist_ok=True)

    print("============================================================")
    print("  PHASE 4 - STATISTICAL HARDENING")
    print("============================================================")
    print(f"  [OK]  Run folder: experiments/{os_name}/{os.path.basename(latest_run)}/")
    print()
    check_manifest(manifest_path)

    # ── Load all CSVs ────────────────────────────────────────────────────
    data_map = {}
    print("\n  >> LOADING MEASUREMENTS")
    for f in glob.glob(os.path.join(csv_dir, "d_*_measurements.csv")):
        try:
            depth = int(os.path.basename(f).split("_")[1])
            df    = pd.read_csv(f)
            
            # Use 'tctrl_ms' column if present (Phase 3 harness format)
            # otherwise fall back to first column (legacy format)
            if 'tctrl_ms' in df.columns:
                arr = df['tctrl_ms'].values
            else:
                arr = df.iloc[:, 0].values
                
            data_map[depth] = arr
            print(f"    - d={depth}: {len(arr)} samples | mean={arr.mean():.4f} ms")
        except Exception as e:
            print(f"    - [WARN] Could not parse {f}: {e}")

    depths = sorted(data_map.keys())
    if not depths:
        print("  [FAIL] No usable data found.")
        return

    # ── 1. Normality ─────────────────────────────────────────────────────
    print("\n  >> 1. NORMALITY TESTS (D'Agostino-Pearson)")
    normality_results = {}
    for d in depths:
        arr = data_map[d]
        if len(arr) < 8:
            print(f"    - d={d}: Too few samples to test")
            continue
        _, p = stats.normaltest(arr)
        status = "Normal (CLT applies)" if p > 0.05 else "Non-Normal (use Chebyshev)"
        normality_results[d] = p
        print(f"    - d={d}: p={p:.4e}  →  {status}")

    # ── 2. Linear regression ─────────────────────────────────────────────
    print("\n  >> 2. O(d) SCALING — LINEAR REGRESSION")
    regression_results = {}
    if len(depths) >= 2:
        means = [np.mean(data_map[d]) for d in depths]
        slope, intercept, r_val, p_val, se = stats.linregress(depths, means)
        r_sq  = r_val ** 2
        regression_results = {
            "slope": slope, "intercept": intercept,
            "r_squared": r_sq, "p_value": p_val
        }
        print(f"    - Model     : E[Tctrl] = {slope:.4f}*d + {intercept:.4f}")
        print(f"    - R-Squared : {r_sq:.4f}")
        print(f"    - p-value   : {p_val:.4e}")
        print(f"    - Std Error : {se:.4f}")

        plt.figure(figsize=(8, 6))
        sns.regplot(x=depths, y=means, ci=95, scatter_kws={"zorder": 5})
        plt.title(f"Control-Plane Depth vs Mean Latency\n(Run: {os.path.basename(latest_run)})")
        plt.xlabel("Depth (d)")
        plt.ylabel("Mean Latency (ms)")
        plt.tight_layout()
        path_reg = os.path.join(plots_dir, "scaling_regression.png")
        plt.savefig(path_reg, dpi=300)
        plt.close()
        print(f"    - [OK]  Saved → {path_reg}")

    # ── 3. Ratio hardening (d=1 vs d=4) ─────────────────────────────────
    print("\n  >> 3. RATIO HARDENING (d=1 vs d=4)")
    ratio_results = {}
    if 1 in data_map and 4 in data_map:
        d1, d4 = data_map[1], data_map[4]
        t_stat, p_t = stats.ttest_ind(d1, d4, equal_var=False)
        c_d          = cohens_d(d1, d4)
        ratio, ci_lo, ci_hi = bootstrap_ci(d1, d4)
        ratio_results = {
            "welch_p": p_t, "cohens_d": c_d,
            "ratio": ratio, "ci_lo": ci_lo, "ci_hi": ci_hi
        }
        print(f"    - Welch t-test  : t={t_stat:.4f}  p={p_t:.4e}")
        print(f"    - Cohen's d     : {c_d:.4f}")
        print(f"    - Ratio d4/d1   : {ratio:.2f}x")
        print(f"    - Bootstrap CI  : [{ci_lo:.2f}x, {ci_hi:.2f}x]  (95%, n_boot=10000)")

        # CDF comparison
        plt.figure(figsize=(10, 6))
        colors = plt.cm.RdYlGn_r(np.linspace(0, 1, len(depths)))[::-1]
        for i, d in enumerate(depths):
            label = f"d={d}"
            if d == 1: label += "  (Proposed REST MEC)"
            if d == 4: label += "  (K8s Baseline)"
            sns.ecdfplot(data=data_map[d], label=label, color=colors[i])
        plt.xscale("log")
        plt.title(f"CDF: Control-Plane Latency All Depths\n(Run: {os.path.basename(latest_run)})")
        plt.xlabel("Latency (ms, log scale)")
        plt.ylabel("Cumulative Probability")
        plt.legend()
        plt.grid(True, which="both", ls="--", alpha=0.5)
        plt.tight_layout()
        path_cdf = os.path.join(plots_dir, "cdf_comparison_all.png")
        plt.savefig(path_cdf, dpi=300)
        plt.close()
        print(f"    - [OK]  Saved → {path_cdf}")
    else:
        missing = [d for d in [1, 4] if d not in data_map]
        print(f"    - [SKIP] Missing d={missing}. Run those depths first.")

    # ── run_summary.txt ──────────────────────────────────────────────────
    summary_path = os.path.join(plots_dir, "phase4_summary.txt")
    with open(summary_path, "w") as f:
        f.write("============================================================\n")
        f.write("  PHASE 4 STATISTICAL HARDENING SUMMARY\n")
        f.write("============================================================\n")
        f.write(f"  Run ID       : {os.path.basename(latest_run)}\n")
        f.write(f"  OS           : {os_name}\n")
        f.write(f"  Depths       : {depths}\n")
        f.write(f"  Generated    : {datetime.now().isoformat()}\n")
        f.write("\n  -- NORMALITY --\n")
        for d, p in normality_results.items():
            verdict = "Normal" if p > 0.05 else "Non-Normal"
            f.write(f"    d={d}: p={p:.4e}  {verdict}\n")
        if regression_results:
            f.write("\n  -- REGRESSION --\n")
            f.write(f"    Slope      : {regression_results['slope']:.6f} ms/depth\n")
            f.write(f"    Intercept  : {regression_results['intercept']:.6f} ms\n")
            f.write(f"    R-Squared  : {regression_results['r_squared']:.6f}\n")
            f.write(f"    p-value    : {regression_results['p_value']:.4e}\n")
        if ratio_results:
            f.write("\n  -- RATIO HARDENING (d=1 vs d=4) --\n")
            f.write(f"    Welch p    : {ratio_results['welch_p']:.4e}\n")
            f.write(f"    Cohen's d  : {ratio_results['cohens_d']:.4f}\n")
            f.write(f"    Ratio      : {ratio_results['ratio']:.2f}x\n")
            f.write(f"    95% CI     : [{ratio_results['ci_lo']:.2f}x, {ratio_results['ci_hi']:.2f}x]\n")
        f.write("============================================================\n")
    print(f"\n  [OK]  Saved → {summary_path}")
    print("============================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 4 - Statistical Hardening")
    parser.add_argument("--run-id", type=str, default=None,
                        help="Specific run ID to analyse (default: latest)")
    args = parser.parse_args()
    main(run_id=args.run_id)