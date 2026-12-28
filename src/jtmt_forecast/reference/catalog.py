"""Map of live reference datasets, with PUMA paths bound to a dataset version."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, replace
from pathlib import Path

from jtmt_forecast.jobs.status import ConfigError, InputValidationError

SHAPEFILE_SIDECARS = (".shp", ".shx", ".dbf", ".prj")

DEFAULT_REFERENCE_DATASET_VERSION = "d8cb16d"
KNOWN_REFERENCE_DATASET_VERSIONS = ("722d2c0", "d8cb16d")

# Only the upstream PUMA files that changed between these versions are remapped.
# An older identifier must not silently resolve to the newer files.
VERSIONED_DATASET_PATHS: dict[str, dict[str, str]] = {
    "722d2c0": {
        "adhoc.poly_pumas": "background_files/poly_pumas_v1.shp",
        "adhoc.puma_2030": "background_files/puma2030_fixed.csv",
        "adhoc.puma_2040": "background_files/puma2040_fixed.csv",
        "adhoc.puma_2050": "background_files/puma2050_fixed.csv",
    },
    "d8cb16d": {
        "adhoc.poly_pumas": "background_files/poly_pumas.shp",
        "adhoc.puma_2030": "background_files/puma2030_261224.csv",
        "adhoc.puma_2040": "background_files/puma2040_261224.csv",
        "adhoc.puma_2050": "background_files/puma2050_261224.csv",
    },
}


@dataclass(frozen=True)
class DatasetRef:
    key: str
    relative_path: str
    kind: str
    used_by: tuple[str, ...]
    notes: str = ""
    duplicate_of: str | None = None
    divergent_from: str | None = None


LIVE_DATASETS: tuple[DatasetRef, ...] = (
    DatasetRef("adhoc.urban", "background_files/urban.shp", "shapefile", ("adhoc",)),
    DatasetRef("adhoc.schooldistrict", "background_files/SCHOOLDISTRICT.shp", "shapefile", ("adhoc",)),
    DatasetRef(
        "adhoc.poly_pumas_v1",
        "background_files/poly_pumas_v1.shp",
        "shapefile",
        ("adhoc",),
        notes="Retained 722d2c0 ad-hoc PUMA layer. Runtime uses adhoc.poly_pumas for the declared version.",
        divergent_from="baseline.poly_pumas",
    ),
    DatasetRef(
        "adhoc.poly_pumas",
        "background_files/poly_pumas.shp",
        "shapefile",
        ("adhoc",),
        notes="Ad-hoc PUMA layer for d8cb16d. Version 722d2c0 remaps this key to poly_pumas_v1.shp.",
        divergent_from="baseline.poly_pumas",
    ),
    DatasetRef("adhoc.in_jeru", "background_files/in_jeru.shp", "shapefile", ("adhoc",)),
    DatasetRef("adhoc.subdistrict", "background_files/subdistrict2008.gdb", "filegdb", ("adhoc",)),
    DatasetRef(
        "adhoc.muni_border",
        "background_files/MUNI_border.gdb",
        "filegdb",
        ("adhoc",),
        notes="Identical duplicate of create_forecast_basic/current/background_files/MUNI_border.gdb",
        duplicate_of="baseline.muni_border",
    ),
    DatasetRef(
        "adhoc.jeru_metro",
        "background_files/jeru_metro_jtmt_border_240402.shp",
        "shapefile",
        ("adhoc",),
    ),
    DatasetRef("adhoc.english_names", "background_files/english_names.xlsx", "excel", ("adhoc",)),
    DatasetRef("adhoc.promoteres", "background_files/promoteres.xlsx", "excel", ("adhoc",)),
    DatasetRef(
        "adhoc.age_des_types",
        "background_files/age_des_types.xlsx",
        "excel",
        ("adhoc", "baseline.arab"),
        notes="Root copy used by ad-hoc and Arab growth. Distinct from baseline copy.",
        divergent_from="baseline.age_des_types",
    ),
    DatasetRef(
        "adhoc.forecast_2020",
        "background_files/2020_jtmt_forcast_full_250226.xlsx",
        "excel",
        ("adhoc",),
        notes="Packaged 2020 workbook used when no TAZ_V*.shp is present.",
    ),
    DatasetRef("adhoc.base_2030", "background_files/BaseProjections2030_241029_jtmt.csv", "csv", ("adhoc",)),
    DatasetRef("adhoc.base_2040", "background_files/BaseProjections2040_241029_jtmt.csv", "csv", ("adhoc",)),
    DatasetRef("adhoc.base_2050", "background_files/BaseProjections2050_241029_jtmt.csv", "csv", ("adhoc",)),
    DatasetRef(
        "adhoc.puma_2030",
        "background_files/puma2030_261224.csv",
        "csv",
        ("adhoc",),
        notes="d8cb16d template. Version 722d2c0 remaps this key to puma2030_fixed.csv.",
    ),
    DatasetRef(
        "adhoc.puma_2040",
        "background_files/puma2040_261224.csv",
        "csv",
        ("adhoc",),
        notes="d8cb16d template. Version 722d2c0 remaps this key to puma2040_fixed.csv.",
    ),
    DatasetRef(
        "adhoc.puma_2050",
        "background_files/puma2050_261224.csv",
        "csv",
        ("adhoc",),
        notes="d8cb16d template. Version 722d2c0 remaps this key to puma2050_fixed.csv.",
    ),
    DatasetRef("adhoc.puma_2030_fixed", "background_files/puma2030_fixed.csv", "csv", ("adhoc",)),
    DatasetRef("adhoc.puma_2040_fixed", "background_files/puma2040_fixed.csv", "csv", ("adhoc",)),
    DatasetRef("adhoc.puma_2050_fixed", "background_files/puma2050_fixed.csv", "csv", ("adhoc",)),
    DatasetRef(
        "baseline.poly_pumas",
        "create_forecast_basic/background_files/poly_pumas.shp",
        "shapefile",
        ("baseline",),
        notes="Baseline export PUMA layer. Unchanged by the d8cb16d ad-hoc PUMA update.",
        divergent_from="adhoc.poly_pumas",
    ),
    DatasetRef(
        "baseline.age_des_types",
        "create_forecast_basic/background_files/age_des_types.xlsx",
        "excel",
        ("baseline",),
        divergent_from="adhoc.age_des_types",
    ),
    DatasetRef(
        "baseline.emp_kibolet",
        "create_forecast_basic/background_files/EMP_KIBOLET.gdb",
        "filegdb",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.muni_border",
        "create_forecast_basic/current/background_files/MUNI_border.gdb",
        "filegdb",
        ("baseline",),
        duplicate_of="adhoc.muni_border",
    ),
    DatasetRef(
        "baseline.bntl",
        "create_forecast_basic/current/background_files/BNTL_2022.gdb",
        "filegdb",
        ("baseline",),
        notes="Identical duplicate of create_potential_aprt/background_files/BNTL_2022.gdb",
        duplicate_of="potential.bntl",
    ),
    DatasetRef(
        "baseline.stat_areas",
        "create_forecast_basic/current/background_files/statisticalareas_2020_demography.gdb",
        "filegdb",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.stat_join",
        "create_forecast_basic/current/background_files/stat_join_from_main_to_secondary.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.stat_aprt",
        "create_forecast_basic/current/background_files/מספר דירות לפי אזורים סטטיסטיים.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.cbs_age",
        "create_forecast_basic/current/background_files/cbs_2020_with_age_distribution_type.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.hardi",
        "create_forecast_basic/current/background_files/אוכלוסייה חרדית לפי מחוז, יישוב, ואזור סטטיסטי - 2020.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.jtmt_fix",
        "create_forecast_basic/current/background_files/jtmt_fix_for_cbs_data_2020.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.pop_muni",
        "create_forecast_basic/current/background_files/pop_2020_cbs_muni.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.stat_cbs_cache",
        "create_forecast_basic/current/background_files/stat_cbs_jtmt_2020.xlsx",
        "excel",
        ("baseline",),
        notes="Packaged CBS cache. Skip-if-exists is preserved; writes go to the job workspace.",
    ),
    DatasetRef(
        "baseline.stat_11",
        "create_forecast_basic/current/background_files/stat_11_cbs_2020_with_jtmt_fix.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.taz_not_relevant",
        "create_forecast_basic/current/background_files/taz_not_relevant_for_pop_2020.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.muni_shp",
        "create_forecast_basic/current/background_files/muni_under_JTMT_ITM.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.cbs_students_1",
        "create_forecast_basic/current/background_files/cbs_student_2020_by_muni_1.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.cbs_students_2",
        "create_forecast_basic/current/background_files/cbs_student_2020_by_muni_2.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.cbs_students_3",
        "create_forecast_basic/current/background_files/cbs_student_2020_by_muni_3.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.education",
        "create_forecast_basic/current/background_files/education.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.haredi_not_gov",
        "create_forecast_basic/current/background_files/מוסדות חינוך של המתבדלים _מעובד.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.arab_not_gov",
        "create_forecast_basic/current/background_files/מוסדות_חינוך_270616.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.uni_students",
        "create_forecast_basic/current/background_files/uni_students.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.employ_high_edu",
        "create_forecast_basic/current/background_files/employ_high_edu.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.yeshiva",
        "create_forecast_basic/current/background_files/yeshiva.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.student_dorms",
        "create_forecast_basic/current/background_files/student_dorms.shp",
        "shapefile",
        ("baseline",),
    ),
    DatasetRef(
        "baseline.pre_dis_emp",
        "create_forecast_basic/current/background_files/pre_for_dis_emp_by_taz_v3.xlsx",
        "excel",
        ("baseline",),
    ),
    DatasetRef(
        "arab.palestinian_demo",
        "create_forecast_basic/arab_and_palestinian/background_files/‏‏PalestiniansResults_forecast_zone.xlsx",
        "excel",
        ("baseline.arab",),
        notes="Filename includes RLM marks.",
    ),
    DatasetRef(
        "arab.arab_demo",
        "create_forecast_basic/arab_and_palestinian/background_files/‏‏ArabTAZ_in_jeru_dis_after_jtmt.xlsx",
        "excel",
        ("baseline.arab",),
        notes="Filename includes RLM marks.",
    ),
    DatasetRef(
        "arab.proj_zones",
        "create_forecast_basic/arab_and_palestinian/background_files/proj_zones_pls.shp",
        "shapefile",
        ("baseline.arab",),
    ),
    DatasetRef(
        "arab.palestinian_bld",
        "create_forecast_basic/arab_and_palestinian/background_files/palestinian_bld_area_pcbs_220710.shp",
        "shapefile",
        ("baseline.arab",),
        notes="Reprojected from EPSG:32636 to EPSG:2039.",
    ),
    DatasetRef(
        "arab.taz16",
        "create_forecast_basic/arab_and_palestinian/background_files/ezorey_tnua_600_2015_ITM.shp",
        "shapefile",
        ("baseline.arab",),
    ),
    DatasetRef(
        "arab.kibolet",
        "create_forecast_basic/arab_and_palestinian/background_files/kibolet_with_behind_wall_230709.shp",
        "shapefile",
        ("baseline.arab",),
    ),
    DatasetRef(
        "arab.hh_size_2050",
        "create_forecast_basic/arab_and_palestinian/background_files/hh_size_2050.shp",
        "shapefile",
        ("baseline.arab",),
    ),
    DatasetRef(
        "potential.forecast_2020",
        "create_potential_aprt/background_files/2020_jtmt_forcast_full_240226.xlsx",
        "excel",
        ("potential",),
        notes="Potential uses the 240226 workbook, not the ad-hoc 250226 workbook.",
    ),
    DatasetRef(
        "potential.taz",
        "create_potential_aprt/background_files/TAZ_V4_230518_Published.shp",
        "shapefile",
        ("potential",),
    ),
    DatasetRef(
        "potential.bntl",
        "create_potential_aprt/background_files/BNTL_2022.gdb",
        "filegdb",
        ("potential",),
        duplicate_of="baseline.bntl",
    ),
    DatasetRef(
        "potential.mimoshim",
        "create_potential_aprt/mimoshim_jtmt.xlsx",
        "excel",
        ("potential",),
        notes="Replaces the hardcoded W: path from the original notebook.",
    ),
)


def normalize_reference_dataset_version(version: str) -> str:
    value = str(version).strip()
    if value not in KNOWN_REFERENCE_DATASET_VERSIONS:
        raise ConfigError(
            "reference_dataset_version must be one of "
            f"{KNOWN_REFERENCE_DATASET_VERSIONS}, got {version!r}"
        )
    return value


def _checksum(path: Path) -> str | None:
    if not path.exists() or path.is_dir():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _exists(path: Path, kind: str) -> bool:
    if kind == "filegdb":
        return path.is_dir()
    if kind == "shapefile":
        return all(path.with_suffix(ext).exists() for ext in SHAPEFILE_SIDECARS)
    return path.exists()


@dataclass
class ReferenceCatalog:
    version: str
    root: Path
    datasets: dict[str, DatasetRef] = field(default_factory=dict)

    @classmethod
    def from_root(cls, root: str | Path, version: str) -> "ReferenceCatalog":
        version = normalize_reference_dataset_version(version)
        root = Path(root)
        datasets = {item.key: item for item in LIVE_DATASETS}
        for key, relative_path in VERSIONED_DATASET_PATHS[version].items():
            datasets[key] = replace(datasets[key], relative_path=relative_path)
        return cls(version=version, root=root, datasets=datasets)

    def path(self, key: str) -> Path:
        if key not in self.datasets:
            raise InputValidationError(f"Unknown reference dataset: {key}")
        return self.root / self.datasets[key].relative_path

    def require(self, key: str) -> Path:
        ref = self.datasets[key]
        path = self.path(key)
        if not _exists(path, ref.kind):
            raise InputValidationError(f"Missing reference dataset {key}: {path}")
        return path

    def inventory(self) -> list[dict]:
        rows = []
        for item in LIVE_DATASETS:
            ref = self.datasets[item.key]
            path = self.root / ref.relative_path
            rows.append(
                {
                    "key": ref.key,
                    "path": str(path),
                    "kind": ref.kind,
                    "exists": _exists(path, ref.kind),
                    "used_by": list(ref.used_by),
                    "notes": ref.notes,
                    "duplicate_of": ref.duplicate_of,
                    "divergent_from": ref.divergent_from,
                    "checksum": _checksum(path) if ref.kind != "filegdb" else None,
                }
            )
        return rows
