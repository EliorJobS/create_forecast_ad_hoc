# Cumulative customer regression coverage

This note is the current coverage index. It does not replace the underlying reports.

| Report | Oracle | Status |
| --- | --- | --- |
| [GOLDEN_REGRESSION.md](GOLDEN_REGRESSION.md) | `722d2c0` | preserved historical Kfar Oranim evidence |
| [golden_regression_report_d8cb16d.json](golden_regression_report_d8cb16d.json) and [SYNC_D8CB16D.md](SYNC_D8CB16D.md) | `d8cb16d` | preserved first eight-scenario `d8cb16d` evidence |
| [GOLDEN_REGRESSION_REMAINING_D8CB16D.md](GOLDEN_REGRESSION_REMAINING_D8CB16D.md) and [golden_regression_report_remaining_d8cb16d.json](golden_regression_report_remaining_d8cb16d.json) | `d8cb16d` | remaining standard scenarios |
| [BEIT_SHEMESH_COMPATIBILITY.md](BEIT_SHEMESH_COMPATIBILITY.md) | `fe03b60` | separate assessment; not a refactored equivalence result |
| [README_EQUIVALENCE_AUDIT.md](../README_EQUIVALENCE_AUDIT.md) | `722d2c0` | original audit and correction record |

Customer packages and generated forecast artifacts stay outside Git. Temporary execution directories are not the durable record. Recreate comparisons from the reproducibility sections of the reports above.

## Verified standard scenarios versus `d8cb16d`

All 12 used a fresh original `d8cb16d` oracle, identical customer inputs, and `reference_dataset_version=d8cb16d`. Comparison tolerances were `rtol = 1e-9` and `atol = 1e-8`.

Refactored commit for the remaining-scenario pass: `d597c60fb6d39579f2e38a197b6072d38181b8cb`.
Oracle commit: `d8cb16d6bd4114231fb773e0fe31a98a8426ed25`.

| # | Scenario | 2020 path | Oracle versus refactored |
| --- | --- | --- | --- |
| 1 | Kfar Oranim with project | rebuilt 2020 workbook | match; ERROR `categorical_new_taz`; not published |
| 2 | Kfar Oranim without project | rebuilt 2020 workbook | match; same ERROR and WARNING `all_zero_row`; not published |
| 3 | Givat Ram | rebuilt 2020 workbook | match; published |
| 4 | Givat Ram CBS recompute | rebuilt 2020 workbook | match; published |
| 5 | Givat Zeev 2030 | rebuilt 2020 workbook | match; published |
| 6 | Givat Zeev 2040 | rebuilt 2020 workbook | match; published |
| 7 | Givat Zeev 2050 | rebuilt 2020 workbook | match; published |
| 8 | Mitzpe Talpiot experimental | rebuilt 2020 workbook | match; published |
| 9 | Mitzpe Talpiot original 1 | packaged 250226 baseline; no rebuild | match; published |
| 10 | Mitzpe Talpiot original 2 | packaged 250226 baseline; no rebuild | match; published |
| 11 | Emek Tzion without project | packaged 250226 baseline; no rebuild | match; published |
| 12 | Emek Tzion with project | packaged 250226 baseline; no rebuild | match; published |

Matching validation failures are original-engine behavior. They are reported in the scenario notes and are not computational mismatches.

Historical customer-output differences are documented separately from these equivalence results.

## Outside verified scope

These items are not covered by the 12 verified standard scenarios:

- Beit Shemesh Lavi, four scenarios. Original branch `fe03b60` was executed. The refactored engine was not compared. See [BEIT_SHEMESH_COMPATIBILITY.md](BEIT_SHEMESH_COMPATIBILITY.md).
- Potential apartments workflow
- `index_with_poten=1`
- `kollim_factor>0`
- `adhoc_with_optional_steps`
- S3 publication against a live customer package

## Verdict

Within the 12 verified standard scenarios, the refactored engine is computationally equivalent to original `d8cb16d`. Full equivalence is not claimed for Beit Shemesh or the unused optional workflows.
