# Golden regression: Kfar Oranim

This note records the historical Kfar Oranim comparison of the refactored engine against original `722d2c0` outputs and against the customer package. It is preserved as `722d2c0` evidence. A later `d8cb16d` comparison must not overwrite these results. Customer-package discrepancies are listed separately from refactoring defects.

Oracle: original engine commit `722d2c0`, run on macOS with isolated outputs under `/tmp/kfar_oranim_legacy`.
Customer package: `/Users/elior/Downloads/כפר_אורנים_298/קבצי עבודה/תחזיות_דמוגרפיות`.
Refactored rerun: `/tmp/kfar_oranim_regression`.
Settings: `forecast_version` `kfar_oranim_with_proj` / `kfar_oranim_without_proj`, `v_date` `261217`, `new_taz_made` `1`, `index_with_poten` `0`, `kollim_factor` `0`, `target_year` `2040`, `file_date` `261220`.

The customer source files were not modified.

## Refactoring result versus original engine

After restoring `pop_check` and `check_emp_sum`, both Kfar Oranim scenarios match the original engine.

| Artifact | with_proj | without_proj |
| --- | --- | --- |
| Project scenario CSV | match, 911 rows | match, 911 rows |
| PUMA CSV | match, 911 rows | match, 911 rows |
| Approval workbook `נתונים` | match | match |
| Approval summary | match | match |
| 2020 baseline workbook | 136 columns, same order and values | 136 columns, same order and values |
| Job exit | `2` (`categorical_new_taz`) | `2` (`categorical_new_taz`) |
| `all_zero_row` | PASS | WARNING FAIL on TAZ 8657, 8654, 8658 |
| Publication | not published | not published |

The 2020 workbook schema is the original 136-column order. `pop_check` is column 119 (index 118), after `pop_25_just_from_aprt` and before `pop_15_just_from_aprt`. `check_emp_sum` is column 132 (index 131), after `total_emp` and before `hh`.

Legacy formulas, unchanged:

- `pop_check = round(sum(pop_0, pop_10, pop_15, pop_20, pop_25, pop_30, pop_35, pop_40, pop_45, pop_5, pop_50, pop_55, pop_60, pop_65, pop_70, pop_75up) - pop)`
- First assignment is after student-dorm adjustments. The value is recomputed after Ultra-Orthodox yeshiva additions. Later non-UO yeshiva and Palestinian `pop` updates do not recompute it.
- `check_emp_sum = Indus + Com_hotel + Business + Public + agri - (emp_not_okev + emp_okev)`, after the sector employment split and before `hh`.

On this rebuild, `pop_check` is `0` for every TAZ. `check_emp_sum` is floating-point residual around zero, matching the original workbook.

## Preserved behavior

These results match the original engine and were left unchanged.

- **TAZ 8659.** The scenario CSV includes TAZ 8659. The rebuilt 2020 workbook keeps `pop` `201.2187948765193`. Approval files keep 2020 apartments `35.30154296079287` and 2020 population `201.2187948765193`.
- **Muni_Heb.** Refactored values match the original engine, including the stored newline on the affected names.
- **`categorical_new_taz`.** ERROR check still fails for TAZ 8651 and 8655 in both scenarios. `without_proj` also still has WARNING `all_zero_row` on 8657, 8654, and 8658.
- **Publication gate.** Ad-hoc success is published only after ERROR checks pass. Both Kfar Oranim jobs write workspace outputs, exit `2`, and leave the publish directory empty.
- **`all_zero_row`.** `with_proj` passes. `without_proj` still has WARNING `all_zero_row` on TAZ 8657, 8654, and 8658, matching the original engine. The golden harness asserts this warning.

## Customer-package discrepancies

These differences are between the customer package and both engines. They are not refactoring defects. The original macOS run and the refactored rerun agree with each other.

### TAZ 8659 approval and summary

The customer 2020 workbook itself contains TAZ 8659 with `pop` `201.2187948765193`, the same as both engines. The customer approval workbook zeros TAZ 8659 baseline fields:

| Field | Engines | Customer approval |
| --- | --- | --- |
| יחידות דיור מצב קיים | 35.30154296079287 | 0 |
| אוכלוסייה מצב קיים | 201.2187948765193 | 0 |

`with_proj` customer totals derived from that zeroing:

- apartments: engines 1512 / 2203, customer 1477 / 2168
- population: engines 5411 / 7616, customer 5210 / 7492

`without_proj` customer approval also zeros TAZ 8659 current and total apartments, population, students, and employment.

Scenario CSVs still match the customer package, including TAZ 8659. The gap is in the customer approval workbook and summary, not in baseline rebuild or scenario math.

### Muni_Heb newlines

The customer 2020 workbook has an extra newline on 10 TAZ names relative to both engines:

`7826, 8121, 8131, 8141, 8142, 8143, 8144, 8861, 8863, 8864`

Example: engines store `הר חברון\n`; the customer workbook stores `הר חברון\n\n`. The source shapefile stores `\r\n`. Both engines keep the original-engine handling.

All other shared 2020 workbook columns match the customer file.

## Remaining coverage gaps

- Only the Kfar Oranim package has been compared. Other customer projects are not in this golden set.
- Potential workflow, `index_with_poten=1`, and `adhoc_with_optional_steps` were not part of this run.
- PostGIS integration is not implemented.
- Docker tests were not rerun in this pass.
- Intermediate baseline stages are covered through the final 2020 workbook, not by a separate golden dump of every intermediate file.
- Golden tests skip unless external customer, legacy, and refactored directories are supplied.
- Full behavioral equivalence for every customer package is still not claimed.
- The later `d8cb16d` comparison is recorded separately in [SYNC_D8CB16D.md](SYNC_D8CB16D.md) and does not replace this `722d2c0` note.
