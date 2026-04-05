"""Run all tests and write results to test_results.txt."""
import subprocess
import sys
import os

poc_dir = os.path.dirname(os.path.abspath(__file__))
result = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/", "-v"],
    capture_output=True,
    text=True,
    cwd=poc_dir
)
output = result.stdout + result.stderr
with open(os.path.join(poc_dir, "test_results.txt"), "w") as f:
    f.write(output)
print(output)
sys.exit(result.returncode)
