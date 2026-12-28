"""
FinOpsFlow - Member 4: one command that runs the whole system end to end.

    python src/run_pipeline.py            # run all steps, then build the dashboards
    python src/run_pipeline.py --serve    # ... and open the Streamlit dashboard
    python src/run_pipeline.py --regen    # also regenerate Member 1's raw data

Steps
  1. Member 1  Data collection     src/generate_data.py   (skipped if data/raw already exists)
  2. Member 2  Processing / FOCUS  first script found from MEMBER2_SCRIPTS below
  3. Member 3  Analytics & ML      src/analytics_ml.py
  4. Member 4  Integration tests + static dashboard   src/integration_check.py
  5. Member 4  Streamlit dashboard src/dashboard_app.py  (with --serve)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
RAW = ROOT / "data" / "raw"

# Member 2: put your script's file name here if it's not one of these
MEMBER2_SCRIPTS = ["data_processing.py", "process_data.py", "processing.py", "focus_transform.py",
                   "clean_and_load.py", "clean_data.py", "load_duckdb.py", "member2_processing.py"]


def run(step, script, required=True):
    print(f"\n=== {step}: {script.name} ===")
    t0 = time.time()
    res = subprocess.run([sys.executable, str(script)], cwd=ROOT)
    ok = res.returncode == 0
    print(f"--- {step} {'OK' if ok else 'FAILED'} ({time.time() - t0:.1f}s)")
    if not ok and required:
        sys.exit(f"Pipeline stopped: {step} failed.")
    return ok


def main():
    sys.stdout.reconfigure(line_buffering=True)  # keep our messages in order with the child scripts' output
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--serve", action="store_true", help="launch the Streamlit dashboard at the end")
    ap.add_argument("--regen", action="store_true", help="regenerate Member 1's raw data")
    args = ap.parse_args()

    # 1. Member 1
    if args.regen or not (RAW / "cloud_billing_raw.csv").exists():
        run("Step 1 - Member 1 data collection", SRC / "generate_data.py")
    else:
        print("\n=== Step 1 - Member 1: raw data already present in data/raw (use --regen to rebuild) ===")

    # 2. Member 2
    m2 = next((SRC / s for s in MEMBER2_SCRIPTS if (SRC / s).exists()), None)
    if m2:
        run("Step 2 - Member 2 processing & DuckDB", m2)
    else:
        print("\n=== Step 2 - Member 2: no processing script found in src/ "
              f"(looked for {', '.join(MEMBER2_SCRIPTS)}). "
              "Member 3 will use data/finopsflow.duckdb if present, otherwise its raw-data fallback. ===")

    # 3. Member 3
    run("Step 3 - Member 3 analytics & ML", SRC / "analytics_ml.py")

    # 4. Member 4 integration + static dashboard
    ok = run("Step 4 - Member 4 integration tests", SRC / "integration_check.py", required=False)
    subprocess.run([sys.executable, str(SRC / "make_dashboard_snapshot.py")], cwd=ROOT)

    print("\nOutputs:")
    print("  reports/finopsflow_dashboard.html     static dashboard (open in a browser)")
    print("  reports/figures/05_dashboard_overview.png")
    print("  reports/integration_test_report.md")
    print("  Live dashboard:  streamlit run src/dashboard_app.py")
    if not ok:
        print("\nSome integration checks FAILED - see reports/integration_test_report.md")

    # 5. Streamlit
    if args.serve:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(SRC / "dashboard_app.py")], cwd=ROOT)


if __name__ == "__main__":
    main()
