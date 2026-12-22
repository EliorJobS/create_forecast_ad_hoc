"""2020 baseline rebuild orchestrator. No Jupyter, Papermill, or os.chdir."""

from __future__ import annotations

from jtmt_forecast.baseline.arab_palestinian.orchestrate import run_arab_and_palestinian
from jtmt_forecast.baseline.cbs_cleanup import run_cbs_cleanup
from jtmt_forecast.baseline.context import BaselinePaths
from jtmt_forecast.baseline.employment_2020 import run_employment_2020
from jtmt_forecast.baseline.export_2020 import run_export_2020
from jtmt_forecast.baseline.gov_students import run_gov_students
from jtmt_forecast.baseline.prepare_students import run_prepare_students
from jtmt_forecast.baseline.sa_to_taz import run_sa_to_taz
from jtmt_forecast.jobs.status import StageError
from jtmt_forecast.validation.inputs import validate_layer


def run_baseline_rebuild(catalog, workspace, new_layer_path, output_folder_path, file_date):
    validate_layer(new_layer_path)
    paths = BaselinePaths.from_job(catalog, workspace, new_layer_path, output_folder_path, file_date)
    try:
        run_cbs_cleanup(paths, catalog)
    except Exception as exc:
        raise StageError("baseline.cbs_cleanup", str(exc)) from exc
    try:
        run_sa_to_taz(paths)
    except Exception as exc:
        raise StageError("baseline.sa_to_taz", str(exc)) from exc
    try:
        run_gov_students(paths)
    except Exception as exc:
        raise StageError("baseline.gov_students", str(exc)) from exc
    try:
        run_prepare_students(paths)
    except Exception as exc:
        raise StageError("baseline.prepare_students", str(exc)) from exc
    try:
        run_arab_and_palestinian(paths)
    except Exception as exc:
        raise StageError("baseline.arab_palestinian", str(exc)) from exc
    try:
        run_employment_2020(paths)
    except Exception as exc:
        raise StageError("baseline.employment_2020", str(exc)) from exc
    try:
        taz, hybrid, out_path = run_export_2020(paths)
    except Exception as exc:
        raise StageError("baseline.export_2020", str(exc)) from exc
    return {"taz": taz, "hybrid": hybrid, "workbook": out_path}
