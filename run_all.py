"""Run the full replication in order. From the repository root:
    python run_all.py
Total run time is about 2 minutes on a standard laptop."""
import subprocess, sys, time
steps = ["code/estimate.py", "code/xai.py", "code/extensions.py", "code/methods2.py", "code/appendix_composition.py"]
for s in steps:
    t0 = time.time(); print(f"--> {s}", flush=True)
    subprocess.run([sys.executable, s], check=True)
    print(f"    done in {time.time() - t0:.0f} s", flush=True)
print("All steps finished. Tables are in tables/, figures in figures/, numerical results in code/*_results.json.")
