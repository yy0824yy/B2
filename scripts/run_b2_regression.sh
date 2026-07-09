#!/usr/bin/env bash
set -uo pipefail

cd "$(dirname "$0")/.."

set +e
/opt/conda/envs/agent/bin/python scripts/run_b2_regression.py
status=$?
set -e

/opt/conda/envs/agent/bin/python scripts/render_b2_regression_report.py

exit "$status"
