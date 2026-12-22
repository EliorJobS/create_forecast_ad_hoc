"""CLI entry point: python -m jtmt_forecast run --job-spec job.json"""

from __future__ import annotations

import argparse
import sys

from jtmt_forecast.config.loaders import load_job_config
from jtmt_forecast.jobs.status import ForecastError, ValidationFailedError
from jtmt_forecast.pipeline.run_job import run_job

EXIT_OK = 0
EXIT_VALIDATION = 2
EXIT_FAILED = 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jtmt-forecast", description="JTMT forecast engine")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run a forecast job")
    run.add_argument("--job-spec", help="JSON or YAML job specification")
    run.add_argument("--excel", help="Legacy inputs_outputs.xlsx compatibility adapter")
    run.add_argument("--job-id")
    run.add_argument("--attempt-id")
    run.add_argument("--workflow")
    run.add_argument("--target-year", type=int)
    run.add_argument("--client-data-folder")
    run.add_argument("--output-root")
    run.add_argument("--work-root")
    run.add_argument("--reference-root")
    run.add_argument("--file-date")
    run.add_argument("--forecast-version")
    run.add_argument("--v-date")
    run.add_argument("--index-with-poten", type=int)
    run.add_argument("--new-taz-made", type=int)
    run.add_argument("--kollim-factor", type=float)
    run.add_argument("--reference-dataset-version")
    run.add_argument("--new-layer-path")
    run.add_argument("--prior-output-root")
    run.add_argument("--storage-backend")
    run.add_argument("--s3-bucket")
    run.add_argument("--s3-prefix")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "run":
        parser.print_help()
        return EXIT_FAILED
    overrides = {
        "job_id": args.job_id,
        "attempt_id": args.attempt_id,
        "workflow": args.workflow,
        "target_year": args.target_year,
        "client_data_folder": args.client_data_folder,
        "output_root": args.output_root,
        "work_root": args.work_root,
        "reference_root": args.reference_root,
        "file_date": args.file_date,
        "forecast_version": args.forecast_version,
        "v_date": args.v_date,
        "index_with_poten": args.index_with_poten,
        "new_taz_made": args.new_taz_made,
        "kollim_factor": args.kollim_factor,
        "reference_dataset_version": args.reference_dataset_version,
        "new_layer_path": args.new_layer_path,
        "prior_output_root": args.prior_output_root,
        "storage_backend": args.storage_backend,
        "s3_bucket": args.s3_bucket,
        "s3_prefix": args.s3_prefix,
    }
    try:
        config = load_job_config(job_spec=args.job_spec, excel_path=args.excel, overrides=overrides)
        run_job(config)
        return EXIT_OK
    except ValidationFailedError as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        return EXIT_VALIDATION
    except ForecastError as exc:
        print(f"job failed: {exc}", file=sys.stderr)
        return EXIT_FAILED
    except Exception as exc:
        print(f"job failed: {exc}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    raise SystemExit(main())
