
"""Run the complete live rainfall-to-geographic-context pipeline."""

from pathlib import Path
import subprocess
import sys
import logging
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).resolve().parents[2]

LOG_DIR = ROOT_DIR / "data" / "processed" / "live" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "live_pipeline.log"

STAGES = [
    (
        "GPM rainfall collection",
        "live_system/collectors/gpm_rainfall_collector.py",
    ),
    (
        "Rainfall processing",
        "live_system/processing/gpm_rainfall_processor.py",
    ),
    (
        "Historical rainfall storage",
        "live_system/storage/rainfall_history_manager.py",
    ),
    (
        "Rainfall feature generation",
        "live_system/risk_integration/rainfall_feature_builder.py",
    ),
    (
        "Live risk context generation",
        "live_system/risk_integration/live_risk_context_builder.py",
    ),
    (
        "Live geographic context generation",
        "live_system/risk_integration/create_live_risk_map.py",
    ),
]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)


def run_stage(stage_name, script_path):
    """Execute one pipeline stage and stop if it fails."""

    full_script_path = ROOT_DIR / script_path

    if not full_script_path.exists():
        raise FileNotFoundError(
            f"Pipeline script not found: {full_script_path}"
        )

    logging.info("=" * 60)
    logging.info("STARTING: %s", stage_name)
    logging.info("Script: %s", script_path)

    result = subprocess.run(
        [sys.executable, str(full_script_path)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.stdout:
        for line in result.stdout.splitlines():
            logging.info("%s", line)

    if result.stderr:
        for line in result.stderr.splitlines():
            logging.warning("%s", line)

    if result.returncode != 0:
        logging.error(
            "FAILED: %s (exit code %s)",
            stage_name,
            result.returncode,
        )
        raise RuntimeError(
            f"Pipeline stopped because '{stage_name}' failed."
        )

    logging.info("SUCCESS: %s", stage_name)


def main():
    start_time = datetime.now(timezone.utc)

    logging.info("\n")
    logging.info("#" * 60)
    logging.info("LIVE RAINFALL PIPELINE STARTED")
    logging.info("UTC start time: %s", start_time.isoformat())
    logging.info("#" * 60)

    try:
        for stage_name, script_path in STAGES:
            run_stage(stage_name, script_path)

    except Exception:
        logging.exception("LIVE PIPELINE FAILED")
        raise

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    logging.info("#" * 60)
    logging.info("LIVE RAINFALL PIPELINE COMPLETED SUCCESSFULLY")
    logging.info("UTC end time: %s", end_time.isoformat())
    logging.info("Total duration: %.2f seconds", duration)
    logging.info("#" * 60)


if __name__ == "__main__":
    main()
