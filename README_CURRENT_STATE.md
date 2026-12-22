# Current State Analysis: `create_forecast_ad_hoc`

**Document type:** Discovery and documentation only.  
**Inspection date:** 2026-12-22  
**Repository branch inspected:** `dev` (working tree).  
**Pipeline execution:** Not run. Notebooks were not executed. No dependencies were installed. No existing files were modified.

This document describes the system as it exists in the repository. Findings are based on source code, notebook cell sources, configuration workbooks, shapefile/GDB metadata, and existing documentation. Where a statement is inferred rather than directly observed, it is labeled as an assumption or a risk.

---

## 1. Executive Summary

### Business purpose

The repository implements the Jerusalem Transportation Master Plan Team (JTMT / צתא״ל) **ad-hoc demographic forecast**. Analysts use it to produce a project-specific forecast of population, households, students, and employment for Traffic Analysis Zones (TAZ) in the Jerusalem metropolitan area, then hand the results to the client for approval and to the modeling team for transport-model coding.

The Hebrew procedure `נוהל הכנת תחזית אד הוק.docx` states that an ad-hoc forecast is prepared for a specific project or area, against a request from an internal or external client, and that the modeling department later replaces the affected TAZ rows in the metropolitan forecast workbook.

### Main capabilities

Verified from `main.ipynb`, `create_forecast_basic/`, `create_potential_aprt/`, and the procedure document:

1. **Optional housing-potential generation** (`create_potential_aprt/create_potential_aprt.ipynb`) that adds LRT-policy, new-construction, and urban-density multiplier polygons to the project index.
2. **Optional 2020 baseline rebuild** (`create_forecast_basic/run_basic.ipynb`) when a new TAZ shapefile named `TAZ_V*.shp` is present in the client `For_approval/Reference_tabels/shp` folder.
3. **Project forecast** (`main.ipynb`) that:
   - spatially joins TAZ polygons to urban, school-district, PUMA, Jerusalem city/metro, subdistrict, and municipality layers;
   - splits project-index attributes across overlapping TAZs by area;
   - applies realization, risk, and employment-fill factors for a target year (2030, 2040, or 2050);
   - computes housing, population, students, yeshiva/kollel students, employment, and labor-force fields;
   - exports client-approval files and model files (`BaseProjections`-style project scenario CSV and PUMA CSV).
4. **Post-run QA** via `project_scenario_checks.py` and a separate PUMA validator notebook (`puma_checker.ipynb`).
5. **Ad-hoc map comparison** (`add_results_to_geo.ipynb`) for a specific past project; this notebook is not part of the main chain.

### Current architecture and execution model

The system is a **Windows-oriented, notebook-orchestrated, file-based GIS pipeline**. There is no application server, database, queue, or API.

- Configuration lives in Excel (`inputs_outputs.xlsx`) and in hardcoded paths.
- Spatial reference data live as shapefiles and Esri File Geodatabases inside the repository and on a Windows `W:` / `\\FILE-SRV\` share.
- Client project data live outside the repository under a path stored in `inputs_outputs.xlsx`.
- Execution is interactive Jupyter, or Papermill for the baseline chain.
- Intermediate state is passed through the filesystem (`Intermediates/`, dated Excel files) and through notebook kernel globals (`%run` / `run_step`).
- Concurrent isolated jobs are not supported: notebooks change the process working directory, write shared intermediate folders, and use dated filenames based on `today()`.

```mermaid
flowchart TD
    cfg[inputs_outputs.xlsx] --> main[main.ipynb]
    client[Client For_approval folder on W:] --> main
    bg[Repo background_files] --> main
    main --> approval[Client For_approval outputs]
    main -->|TAZ_V*.shp present| basic[create_forecast_basic/run_basic.ipynb]
    basic --> current[current/run_current.ipynb]
    current --> arab[arab_and_palestinian chain]
    current --> y2020[2020_jtmt_forcast_full_*_with_taz_changes.xlsx]
    y2020 --> main
    packaged[background_files/2020_jtmt_forcast_full_250226.xlsx] -->|no new TAZ layer| main
    pot[create_potential_aprt.ipynb] -.->|optional pre-step| client
```

---

## 2. Repository Structure

### Size overview

| Scope                                         | Size    | Notes                                                                        |
| --------------------------------------------- | ------- | ---------------------------------------------------------------------------- |
| Entire workspace including `.venv` and `.git` | ~914 MB | Matches the “approximately 1 GB” description                                 |
| Source + data, excluding `.venv` and `.git`   | ~316 MB | Runtime-relevant tree                                                        |
| `.venv`                                       | ~482 MB | Local environment; gitignored                                                |
| `.git`                                        | ~112 MB | History; not inspected beyond recent commit subjects                         |
| `create_forecast_basic/`                      | ~180 MB | Baseline rebuild code and reference data                                     |
| `create_potential_aprt/`                      | ~99 MB  | Potential notebook and duplicated building GDB                               |
| Root `background_files/`                      | ~40 MB  | Layers and packaged 2020 / BaseProjections / PUMA files used by `main.ipynb` |

Almost all of the ~316 MB data/source tree is **tracked in Git**, including File Geodatabases, shapefiles, Excel workbooks, and ArcGIS lock files. Git LFS is not used.

### Relevant directory tree

```
create_forecast_ad_hoc/
├── main.ipynb                          # Primary orchestrator
├── global_functions.py                 # Loaders, index split, archive/zip, layer validation
├── project_scenario_checks.py          # Final-output QA checks
├── inputs_outputs.xlsx                 # Run configuration
├── add_results_to_geo.ipynb            # Standalone map post-process (hardcoded W: paths)
├── puma_checker.ipynb                  # Standalone PUMA/BaseProjection validator
├── requirements.txt
├── DESIGNER_GUIDE.md
├── ONE_SCRIPT_RUN.md                   # Proposed runner; run_all.py is not in the repo
├── README.md                           # Empty
├── נוהל הכנת תחזית אד הוק.docx         # Hebrew operating procedure
├── background_files/                   # Layers and packaged forecasts used by main
├── create_forecast_basic/
│   ├── run_basic.ipynb / run_basic.py
│   ├── notebook_runner.py
│   ├── global_functions.py             # Second copy of shared helpers
│   ├── meta_data_create_forecast_basic.xlsx
│   ├── background_files/               # Baseline spatial/tabular reference data
│   ├── current/                        # 2020 baseline notebooks and data
│   │   ├── run_current.ipynb
│   │   ├── *.ipynb                     # CBS, students, employment, export
│   │   ├── background_files/
│   │   ├── Intermediates/              # gitignored; empty except README
│   │   └── Monitoring/                 # gitignored; empty except README
│   └── arab_and_palestinian/
│       ├── run_arab_and_palestinian.ipynb
│       ├── *.ipynb
│       ├── background_files/
│       └── Intermediates/              # gitignored; empty except README
└── create_potential_aprt/
    ├── create_potential_aprt.ipynb
    ├── inputs_outputs.xlsx
    ├── mimoshim_jtmt.xlsx
    ├── mimoshim_jeru.xlsx
    └── background_files/               # Includes a second copy of BNTL_2022.gdb
```

### Responsibility of major directories

| Path                                                           | Responsibility                                                                   | Source / input / reference / output                  |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------- | ---------------------------------------------------- |
| Repository root                                                | Ad-hoc forecast orchestration, shared helpers, run config, QA                    | Source + config                                      |
| `background_files/`                                            | Layers and packaged 2020 / BaseProjections / PUMA files consumed by `main.ipynb` | Reference data                                       |
| `create_forecast_basic/`                                       | Rebuild the 2020 TAZ baseline when a new TAZ layer is supplied                   | Source + reference                                   |
| `create_forecast_basic/current/`                               | CBS cleanup, SA-to-TAZ conversion, students, employment, 2020 export             | Source + reference                                   |
| `create_forecast_basic/arab_and_palestinian/`                  | Palestinian and Arab demographic growth used by the 2020 rebuild                 | Source + reference                                   |
| `create_potential_aprt/`                                       | Optional generation of potential housing in the project index                    | Source + reference                                   |
| Client `W:\Projects\...\תחזיות_דמוגרפיות\`                     | Project TAZ, index table/polygons, and all run outputs                           | Input + generated output; **not in this repository** |
| `create_forecast_basic/current/Intermediates` and `Monitoring` | Runtime scratch                                                                  | Generated; gitignored; currently empty               |
| `.venv/`                                                       | Local Python environment                                                         | Not part of the application                          |

### Separation of source, input, reference, and output

- **Source code:** 7 Python modules, 24 notebooks (including 3 Papermill `*_output.ipynb` files), plus documentation.
- **Run configuration:** `inputs_outputs.xlsx` (root) and `create_potential_aprt/inputs_outputs.xlsx`.
- **Packaged reference data:** shapefiles, GDBs, Excel, and CSV under the three `background_files/` trees.
- **Project inputs:** expected on the client share, not in Git: `tochnit_check.gdb`, `gvul_index.shp` / `gvul_index_with_ponten.shp`, and `index_format_for_creating_forecast_jtmt_input_{version}_{v_date}[_with_poten_jtmt].xlsx`.
- **Generated outputs:** written to the client folder (`For_approval/`, client root). The repository itself currently holds no project forecast outputs. Packaged CSVs in root `background_files/` are **reference baselines** for the transport model, not outputs of the last local run.

### Largest directories and files

| Path                                                                                                    | Approx. size | Purpose                                                                                    | Required at runtime?                                                             |
| ------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| `create_forecast_basic/current/background_files/BNTL_2022.gdb`                                          | 96 MB        | Building footprints (`BLDG_Clip`, `POI_BLDG_Clip`) used to allocate CBS population to TAZs | Yes, when the 2020 baseline is rebuilt                                           |
| `create_potential_aprt/background_files/BNTL_2022.gdb`                                                  | 96 MB        | Same building GDB, duplicated for the potential notebook                                   | Yes, only if potential is generated                                              |
| `create_forecast_basic/current/background_files/statisticalareas_2020_demography.gdb`                   | ~16 MB+      | CBS 2020 statistical areas                                                                 | Yes, for `fix_cbs_data_230717.ipynb`                                             |
| `background_files/MUNI_border.gdb` and `create_forecast_basic/current/background_files/MUNI_border.gdb` | ~20 MB each  | Municipality boundaries; duplicated                                                        | Yes for `main.ipynb` and CBS prep                                                |
| `background_files/GIS_jtmt_forcast_v_3_2_Published.gdb`                                                 | several MB   | Older V3 TAZ / index GDB                                                                   | **Not referenced by current Python/notebook sources**; likely leftover reference |
| `create_forecast_basic/background_files/parking_abm.gdb`                                                | 1.4 MB       | Parking/ABM attributes                                                                     | **Not referenced by current sources**                                            |
| `background_files/2020_jtmt_forcast_full_250226.xlsx`                                                   | 1.5 MB       | Packaged 2020 baseline used when no new TAZ layer is supplied                              | Yes for the default `main.ipynb` path                                            |
| `create_forecast_basic/current/background_files/education.dbf`                                          | 4.3 MB       | School institutions                                                                        | Yes for `prepare_students.ipynb`                                                 |
| Root `background_files/BaseProjections{2030,2040,2050}_241029_jtmt.csv`                                 | ~100 KB each | Model base projections; 905 TAZ rows                                                       | Yes                                                                              |
| Root `background_files/puma{2030,2040,2050}_fixed.csv`                                                  | ~17 KB each  | Model PUMA assignment; 905 TAZ rows                                                        | Yes                                                                              |

### Files present but not part of the live chain

Verified by searching notebook and Python sources:

- `create_forecast_basic/current/emp_current_year_backup.ipynb`
- `create_forecast_basic/current/emp_current_year_with_split_by_bld.ipynb`
- `create_forecast_basic/current/Determining_type_of_age_distribution_230719.ipynb` (commented out in `run_current.ipynb` cell 11)
- `create_forecast_basic/current/background_files/education.ipynb` (offline education-layer builder; writes to `W:\Data\GIS\...`)
- `create_forecast_basic/meta_data_create_forecast_basic.xlsx` lists a `future/` tree (`JTMT` / `iplan` / `bau` scenarios). **That directory is not in this repository.**
- `ONE_SCRIPT_RUN.md` describes `run_all.py`. **That script is not in this repository.**
- `puma_checker.ipynb` CONFIG points at files that are **not in this repository** (`outputs/puma2050_260310_jtmt_09_proposed.csv`, `background_files/BaseProjections2050_260310_jtmt_09.csv`, `background_files/TAZ_V4_241103_with_geo_info.shp`).

### Areas that could not be fully inspected

- Client project folders on `W:\Projects\...` (not mounted in this workspace).
- Full attribute tables and geometries of large GDBs (layer names and selected schemas were read; full dumps were not loaded).
- Git history beyond recent commit subjects.
- `.venv` internals, except installed package versions.
- ArcGIS Pro projects mentioned by the procedure (not in the repo).
- The geo-enriched TAZ shapefile used by the last recorded Papermill run (`TAZ_V4_241103_with_geo_info.shp`) is referenced in `*_output.ipynb` files but is **not stored in this repository**.

---

## 3. Technology Stack

### Languages and versions

| Item              | Evidence                                                                                                                                                                                                                                                                                                                   |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Python            | Notebook metadata records 3.9.13, 3.11.5, 3.13.4, 3.13.5, 3.14.0, and 3.15.3. The local `.venv` is Python 3.15.3. `ONE_SCRIPT_RUN.md` asks for 3.10+. The procedure refers to a conda env created from `environment.yml` under `W:\Data\Forecast\Tools\environment_setup`. **No `environment.yml` is in this repository.** |
| Jupyter notebooks | Primary implementation language                                                                                                                                                                                                                                                                                            |
| Markdown / Word   | `DESIGNER_GUIDE.md`, `ONE_SCRIPT_RUN.md`, Hebrew procedure                                                                                                                                                                                                                                                                 |

There is no pinned Python version file (`.python-version`, `runtime.txt`, or conda lock).

### Python dependencies

From committed `requirements.txt` (working tree also has uncommitted comments and a `sys_platform == "win32"` marker on `pywin32`):

| Package                           | Declared | Purpose in this repo                                           |
| --------------------------------- | -------- | -------------------------------------------------------------- |
| `pandas<3`                        | Yes      | Tabular transforms, Excel/CSV I/O                              |
| `geopandas`                       | Yes      | Spatial joins, overlays, shapefile I/O                         |
| `fiona`                           | Yes      | GDB layer listing and some shapefile writes                    |
| `papermill`                       | Yes      | Headless execution of the baseline chain                       |
| `openpyxl`                        | Yes      | Excel read/write                                               |
| `ipykernel`, `jupyter`, `ipython` | Yes      | Interactive notebook execution; `run_step` uses IPython `%run` |
| `pyyaml`                          | Yes      | **No import found** in Python or notebook sources              |
| `pywin32`                         | Yes      | **No import found** in Python or notebook sources              |

Used but **not declared** in `requirements.txt`:

| Package            | Where used                                                               |
| ------------------ | ------------------------------------------------------------------------ |
| `pyogrio`          | `global_functions.validate_layer`                                        |
| `shapely`          | Indirectly via GeoPandas; also imported in `create_potential_aprt.ipynb` |
| `pyproj`           | CRS handling via GeoPandas                                               |
| `nbformat`         | `notebook_runner.py`                                                     |
| `numpy`            | `create_potential_aprt.ipynb`, `puma_checker.ipynb`                      |
| `folium`, `branca` | `add_results_to_geo.ipynb`, `create_potential_aprt.ipynb`                |
| `matplotlib`       | `create_potential_aprt.ipynb`                                            |

Local `.venv` versions observed (not a project lockfile): pandas 2.3.3, geopandas 1.2.1, fiona 1.10.1, papermill 2.7.0, pyogrio 0.13.0, shapely 2.2.0, pyproj 3.8.0.

GDAL is an implicit native dependency of Fiona/GeoPandas. `requirements.txt` notes a macOS Homebrew GDAL install path.

### GIS libraries and tools

- GeoPandas / Fiona / pyogrio / Shapely for all in-repo spatial work.
- Esri shapefile and File Geodatabase as the storage formats.
- Analyst workflow, per the procedure, also uses **ArcGIS Pro** for TAZ splitting and index polygon editing. ArcGIS is not invoked from Python.
- `folium` is used only by the standalone visualization notebooks.

### External services and databases

- **No application database.**
- **No HTTP APIs** in the forecast chain.
- **Windows file shares:** `W:\Projects\...`, `W:\Data\Forecast\Tools\create_forecast_ad_hoc\...`, `\\FILE-SRV\Jtmt\projections_team\...`.
- `education.ipynb` mentions OSM geocoding as part of an offline layer-build process; that notebook is not in the live chain.

### Operating system requirements

The live operating model is **Windows**:

- Drive-letter paths (`W:\...`) and UNC paths (`\\FILE-SRV\...`).
- Backslash path construction (`r'{}\folder'.format(...)`).
- Procedure and `ONE_SCRIPT_RUN.md` use `.venv\Scripts\...`.
- `inputs_outputs.xlsx` currently stores a `W:\Projects\...` client folder.
- Hebrew filenames and right-to-left marks appear in data files; `main.ipynb` cell 11 strips `\u200f` / `\u200e` from filenames.

The working tree `requirements.txt` comments that `pywin32` can be skipped on macOS/Linux, and a local macOS `.venv` exists. That does **not** make the pipeline portable: client data and several notebooks still require Windows shares.

---

## 4. Execution Workflow

### Entry points

| Entry point                                         | Role                                                                                                       | Interactive?                          |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| `main.ipynb`                                        | Primary ad-hoc forecast                                                                                    | Yes, unless wrapped by Papermill      |
| `create_potential_aprt/create_potential_aprt.ipynb` | Optional potential index                                                                                   | Yes; hardcoded `W:` path for mimoshim |
| `create_forecast_basic/run_basic.ipynb`             | Rebuild 2020 baseline; normally called from `main.ipynb`                                                   | Papermill from `main`, or manual      |
| `puma_checker.ipynb`                                | Post-process PUMA QA                                                                                       | Yes; paths edited in CONFIG           |
| `add_results_to_geo.ipynb`                          | Compare scenario maps for one past project                                                                 | Yes; hardcoded `W:` paths             |
| Manual `%run` of chain notebooks                    | Supported via `load_last_run_params()` after `main` has saved `create_forecast_basic/last_run_params.json` | Yes                                   |

`main.ipynb` is the only orchestrator that produces the ad-hoc deliverables.

### Manual steps required from the analyst

From the Hebrew procedure and `main.ipynb`:

1. Copy the project template `תחזיות_דמוגרפיות` into the project work folder on `W:\Projects\...`.
2. Build the index table and non-overlapping index polygons (`gvul_index`).
3. Optionally run potential generation.
4. Prepare the TAZ layer. If TAZ geometry changed, place `TAZ_V*.shp` (with geo attributes) in `For_approval/Reference_tabels/shp`, and copy the analysis TAZ into `tochnit_check.gdb` layer `TAZ_211028_V3_Published_with_client_changes`. Fill `Taz_num`, `Name_hebre`, `main_sector`, `classification_name`, `Student_by_Classrooms`.
5. Edit `inputs_outputs.xlsx`: client folder, scenario name, `v_date`, `index_with_poten`, `new_taz_made`, `kollim_factor`, target year.
6. Run `main.ipynb` in the project conda/venv kernel, with the working directory at the repository root.
7. Review For_approval files, checks report, and totals; send to the client; pass model CSVs to the modeling team.

### End-to-end data flow

```mermaid
flowchart TD
    A[Read inputs_outputs.xlsx] --> B[Load TAZ from client tochnit_check.gdb]
    B --> C[Representative-point spatial joins to background layers]
    C --> D[Export taz_for_approval shapefile and optional new_taz shapefile]
    D --> E{TAZ_V*.shp in client shp folder?}
    E -->|yes| F[validate_layer then Papermill run_basic]
    F --> G[2020_jtmt_forcast_full_YYMMDD_with_taz_changes.xlsx]
    E -->|no| H[Load packaged 2020_jtmt_forcast_full_250226.xlsx]
    G --> I[Load index polygons and index Excel]
    H --> I
    I --> J[split_index_by_taz overlay]
    J --> K[Apply year realization, risk, fill factors]
    K --> L[Population, students, yeshiva, employment, HH]
    L --> M[DISTRICT / PUMA assignment]
    M --> N[For_approval Excel, summary, shapefile zip]
    N --> O[PUMA CSV and project_scenario CSV]
    O --> P[project_scenario_checks]
```

### Baseline rebuild order

When `main.ipynb` cell 35 finds `TAZ_V*.shp`:

```mermaid
flowchart TD
    rb[run_basic.ipynb] --> rc[current/run_current.ipynb]
    rc --> wipe1[Delete current/Intermediates except README]
    wipe1 --> cbs[fix_cbs_data_230717.ipynb]
    cbs --> sa[from_sa_cbs_to_ta_jtmt.ipynb]
    sa --> gov[create_gov_student_num_by_muni.ipynb]
    gov --> prep[prepare_students.ipynb]
    prep --> arab[run_arab_and_palestinian.ipynb]
    arab --> p1[palestinian_from_demo_230622.ipynb]
    p1 --> p2[arab_growth_till_2050_from_demo_230618.ipynb]
    p2 --> p3[230709_arab_growth_vs_kibolt.ipynb]
    p3 --> emp[emp_current_year.ipynb]
    emp --> stu[students_current_year.ipynb via %run]
    stu --> exp[add_geo_info_and_export.ipynb]
    exp --> out[2020_jtmt_forcast_full_YYMMDD_with_taz_changes.xlsx]
```

`run_current.ipynb` cell 9 skips `fix_cbs_data_230717.ipynb` if `current/background_files/stat_cbs_jtmt_2020.xlsx` already exists.

`emp_current_year.ipynb` cell 10 runs `students_current_year.ipynb` with `%run`. That notebook is therefore part of the live chain even though `run_current.ipynb` does not name it.

### Stage dependencies

| Stage                 | Depends on                                                                                                     | Produces                                                  |
| --------------------- | -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Potential (optional)  | Client index, TAZ GDB, LRT/new_bld/urban_density layers, BNTL buildings, `mimoshim_jtmt.xlsx`                  | `gvul_index_with_ponten.shp` and `*_with_poten_jtmt.xlsx` |
| `main` geo enrichment | Client TAZ GDB + root `background_files`                                                                       | Enriched `forecast` GeoDataFrame; approval shapefiles     |
| Baseline rebuild      | `TAZ_V*.shp` with `Taz_num`, `main_secto`, `Muni_Heb`, plus commuting / employment-mix / geo fields used later | Dated 2020 Excel in client `Reference_tabels`             |
| Index split           | Index polygons + Excel + TAZ polygons                                                                          | TAZ-level plan increments                                 |
| Forecast math         | 2020 fields, `age_des_types.xlsx`, `promoteres.xlsx`, target year                                              | Full `forecast` table                                     |
| Model export          | Packaged BaseProjections and PUMA CSVs for the chosen year                                                     | Client-root CSVs                                          |
| Checks                | Final project scenario, base projection, 2020 full table, approval `forecast`                                  | Checks Excel; ERROR failures raise                        |

### Important execution details

- `main.ipynb` cell 6 uses `os.getcwd()` as the repository root. The notebook must be started from the repo root.
- Cell 36 calls `os.chdir(create_forecast_basic)` before Papermill. Later cells continue to use the `cwd` variable captured in cell 6, so most absolute paths still resolve. Relative-path code after that point is fragile.
- `file_date` is `pd.Timestamp.today().strftime('%y%m%d')` (`main.ipynb` cell 3). Re-running on another calendar day changes output names and the expected rebuilt 2020 filename.
- If the baseline rebuild succeeds, cell 36 loads `2020_jtmt_forcast_full_{file_date}_with_taz_changes.xlsx`. The rebuild writes that name using **its own** `today()` in `add_geo_info_and_export.ipynb` cells 17 and 19. A run that crosses midnight can fail to find the file.
- `find_geographic_layers` uses only `matching_files[0]` (`main.ipynb` cell 36). If more than one `TAZ_V*.shp` exists, which file is used depends on directory listing order.

---

## 5. Business Logic

### 5.1 Core forecasting approach in `main.ipynb`

The ad-hoc forecast is **not** a full metropolitan re-forecast. It:

1. Takes the project TAZ layer.
2. Adds current (2020) housing, population, students, and non-following employment.
3. Adds plan increments from the index, scaled by realization and risk.
4. Converts housing to population with catalog household size and age shares.
5. Recomputes students, education employment, household-following employment, and labor-force fields.
6. Writes the project TAZ rows over the packaged BaseProjections / PUMA files (`delete_and_add_by_TAZ` in `global_functions.py`).

TAZs that are not in the project layer keep their packaged BaseProjection values. `project_scenario_checks.check_unchanged_vs_base` enforces that rule.

### 5.2 Spatial joins and TAZ geography (`main.ipynb` cells 14–27)

- TAZ polygons are converted to representative points (`make_point` in `global_functions.py`).
- Point-in-polygon joins attach `Urban`, `SCHOOLDIST`, PUMA fields (`poly_puma`, `F3`, `F2`, `F1`), `in_jerusal`, subdistrict `ENG_NAME_nafa`, municipality fields, and `jeru_metro`.
- Municipality join is skipped for `main_sector == "Palestinian"` (cell 20).
- Derived flags:
  - `in_jerusalem_metropolin = 1`, then `0` where `jeru_metro == 0`
  - `yosh = 1` where `zonetype == "Judea and Samaria"`
  - `jerusalem_city` from `in_jerusal` yes/no
  - `REGION = 1`, `slope = 1` (constants)
- PUMA by sector (cell 23):
  - `U_Orthodox` → `F2`
  - `Jewish` → `F3`
  - `Arab` and `arabs_behined_seperation_wall` → `F1`
- Later (cells 66–67):
  - DISTRICT rules by sector and Jerusalem city/metro
  - PUMA forced to 999 if PUMA is 0, population is 0, sector is Palestinian, or `jeru_metro == 0`
  - DISTRICT forced to 999 if population is 0; default DISTRICT is 999

**Field-name note:** `main.ipynb` uses `main_sector`. The baseline chain and shapefile DBF use `main_secto` (10-character shapefile truncation). `main.ipynb` loads the TAZ from a File Geodatabase, which can keep the longer name. Stored notebook output shows pyogrio laundering `main_sector` to `main_secto` on shapefile write.

### 5.3 Index split (`global_functions.split_index_by_taz`, `main.ipynb` cells 47 and 51)

Verified algorithm:

1. Overlay index polygons with TAZ polygons.
2. Keep an intersection if it is more than `min_prec` (0.05) of the index polygon **or** more than 90% of the TAZ.
3. Renormalize remaining shares so each index `id` sums to 1 (`share_used`).
4. Multiply split columns by `share_used`.

Split columns: `add_uni_dorms`, `add_old_age_home`, `add_aprt`, land-use m² fields, employment fields, `Classrooms`, `add_uni_students`.

The root implementation differs from `create_forecast_basic/global_functions.split_index_by_taz`: the root version uses `keep_geom_type=False`, records `*_before_split`, and warns on non-numeric values. The baseline copy does not.

The Hebrew procedure says index polygons **must not overlap**. The code does not check that rule.

### 5.4 Realization, risk, and employment conversion (`main.ipynb` cell 51)

Target year comes from `inputs_outputs.xlsx` row index 6. Current file value: `2040`.

Realization sum:

- 2050: `F2025+F2030+F2035+F2040+F2045+F2050`
- 2040: `F2025+F2030+F2035+F2040`
- 2030: `F2025+F2030`

Housing, classrooms, old-age homes, university students, and dorms:

`value * precent_till_tar_year * Risk_factor`

Land-use m² and declared employment:

`value * Risk_factor * emp_fill_factor * precent_till_tar_year`

Then:

`add_emp_{category} = emp_{category} + {category}_m2 / m2_{category}_to_emp`

Coefficients are read **by row position** from `background_files/promoteres.xlsx`, not by key. Current values:

| Key                                                                                 | Value                      | Use                                             |
| ----------------------------------------------------------------------------------- | -------------------------- | ----------------------------------------------- |
| Industry / Commerce / Business / Public / Agriculture share of following employment | 0 / 0.55 / 0.20 / 0.25 / 0 | Split `emp_okev`                                |
| `precent_emp_per_hh`                                                                | 0.1                        | `emp_okev = aprt * 0.1`                         |
| m² per employee: Industry / Commerce-Hotel / Business / Public / Tourism            | 54 / 33 / 25 / 25 / 100    | Convert floor area to jobs                      |
| `old_age_home_fill`                                                                 | 1.5                        | Persons per old-age unit                        |
| `uni_student_dorm_fill`                                                             | 3                          | Persons per dorm unit                           |
| `emp_education_per_student`                                                         | 9                          | Students per education employee (`student / 9`) |
| uni / yeshiva employment factors                                                    | 0.1 / 0.1                  | Multiplied, not divided                         |

### 5.5 Population, students, yeshiva, employment in `main.ipynb` cells 54–64

Population from housing:

- `aprt = aprt_20 + add_aprt`
- `pop_without_dorms_yeshiva = aprt * hh_size`
- Age-share columns from `age_des_types.xlsx` joined on `classification_name` are multiplied by that population.

Student demand (cell 54), using age shares **before** they are converted to counts in the same cell — the demand formula uses `pop_0`, `pop_5`, `pop_10`, `pop_15` after the merge with `age_des_types`, then:

`student_demand_pre = pop_0/5*2 + pop_5 + pop_10 + pop_15/5*3 + pop_0/5*3*0.5`  
`student_demand = student_demand_pre * pop_without_dorms_yeshiva`

**Verified sequencing risk:** cell 54 computes `student_demand` and **then** multiplies the age-share columns by population. Demand therefore uses catalog shares, then scales by population. This is consistent only because the multiplication happens after the demand lines.

Students (cells 56–57):

- Fill only the gap versus 2020 students; never reduce below 2020.
- If `Student_by_Classrooms == 1`, `student = Classrooms * 30` (the assignment is written twice).

University:

- `student_dorms = add_uni_dorms * uni_student_dorm_fill + student_dorms_20`
- `uni_students = uni_students_20 + add_uni_students`

Yeshiva / kollel (cells 59–61):

- Default: `student_yeshiva_and_kollim_20 * 1.15`
- If `kollim_factor > 0`, replace with a male-population estimate using age-band weights 0.8 / 0.65 / 0.30 / 0.20 and factor 0.5. Current config has `kollim_factor = 0`.

Employment (cell 63):

- Education jobs = students/9 + uni_students*0.1 + yeshiva*0.1
- Existing `emp_not_okev_20` is split 0% industry, 50% commerce/hotel, 50% business (comments call this an estimate)
- `agri = 0`
- `Public = add_emp_Public` only
- Following employment `emp_okev = aprt * 0.1`, then split by the household-share coefficients
- `total_emp` sums industry, commerce/hotel, business, public, education, agriculture

Households and population add-ons:

- Dorm residents added to `pop`, with 60% to `pop_20` and 40% to `pop_25`
- `hh = aprt + student_dorms / uni_student_dorm_fill`
- Old-age residents added entirely to `pop` and `pop_75up`; `hh` increases by `add_old_age_home`
- Yeshiva/kollel added as 1 person and 1 household each; 70% to `pop_15`, 30% to `pop_20` (cell 64)

Labor force (cell 63), hardcoded participation rates, 50/50 sex split:

| Sector                                   | Work-age F/M | Under-age F/M | Over-age F/M | Employment rate |
| ---------------------------------------- | ------------ | ------------- | ------------ | --------------- |
| U_Orthodox                               | 0.75 / 0.44  | 0.07 / 0.09   | 0.05 / 0.09  | 0.95            |
| Jewish                                   | 0.84 / 0.87  | 0.20 / 0.15   | 0.05 / 0.09  | 0.96            |
| Arab and `arabs_behined_seperation_wall` | 0.23 / 0.78  | 0.20 / 0.15   | 0.05 / 0.09  | 0.98            |

These rates **differ** from the 2020 baseline rates in `emp_current_year.ipynb` cells 31–33. Palestinian TAZs are not assigned `pop_emp` in `main.ipynb`.

### 5.6 BaseProjections and PUMA export (`main.ipynb` cells 80–85)

- Loads all three years of BaseProjections and PUMA CSVs, then selects by year.
- `AGG_TAZ = Taz_num // 100` if `Taz_num < 7001`, else `Taz_num // 10`.
- PUMA file: `delete_and_add_by_TAZ(forecast, puma)`.
- Project scenario: rename internal columns to BaseProjections names (`main_sector`→`sector`, `hh`→`hh_total`, `pop_0`→`age0_4`, `student_yeshiva_and_kollim`→`UO_Hi_Ed`, and so on), then replace matching TAZ rows in the packaged base projection.
- Output names:
  - `{file_date}_puma{year}_V4ֹ_{forecast_version}.csv` — the character after `V4` is a Hebrew punctuation mark (`ֹ`, U+05B9), not an ASCII underscore.
  - `{file_date}_project_scenario{year}_V4_{forecast_version}.csv`

### 5.7 2020 baseline rebuild logic

#### CBS cleanup — `fix_cbs_data_230717.ipynb`

- Loads statistical areas, apartment counts, main-to-secondary STAT mapping, CBS age/classification workbook, ultra-Orthodox shares, and JTMT correction polygons.
- Assigns municipality by representative point.
- Applies staged corrections (`fix_pop`, `fix_aprt`, `fix_class`) that can rebuild population from apartments, delete CBS values, or rebuild apartments from population and catalog household size.
- Hardcoded East Jerusalem group targets (cell 70): `akev=55000`, `Shuafat=75000`, `east_jeru_left=0`.
- Arab household-size correction if observed size is outside 0.8–1.2 of catalog size (cell 109).
- Drops STAT 5526 and 9975 on export.
- Writes `stat_cbs_jtmt_2020.xlsx`. Commented/markdown cells still contain `\\FILE-SRV\...` export paths.

#### SA to TAZ — `from_sa_cbs_to_ta_jtmt.ipynb`

- Building volume proxy: `bld_m3 = int(HEIGHT/3) * int(area)`, with HEIGHT fallback `HI_PNT_Z - HT_LAND`.
- Mixed-use buildings (`USG_CODE == 7600`) are kept (cell 20 comment: better to keep extra buildings than drop them).
- Allocates STAT population and apartments to TAZs by building-volume share.
- Drops STAT–TAZ shares ≤ 1% except TAZ 2001 (cell 38).
- STAT polygons flagged `type_stat == 'in_taz'` are assigned 100% by point-in-TAZ.
- Palestinian TAZs are excluded from the building join (cell 28).
- Writes `Intermediates/taz_with_pop_info.xlsx`.

#### Students — `prepare_students.ipynb` and `students_current_year.ipynb`

`prepare_students.ipynb`:

- Joins `education.shp` institutions to non-Palestinian TAZs.
- Maps school sector 1/2/3 to Arab / ultra-Orthodox / Jewish elementary-middle-high counts.
- Demand: `pop_5/5*4 + pop_10 + pop_15/5*3`.
- Hardcoded missing-student additions (cell 41): Beitar Illit 3000, Modiin Illit 10000, Jerusalem ultra-Orthodox 20000, Jerusalem Arab 5000, distributed by unmet demand.
- Also writes kollel demand using the same age weights later reused in `main.ipynb`.

`students_current_year.ipynb` (run from employment notebook):

- Adds unregistered Haredi and Arab students.
- Adds university campuses and yeshiva/seminar dorm populations.
- Kollel top-up only for `U_Orthodox` when demand exceeds observed yeshiva students.
- Education employment factor is **recomputed** from a Jerusalem Jewish education-employment total of `51.1 * 1000` (cells 71–74), citing a Jerusalem Institute yearbook. This is a different method from `main.ipynb`, which uses the constant 9 from `promoteres.xlsx`.
- Requires `Muni_Heb` on the TAZ layer (`validate_layer` documents this).

`create_gov_student_num_by_muni.ipynb` writes `gov_muni_students.xlsx`, but no current notebook reads that file. It appears unused by the live chain.

#### Palestinian and Arab growth — `arab_and_palestinian/`

- Palestinian 2020–2050 population is allocated by overlaying Palestinian built-up area (source CRS EPSG:32636, reprojected to 2039), Palestinian TAZs, and demographer projection zones.
- Arab growth uses 2015 TAZ geography and demographer tables, then a five-year loop that fills demand up to kibbutz/capacity (`kibolet`) and spills unmet Jerusalem demand either into remaining capacity or into Palestinian TAZs.
- TAZs 7651 and 7652 are treated as outside Jerusalem and grown only by demographic rates.
- Fallback household size 4.5 is used when adding Arab households.
- These 2025–2050 Arab/Palestinian tables are produced during baseline rebuild. **`main.ipynb` does not read them.** The ad-hoc forecast uses 2020 Palestinian population only as part of the packaged/rebuilt 2020 file, then applies project housing increments.

#### Employment 2020 — `emp_current_year.ipynb`

- Adds dorm residents and yeshiva dorm residents to population.
- Computes labor force with 2020-specific rates (different from `main.ipynb`).
- Uses TAZ field `commuting` to estimate out-commuting; multiplies remaining employed residents by 1.07 inbound commuting and 0.95 mobile-worker reduction.
- Following employment is assigned only to TAZs not dominated by large employment sites (`effects_okev`, 250 m buffer, overlap > 40% of TAZ area).
- Following-job rates: 0.3 apartments for non-Jewish and ultra-Orthodox; 0.2 for Jewish.
- Non-following jobs are split from `EMP_KIBOLET.gdb` by area, with special `pre_dis_emp` shares for named large complexes.
- Employment-mix fields `Indus`, `Com_hotel`, `Business`, `Public`, `agri` are treated as **shares already present on the TAZ frame** and multiplied by non-education jobs (cells 60–61). Those fields, and `commuting`, are not created in `students_current_year.ipynb`. They must already exist on the supplied `TAZ_V*_with_geo_info.shp`. The repo copy `TAZ_V4_230518_Published.shp` does **not** contain them.
- `hh = aprt_20 + student_dorms/1.5` (cell 64). `main.ipynb` uses divisor 3 from `promoteres.xlsx`. This is a verified inconsistency between baseline and ad-hoc math.

#### Export — `add_geo_info_and_export.ipynb`

- Assigns PUMA from `poly_pumas.shp` using `tazSector`.
- `main.ipynb` uses `poly_pumas_v1.shp` (15 polygons) rather than `poly_pumas.shp` (16 polygons).
- Writes the full TAZ table to the client folder. Several BaseProjection / SED column lists are built in cells 18–28 but the actual export in cell 29 writes the un-renamed `taz` table.

### 5.8 Potential generation — `create_potential_aprt.ipynb`

Verified formulas:

- Existing apartments per building from BNTL volume share of TAZ `aprt_20`.
- LRT potential: `area * 7.2 * 0.5 / 130`, minus existing apartments; keep if addition > 50.
- LRT also adds `Business_m2` and `Commerce_m2` = `area * 7.2 * 0.1`.
- New construction: `Shape_Area * prec_for_aprt * neto_dens / 1000`; keep if > 50.
- Urban density multiplier: `aprt_20 * coefficient`; keep if > 25.
- Realization rates from `mimoshim_jtmt.xlsx` by status and apartment-count band. `mimoshim_jeru.xlsx` is present but the notebook loads the JTMT table from a hardcoded `W:\Data\Forecast\Tools\...` path.
- `F2025` is summed later but the update loop only writes `F2030`, `F2035`, `F2040`.

### 5.9 Hardcoded values worth preserving in any migration

These are business rules encoded in notebooks, not in config:

- Index split thresholds 0.05 and 0.9
- Classroom-to-student factor 30
- Yeshiva default growth 1.15
- Dorm age split 0.6 / 0.4
- Yeshiva age split 0.7 / 0.3
- Sex split 0.5
- Sector participation and employment rates (two different sets)
- Existing employment split 0 / 0.5 / 0.5
- Commuting factors 1.07 and 0.95
- Following-job apartment factors 0.3 / 0.2
- Building ceiling height 3 m
- STAT share cutoff 0.01 and TAZ 2001 exception
- Missing-student municipal add-ons
- East Jerusalem population targets
- PUMA/DISTRICT 999 conventions
- AGG_TAZ breakpoint 7001
- Jerusalem education employment 51,100
- Potential thresholds 50 / 25 and LRT factors 7.2, 0.5, 130

---

## 6. Data Management

### 6.1 Required inputs and formats

#### Always required for `main.ipynb`

| Input              | Location                                                                                                           | Format                                  | Notes                                |
| ------------------ | ------------------------------------------------------------------------------------------------------------------ | --------------------------------------- | ------------------------------------ |
| Run config         | repo `inputs_outputs.xlsx`                                                                                         | xlsx, columns `discription`, `location` | Positional rows, not named keys      |
| Project TAZ        | `{client}/For_approval/Reference_tabels/shp/tochnit_check.gdb` layer `TAZ_211028_V3_Published_with_client_changes` | File GDB                                | Not in repo                          |
| Index polygons     | `gvul_index.shp` or `gvul_index_with_ponten.shp`                                                                   | shapefile                               | Not in repo                          |
| Index table        | `index_format_for_creating_forecast_jtmt_input_{forecast_version}_{v_date}[_with_poten_jtmt].xlsx`                 | xlsx                                    | Name built from config               |
| Background layers  | repo `background_files/`                                                                                           | shp / gdb                               | See below                            |
| Age catalog        | `background_files/age_des_types.xlsx`                                                                              | xlsx                                    | `classification_name` must match TAZ |
| Coefficients       | `background_files/promoteres.xlsx`                                                                                 | xlsx                                    | Read by row index                    |
| Municipality names | `background_files/english_names.xlsx`                                                                              | xlsx                                    | `Muni_Heb` → `Muni_Eng`              |
| 2020 baseline      | packaged `2020_jtmt_forcast_full_250226.xlsx` **or** rebuilt dated file                                            | xlsx                                    |                                      |
| Model bases        | `BaseProjections{year}_241029_jtmt.csv`, `puma{year}_fixed.csv`                                                    | csv                                     | 905 rows                             |

#### Required only when rebuilding 2020

A shapefile matching `TAZ_V` + `.shp` in the client `shp` folder, with sidecars `.shx`, `.dbf`, `.prj`, and fields `Taz_num`, `main_secto`, `Muni_Heb` (`global_functions.validate_layer`). Additional fields used later (`commuting`, employment-mix shares, `jew`, school district, `Agg_taz_nu`, and others) are **not** validated up front.

Plus the CBS, building, education, yeshiva, dorm, employment-capacity, and demographer files under `create_forecast_basic/**/background_files`.

#### Required only for potential

Client GDB layers `lrt_policy`, `new_bld`, `urban_density`; packaged TAZ shapefile; BNTL GDB; mimoshim workbook.

### 6.2 Input schemas and mandatory fields

**`inputs_outputs.xlsx` current values (verified):**

| Row | Description        | Value                                                               |
| --- | ------------------ | ------------------------------------------------------------------- |
| 0   | Client location    | `W:\Projects\בהת\גבעת רם - לניסוי בלבד\קבצי עבודה\תחזיות_דמוגרפיות` |
| 1   | `forecast_version` | `givaat_ram`                                                        |
| 2   | `v_date`           | `260726`                                                            |
| 3   | `index_with_poten` | 0                                                                   |
| 4   | `new_taz_made`     | 0                                                                   |
| 5   | `kollim_factor`    | 0                                                                   |
| 6   | target year        | 2040                                                                |

**Index table fields used by code:** `id` plus the split columns listed in section 5.3, realization columns `F2025`…`F2050` / `F2050_plus`, `Risk_factor`, `emp_fill_factor`. The procedure also documents `Plan_num`, `Status`, and land-use rules. The code does not validate those procedure rules.

**Project TAZ fields required by `main.ipynb`:** at least `Taz_num`, `Name_hebre`, `main_sector`, `classification_name`, `Student_by_Classrooms`, geometry. The procedure lists the same business fields.

**2020 packaged file** `2020_jtmt_forcast_full_250226.xlsx`: 905 rows; wide schema including geo attributes, students, employment, age counts, `aprt_20`, `pop_without_dorms_yeshiva`, `emp_not_okev`. `main.ipynb` keeps only `Taz_num`, `aprt_20`, `pop_without_dorms_yeshiva`, `student`, `uni_students`, `student_dorms`, `student_yeshiva`, `emp_not_okev`.

**BaseProjections schema:** `TAZ`, `yosh`, `in_jerusalem_metropolin`, `jerusalem_city`, `sector`, `hh_total`, `pop`, 16 age columns, `emp_tot`, six employment sectors, `student`, `univ`, `UO_Hi_Ed`, `pop_emp_employed`, `slope`, `urban`.

**PUMA schema:** `TAZ`, `AGG_TAZ`, `PUMA`, `DISTRICT`, `REGION`, `SCHOOLDISTRICT`.

### 6.3 Reference datasets and purpose

Root `background_files/` layers used by `main.ipynb`:

| Dataset                                       | Role                                                   |
| --------------------------------------------- | ------------------------------------------------------ |
| `urban.shp`                                   | Urban class                                            |
| `SCHOOLDISTRICT.shp`                          | School district                                        |
| `poly_pumas_v1.shp`                           | PUMA polygons and sector F-fields                      |
| `in_jeru.shp`                                 | Jerusalem city flag                                    |
| `subdistrict2008.gdb` / `subdistrict2008_ITM` | Subdistrict / Yosh classification                      |
| `MUNI_border.gdb` / `muni_under_JTMT_ITM`     | Municipality attributes                                |
| `jeru_metro_jtmt_border_240402.shp`           | Metro flag                                             |
| `age_des_types.xlsx`                          | Age shares and household size by `classification_name` |
| `promoteres.xlsx`                             | Forecast coefficients                                  |
| `english_names.xlsx`                          | Municipality English names                             |
| Packaged 2020 / BaseProjections / PUMA files  | Default baseline and model templates                   |

`create_forecast_basic` holds a second, only partly overlapping reference set used by the baseline chain. Several layers exist in more than one folder (`MUNI_border.gdb`, `GIS_jtmt_forcast_v_3_2_Published.gdb`, `BNTL_2022.gdb`, `urban`, `poly_pumas`, `age_des_types.xlsx`).

### 6.4 Coordinate reference systems

Most `.prj` files are **Israel TM Grid / ITM**, equivalent to **EPSG:2039**. Fiona reported EPSG:2039 for the sampled root layers and for `TAZ_V4_230518_Published.shp`.

Exceptions verified from `.prj` contents:

| File                                                                                               | CRS                              |
| -------------------------------------------------------------------------------------------------- | -------------------------------- |
| `create_forecast_basic/current/background_files/education.prj`                                     | Israel 1993 ITM variant          |
| `create_forecast_basic/arab_and_palestinian/background_files/proj_zones_pls.prj`                   | Israel 1993 ITM variant          |
| `create_forecast_basic/arab_and_palestinian/background_files/palestinian_bld_area_pcbs_220710.prj` | WGS 84 UTM Zone 36N (EPSG:32636) |

`palestinian_from_demo_230622.ipynb` cell 24 reprojects the Palestinian building layer with `to_crs(2039)`. Other notebooks generally assume layers already share a CRS and do not reproject before `sjoin` / `overlay`. `validate_layer` warns that a missing `.prj` can silently produce wrong overlays.

`add_results_to_geo.ipynb` reprojects to EPSG:4326 for Folium.

### 6.5 Intermediate and final outputs

**Baseline intermediates** (runtime, gitignored): `taz_with_pop_info.xlsx`, `taz_with_gov_students.xlsx`, `taz_with_kollim_demand.xlsx`, `taz_before_add_geo.xlsx`, Palestinian/Arab growth tables and dissolve shapefiles, Monitoring workbooks.

**2020 rebuild output:** `{client}/For_approval/Reference_tabels/2020_jtmt_forcast_full_{YYMMDD}_with_taz_changes.xlsx`.

**Ad-hoc outputs** (client folder):

| File                                                               | Producer                                                    |
| ------------------------------------------------------------------ | ----------------------------------------------------------- |
| `For_approval/local_output/{date}_taz_for_approval.shp`            | `main.ipynb` cell 30                                        |
| `{client}/{date}_new_taz_for_project.shp` if `new_taz_made==1`     | cell 33                                                     |
| `For_approval/local_output/{date}_plans_polygons_for_approval.shp` | cell 42                                                     |
| `For_approval/{date}_taz_and_plans_polygons_for_approval.zip`      | cell 42                                                     |
| `For_approval/forecast_{version}_{year}_for_approval_{date}.xlsx`  | cells 70–72                                                 |
| matching `_summary.txt`                                            | cell 74                                                     |
| `For_approval/קובץ הסבר.txt`                                       | cell 76                                                     |
| `For_approval/local_output/for_us_{date}_forecast_{version}.xlsx`  | cell 78; **written with `to_csv` despite the `.xlsx` name** |
| `{date}_puma{year}_V4ֹ_{version}.csv`                              | cell 82                                                     |
| `{date}_project_scenario{year}_V4_{version}.csv`                   | cell 85                                                     |
| `For_approval/{date}_checks_report{year}_V4_{version}.xlsx`        | cell 87                                                     |

Previous outputs with matching names are moved to an `OLD` subfolder by `archive_old_outputs`.

### 6.6 Validation and error handling

- `validate_layer` checks shapefile sidecars, readability, required fields, and non-empty geometry. It does not check CRS equality or the extra fields required later.
- `project_scenario_checks.py` implements ERROR/WARNING checks for schema, uniqueness, nulls, negatives, age/employment sums, household consistency, comparison to base projection, and comparison to 2020 totals. Palestinian rows are excluded from some population checks.
- Checks run **after** PUMA and project-scenario CSVs are already written (`main.ipynb` cells 82, 85, then 87). An ERROR therefore stops the notebook after model files exist on disk.
- `logic_test_for_forecast` in `create_forecast_basic/global_functions.py` prints issues and does not fail the run. It is not called from `main.ipynb`.
- `notebook_runner.py` wraps Papermill and `%run` failures in `NotebookRunError` with a notebook chain and traceback.
- Many notebooks `fillna(0)` after joins, which can hide unmatched TAZs.
- There is no structured application logger; progress is `print`.

### 6.7 Relationships between datasets

```mermaid
erDiagram
    INDEX_TABLE ||--|| INDEX_POLYGON : id
    INDEX_POLYGON }o--o{ TAZ : area_overlay
    TAZ ||--o| FORECAST_2020 : Taz_num
    TAZ }o--|| AGE_CATALOG : classification_name
    TAZ }o--|| PUMA_POLY : representative_point
    STAT_AREA }o--o{ TAZ : building_volume_share
    BASE_PROJECTION ||--o{ TAZ : TAZ
    PUMA_TABLE ||--o{ TAZ : TAZ
```

Join keys in active use: `Taz_num` / `TAZ`, index `id`, CBS `STAT`, municipality `Muni_Heb` / `CR_PNIM`, age catalog `classification_name`.

---

## 7. Current Code Architecture

### Modules

| Module                                                                   | Responsibility                                                                                                  |
| ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| `global_functions.py`                                                    | Root loaders, `make_point`, index split, TAZ replace, name mapping, file search, layer validation, archive, zip |
| `project_scenario_checks.py`                                             | Declarative QA checks and Excel report                                                                          |
| `create_forecast_basic/global_functions.py`                              | Older shared helpers, geo-info join helpers, dated-file lookup, `logic_test_for_forecast`, last-run param JSON  |
| `create_forecast_basic/notebook_runner.py`                               | Papermill runner, `%run` step runner, progress forwarding, error wrapping                                       |
| `create_forecast_basic/run_basic.py`                                     | Re-exports `run_notebook`                                                                                       |
| `create_forecast_basic/current/run_current.py`                           | Same, path setup for `current/`                                                                                 |
| `create_forecast_basic/arab_and_palestinian/run_arab_and_palestinian.py` | Same, path setup for the Arab/Palestinian folder                                                                |

There are no classes that model TAZ, Index, or Forecast. State is pandas/GeoPandas frames in notebook globals.

### Notebooks

Live chain notebooks are listed in section 4. Additional notebooks are backups, offline prep, QA, or visualization.

Papermill parameter cells exist in `run_basic.ipynb`, `run_current.ipynb`, and several chain notebooks. `main.ipynb` itself does **not** declare Papermill parameters; it always reads `inputs_outputs.xlsx`.

### Shared logic and duplication

- Two `global_functions.py` files with overlapping loaders and two different `split_index_by_taz` implementations.
- `create_potential_aprt.ipynb` copies `make_point`, `up_load_gdb`, `up_load_shp`, `up_load_df` inline.
- `delete_folder_contents` is duplicated in `run_current.ipynb` and `run_arab_and_palestinian.ipynb`.
- Labor-force formulas exist in both `main.ipynb` and `emp_current_year.ipynb` with different coefficients.
- PUMA 999 rules exist in both `main.ipynb` and `add_geo_info_and_export.ipynb`.
- Three employment notebooks exist; only `emp_current_year.ipynb` is called.

### Global state and implicit dependencies

- Chain notebooks expect `new_layer_path` and `output_folder_path` in globals. If missing, they call `load_last_run_params()`.
- `run_step` uses `%run`, so child notebooks mutate the parent kernel.
- `students_current_year.ipynb` leaves `taz` in the kernel for `emp_current_year.ipynb`.
- Working directory is part of the contract: many paths are `./Intermediates` or `background_files` relative to the current folder.
- `create_gov_student_num_by_muni.ipynb` writes `gov_muni_students.xlsx` into the current working directory.

### Configuration management

Configuration is split across:

1. Positional Excel rows in `inputs_outputs.xlsx`
2. `promoteres.xlsx` row order
3. Hardcoded notebook constants
4. Hardcoded `W:` / UNC paths
5. Filename conventions (`TAZ_V`, index filename pattern, dated outputs)
6. `last_run_params.json` for manual reruns (gitignored; not present in the working tree)

There is no single typed config object, environment-variable contract, or secrets manager. No credentials were found in source. Network paths and machine names appear in committed GDB lock files.

### File-system dependencies

The pipeline assumes:

- Repo-root cwd for `main.ipynb`
- Writable client folders
- Writable `Intermediates` / `Monitoring` folders
- Ability to `os.chdir` between `create_forecast_basic`, `current`, and `arab_and_palestinian`
- Shapefile sidecar files remaining next to `.shp`
- Excel files not locked by desktop Excel (`archive_old_outputs` catches `PermissionError` and skips)

---

## 8. Platform and Environment Dependencies

### Windows-specific code

- Backslash paths throughout notebooks and both `up_load_df` implementations (`r'{}\{}.xlsx'`).
- `W:` and `\\FILE-SRV\` paths in `add_results_to_geo.ipynb`, `create_potential_aprt.ipynb` cell 113, `education.ipynb`, and leftover cells in `fix_cbs_data_230717.ipynb`.
- Procedure install instructions use conda on `W:\Data\Forecast\Tools\environment_setup`.
- `requirements.txt` still lists `pywin32`, even though no source import was found.

### Absolute and hardcoded paths

Current `inputs_outputs.xlsx` points at a specific `W:\Projects\...` experiment folder. Potential generation reads mimoshim from `W:\Data\Forecast\Tools\create_forecast_ad_hoc\create_potential_aprt`. Visualization and education-prep notebooks are bound to historical project paths.

### Local filesystem assumptions

- Client data and outputs are directories on a mapped drive, not object storage.
- Intermediate folders are deleted at the start of `run_current` / `run_arab_and_palestinian`.
- Dated outputs use local `today()`.
- `os.walk` / `os.listdir` discovery of `TAZ_V*.shp`.

### Interactive notebook dependencies

- `display(checks_summary)` in `main.ipynb` cell 87.
- `%run` and IPython magics in `notebook_runner.run_step`.
- `pd.set_option('display.max_rows', None)` for analyst inspection.
- Papermill output notebooks are written next to sources and some are committed.

### Linux and Docker compatibility issues

| Issue                                         | Impact                                                                        |
| --------------------------------------------- | ----------------------------------------------------------------------------- |
| `W:` / UNC client paths                       | Pipeline cannot find inputs on Linux without remapping                        |
| Backslash path strings                        | Usually accepted by Python on Linux, but mixed with Windows-only discovery    |
| `os.chdir` + relative `Intermediates`         | Works on Linux only if cwd contract is preserved                              |
| GDAL/Fiona/GDB                                | Needs native GDAL; FileGDB driver availability must be confirmed              |
| Hebrew filenames and RLM marks                | Need UTF-8 locale; current code already strips some marks                     |
| Shapefile 10-character field names            | Same on Linux; GDB vs shapefile field-name drift remains                      |
| ArcGIS Pro prep steps                         | Outside the Python runtime; still required by the current operating procedure |
| `%run` / Jupyter kernel                       | Papermill can run notebooks headlessly, but `run_step` requires IPython       |
| No pinned lockfile                            | Image builds are not reproducible from `requirements.txt` alone               |
| Duplicate 96 MB GDBs and Git-tracked binaries | Image and clone size; not a runtime blocker                                   |

A Linux/Docker run of `main.ipynb` would also need the client GDB/shapefile/Excel inputs that are currently absent from the repository.

---

## 9. Testing and Reliability

### Existing automated tests

There is **no** `tests/` directory, pytest configuration, or CI workflow in the repository.

Available check mechanisms:

- `project_scenario_checks.py`, invoked at the end of `main.ipynb`
- `logic_test_for_forecast` in the baseline helper module (print-only)
- `puma_checker.ipynb`, which contains inline asserts for its own rule engine
- Analyst review of For_approval files, as described in the procedure

These are runtime QA checks, not a regression suite.

### Error handling and logging

- Failures in the baseline chain raise `NotebookRunError` or `LayerValidationError`.
- Final ERROR checks raise `ValueError`.
- WARNING checks do not stop the run.
- No log files, correlation IDs, or structured metrics.
- Progress symbols from `notebook_runner.py` are printed to stdout.

### Reproducibility and determinism

Sources of non-determinism or run-to-run drift:

- Output filenames depend on calendar date.
- `matching_files[0]` depends on directory order.
- Spatial overlay results can vary slightly with GEOS/GDAL versions.
- `fillna(0)` can conceal join failures.
- `fix_cbs_data` is skipped when a cached Excel file exists, so a stale cache can silently freeze CBS corrections.
- Notebooks have been executed under multiple Python/kernel versions.
- `requirements.txt` does not pin GeoPandas/Fiona/GDAL versions.
- Integer casts in `add_geo_info_and_export.ipynb` cell 22 truncate values.

The forecast math itself is deterministic for a fixed input set and library stack, aside from floating-point and overlay differences.

### Input/output datasets that could serve as regression fixtures

Present in the repository:

- Packaged `2020_jtmt_forcast_full_250226.xlsx` (905 TAZs)
- `BaseProjections{2030,2040,2050}_241029_jtmt.csv` and matching PUMA CSVs
- `age_des_types.xlsx`, `promoteres.xlsx`
- `stat_cbs_jtmt_2020.xlsx` (cached CBS prep)
- `TAZ_V4_230518_Published.shp` (geometry/sector sample; incomplete attribute set)
- `mimoshim_jtmt.xlsx`

**Not present**, and needed for an end-to-end golden run:

- A complete client project folder: TAZ GDB, index table, index polygons, and optionally `TAZ_V*_with_geo_info.shp`
- A known-good set of For_approval and model outputs from a frozen run
- The geo-enriched TAZ layer named in the last Papermill output notebooks

### Risks to preserving existing forecasting results

High-risk change points:

1. Index overlay thresholds and renormalization
2. Realization-year column sets, especially 2050 vs 2040
3. Age-catalog join on `classification_name`
4. Classroom override `Classrooms * 30`
5. Yeshiva default `* 1.15` versus `kollim_factor` formula
6. Employment split of existing `emp_not_okev_20`
7. `delete_and_add_by_TAZ` replacement semantics
8. PUMA/DISTRICT 999 rules
9. Baseline rebuild allocation by building volume
10. CRS handling for Palestinian buildings and mixed ITM `.prj` variants
11. Field-name drift `main_sector` / `main_secto`
12. Dorm household divisor 1.5 vs 3 between baseline and ad-hoc notebooks

Any migration that “cleans up” these rules without a golden dataset will change published forecasts.

---

## 10. Technical Debt and Risks

Severity: **Critical** = blocks reliable migration or can silently change results; **High** = likely to break portability or operations; **Medium** = maintainability or correctness hazard; **Low** = hygiene.

### Critical

| Finding                                                                          | Evidence                                                                        |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Business logic lives in notebooks with kernel globals and `%run`                 | `run_step`, `students_current_year` → `emp_current_year`                        |
| Client inputs/outputs are Windows-share paths outside the repo                   | `inputs_outputs.xlsx`, `main.ipynb`                                             |
| No golden end-to-end fixture in the repository                                   | Client GDB/index/outputs absent                                                 |
| Checks run after model CSVs are written                                          | `main.ipynb` cells 82–87                                                        |
| Geo-enriched TAZ required by the baseline chain is not validated beyond 3 fields | `validate_layer`; `emp_current_year` uses `commuting` and employment-mix fields |
| Two different labor-force and dorm-HH formulas                                   | `main.ipynb` vs `emp_current_year.ipynb`                                        |

### High

| Finding                                                           | Evidence                                                     |
| ----------------------------------------------------------------- | ------------------------------------------------------------ |
| Duplicated helpers and divergent `split_index_by_taz`             | root vs `create_forecast_basic/global_functions.py`          |
| `os.chdir` orchestration                                          | `main.ipynb` cell 36; `run_basic.ipynb`; `run_current.ipynb` |
| Shared mutable intermediate folders                               | `delete_folder_contents('./Intermediates')`                  |
| Unpinned GIS stack                                                | `requirements.txt`                                           |
| FileGDB + shapefile dual formats and 10-character shapefile names | main GDB load vs chain shapefile load                        |
| `create_potential_aprt` hardcoded `W:` mimoshim path              | cell 113                                                     |
| Packaged vs rebuilt 2020 schema alignment is ad hoc               | `uni_students` / `univ` fallback in `main.ipynb` cells 36–37 |
| Git tracks ~316 MB of binaries, lock files, and Excel temp files  | `git ls-files`; `~$*` files                                  |

### Medium

| Finding                                                            | Evidence                           |
| ------------------------------------------------------------------ | ---------------------------------- |
| Positional Excel configuration                                     | `df_inputs_outputs['location'][n]` |
| `promoteres.xlsx` read by row number                               | `main.ipynb` cell 51               |
| Broad `fillna(0)`                                                  | many notebooks                     |
| Unused / stale notebooks and metadata for a missing `future/` tree | section 2                          |
| `puma_checker.ipynb` CONFIG paths missing                          | section 2                          |
| `pyyaml` and `pywin32` unused; `pyogrio`/`nbformat` undeclared     | requirements vs imports            |
| `for_us_*.xlsx` written as CSV                                     | `main.ipynb` cell 78               |
| PUMA output filename contains a Hebrew mark                        | cell 82                            |
| Empty `README.md`                                                  | root                               |
| Cached CBS skip can hide stale corrections                         | `run_current.ipynb` cell 9         |
| Palestinian CRS differs and is only reprojected in one notebook    | section 6.4                        |

### Low

| Finding                                                       | Evidence                        |
| ------------------------------------------------------------- | ------------------------------- |
| Duplicate markdown/code comments and unused column-list cells | `add_geo_info_and_export.ipynb` |
| `create_gov_student_num_by_muni.ipynb` output unused          | search of sources               |
| Committed Papermill `*_output.ipynb` files                    | Git listing                     |
| `.vscode/settings.json` pins conda                            | local editor preference         |
| `ONE_SCRIPT_RUN.md` describes a script that does not exist    | root                            |

### Performance bottlenecks

Not measured, because the pipeline was not executed. From code structure, the expensive steps are expected to be:

- BNTL building loads and point-in-polygon joins (`from_sa_cbs_to_ta_jtmt.ipynb`)
- Index and employment overlays
- Papermill/%run of the full baseline chain when a new TAZ layer is present
- Repeated full-layer reads rather than a spatial database

### Security concerns

- No secrets were found in source.
- Client paths and historical usernames appear in notebook outputs and GDB lock filenames.
- The process writes and deletes files under client folders and intermediate directories.
- There is no authentication, tenancy, or audit log; isolation is “one analyst, one machine, one folder.”

### Dependency management

- No lockfile, no conda env file in-repo, mixed Python versions in notebook metadata.
- Native GDAL is required.
- Declared dependencies do not match imported packages.

### Repository size and version-controlled data

- Data files are the bulk of the tracked tree.
- `BNTL_2022.gdb` is stored twice (~192 MB combined).
- ArcGIS `.lock` files and `~$*.xlsx` Excel lock files are tracked.
- `.gitignore` is a generic Python template and does not exclude GIS binaries, outputs, or lock files, except intermediate folders.

---

## 11. Refactor Readiness

This section assesses readiness only. It does not propose a target architecture.

### Conversion from notebooks to a standalone Python package

**Readiness: low to moderate.**

Reusable pieces already exist as functions: loaders, index split, TAZ replacement, validation, checks, Papermill runner. The forecast math, however, is sequential notebook state. Hidden contracts include cwd, `%run` globals, positional Excel config, and TAZ field names that differ between GDB and shapefile.

Blockers:

- Extracting `main.ipynb` without a golden run
- Replacing `%run` student/employment coupling
- Deciding which of the duplicated formulas is authoritative

### Linux and Docker execution

**Readiness: low.**

Python GIS libraries can run on Linux, and a local macOS venv already exists. The application contract is still Windows shares, backslash client paths, ArcGIS prep, and Jupyter/`%run`. Native GDAL/FileGDB support must be packaged. Client inputs must be supplied independently of `W:`.

### AWS ECS Fargate

**Readiness: low.**

Fargate needs a non-interactive container, externalized inputs/outputs, and no mapped drives. Current jobs mutate local folders, depend on `today()`, and are not packaged as a CLI with a complete config schema. Runtime duration and memory for GDB/building overlays are unknown because the pipeline was not executed.

### Amazon S3 for input and output files

**Readiness: low.**

All I/O is local/UNC filesystem: `read_file`, `read_excel`, `to_file`, `os.listdir`, shapefile sidecars, FileGDB directories. S3 would require a staging layer or a rewrite of every loader. Shapefile sidecars and GDB folders do not map cleanly to single-object storage without zip/unpack conventions.

### PostgreSQL with PostGIS

**Readiness: low.**

Spatial work is file-based GeoPandas. There is no schema, no SRID enforcement beyond mixed `.prj` files, and no stable layer catalog. CRS is mostly EPSG:2039, which PostGIS can store, but Palestinian UTM data and Israel-1993 `.prj` variants need an explicit transform policy. Attribute schemas are wide, inconsistently named, and partly shapefile-truncated.

### Automated, non-interactive execution

**Readiness: partial for the baseline chain, low for the full ad-hoc job.**

Papermill already runs `run_basic.ipynb`. `main.ipynb` still reads Excel from cwd, calls `display()`, archives client files, and expects a prepared Windows project folder. `ONE_SCRIPT_RUN.md` is a proposal, not an implemented runner. Potential generation is a separate interactive notebook with a hardcoded path.

### Concurrent and isolated forecasting jobs

**Readiness: not ready.**

Blockers:

- Shared `Intermediates` deletion
- Process-wide `os.chdir`
- Date-based output names
- Kernel globals
- Client-folder `OLD` archiving
- Cached `stat_cbs_jtmt_2020.xlsx` written back into the source tree

Two simultaneous jobs on one checkout would overwrite intermediates and possibly CBS cache files.

### Regression testing against existing results

**Readiness: low, with usable partial fixtures.**

Packaged 2020 / BaseProjections / PUMA files can support unit-level checks of replacement and schema. They cannot prove that a refactored `main.ipynb` reproduces a project forecast, because the client index, TAZ GDB, and accepted outputs are not in the repository. A frozen project package and output set is a prerequisite.

### Cross-cutting gaps

1. No authoritative, complete input package in Git or artifact storage.
2. No pinned runtime.
3. No non-interactive full-job entry point.
4. No isolation boundary between jobs.
5. Business rules split across notebooks, Excel, and procedure text.
6. QA exists, but it is not a regression harness and currently runs too late to protect model files.

---

## 12. Open Questions

These items could not be closed from repository evidence alone.

### For original developers

1. Which TAZ attribute set is mandatory on `TAZ_V*_with_geo_info.shp` beyond `Taz_num`, `main_secto`, and `Muni_Heb`? Who produces `commuting` and employment-mix shares for a newly split TAZ?
2. Should `main.ipynb` use `poly_pumas_v1.shp` while the baseline export uses `poly_pumas.shp`?
3. Which labor-force coefficients are current: `main.ipynb` or `emp_current_year.ipynb`?
4. Should dorm households divide by 1.5 (2020 baseline) or 3 (`promoteres.xlsx` / `main.ipynb`)?
5. Is the education-employment factor supposed to stay constant at 9 in the ad-hoc forecast, while the 2020 rebuild recomputes it from 51,100 Jerusalem jobs?
6. Why does `main.ipynb` assign existing non-following employment 0/50/50 across industry/commerce/business?
7. Is `F2025` intentionally unused by the potential notebook’s mimoshim loop?
8. Is `create_gov_student_num_by_muni.ipynb` obsolete?
9. Are `GIS_jtmt_forcast_v_3_2_Published.gdb`, `parking_abm.gdb`, `commuting_230712.shp`, and `emp_category_type.shp` still required for any live path?
10. Where is the conda `environment.yml` referenced by the procedure?
11. Should ERROR checks run before writing model CSVs?
12. Is the Hebrew character in `{date}_puma{year}_V4ֹ_{version}.csv` required by a downstream consumer?
13. What is the intended behavior if more than one `TAZ_V*.shp` is present?
14. Are the commented `FILE-SRV` export lines in `fix_cbs_data_230717.ipynb` still required operationally?

### For business stakeholders

1. Which target years and scenarios must the migrated system support on day one: 2030/2040/2050 only, and with or without potential?
2. Must ad-hoc runs continue to rebuild the 2020 baseline whenever TAZ geometry changes, or can a frozen 2020 extract be supplied?
3. Are the hardcoded municipal student add-ons and East Jerusalem population targets still official?
4. What numeric tolerance is acceptable versus historical approved forecasts?
5. Which deliverables are contractual: For_approval Excel/shapefiles, model CSVs, checks report, or all of them?
6. Must PUMA/DISTRICT/school-district assignment remain identical to the packaged `*_fixed.csv` files for untouched TAZs?
7. Is ArcGIS Pro editing still a required human step, or should the future system accept already-prepared layers only?
8. What is the expected concurrency: one analyst job at a time, or many project forecasts in parallel?
9. Where will canonical reference layers live after the `W:` / `FILE-SRV` shares are retired?
10. Are Palestinian TAZ results in scope for the same QA rules as other sectors?

### Undocumented assumptions observed in code

- Index polygons do not overlap (procedure says so; code does not enforce it).
- Representative points are acceptable substitutes for polygon-in-polygon classification.
- Unmatched joins may be filled with zero.
- `slope` and `REGION` can be constant 1.
- Agriculture employment is always 0 in the ad-hoc forecast.
- A 15% default yeshiva increase is acceptable when `kollim_factor` is 0.
- Packaged BaseProjections dated `241029` remain the correct metropolitan template for current projects.

---

## Appendix A. Source inventory

### Python modules

- `global_functions.py`
- `project_scenario_checks.py`
- `create_forecast_basic/global_functions.py`
- `create_forecast_basic/notebook_runner.py`
- `create_forecast_basic/run_basic.py`
- `create_forecast_basic/current/run_current.py`
- `create_forecast_basic/arab_and_palestinian/run_arab_and_palestinian.py`

### Notebooks inspected via cell source

All 24 notebooks listed in section 2, including backup, output, checker, visualization, and education-prep notebooks.

### Documentation inspected

- `DESIGNER_GUIDE.md`
- `ONE_SCRIPT_RUN.md`
- `README.md` (empty)
- `נוהל הכנת תחזית אד הוק.docx`
- `requirements.txt`
- `.gitignore`

### Working-tree note

At inspection time, `main.ipynb` and `requirements.txt` had uncommitted local edits: notebook kernel metadata only, and `requirements.txt` comments / `pywin32` platform marker. Those edits do not change forecast logic. This document describes the working tree as inspected.

---

## Appendix B. Inspection method

- Directory listing, file-size inventory, and Git tracking counts.
- Full read of Python modules and documentation.
- Notebook **sources** extracted without executing cells; stored outputs were used only as evidence of prior runs and field-name warnings.
- Excel/CSV headers and small config tables read with the existing local environment; large GIS tables were not dumped.
- Shapefile/GDB metadata read with Fiona (`listlayers`, schema, CRS, feature counts).
- No forecasting pipeline, notebook, or write to project data was executed.
