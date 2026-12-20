# Data guide: authoritative files for the final manuscript

This guide maps the final manuscript items to files in the archive. The directory `交付代码/09_口径统一/` contains analysis scripts and several intermediate result folders from the revision process. Use the pointers below, and prefer `figures_final/` and `final_tables/` when a single final value/artwork is needed.

## Final summary tables

`final_tables/Table1.csv` ... `Table5.csv` contain the final values transcribed from the manuscript's Tables 1-5. They are a convenient anchor for checking the exported result files.

- Table 2 (predictor comparison): `交付代码/07_数据与结果/02_数据集与训练/step4_gru_summary.csv`, `step5_baseline_overall.csv`, `step5_baseline_bylevel.csv`; the five-seed ensemble columns are also in `修改V3/tables/V3_F01_baseline_rmse.csv` and `修改V3/tables/V3_F01_bylevel.csv`.
- Table 3 (main surrogate comparison): per-frame final calibration output is `交付代码/09_口径统一/结果_20dB/frames_20dB.csv`; margin tables are `table_by_regime.csv` and `Table5_corrected.csv`. `Table3_corrected.csv` is an earlier export and is not the final Table 3.
- Table 4 (decoding by regime): `交付代码/09_口径统一/结果_sym/Major3_sym_regime.csv`; overall/paired summaries are `Major3_sym_overall540.csv` and `Major3_sym_paired.csv`. The selected decoding points are `q_PCS = 0.90`, `q_MCS = 0.82`.
- Table 5 (final per-regime coverage/margins): `交付代码/09_口径统一/结果_20dB/Table5_corrected.csv` and `Table5_cluster_CI.csv`.

## Final figure sources

| Figure | Final data / metadata | Final artwork |
|---|---|---|
| Fig. 1 | system schematic (no numerical data) | `figures_final/Fig1.pdf` |
| Fig. 2 | entropy-table construction: `交付代码/07_数据与结果/02_数据集与训练/v3_f02_gmi.mat`; table files `V3_F02_*` | `figures_final/Fig2.pdf` |
| Fig. 3 | `修改V3/tables/ablation_18.csv`; predictor values in `修改V3/tables/V3_F01_baseline_rmse.csv` and `V3_F01_bylevel.csv` | `figures_final/Fig3.pdf` (final two-panel a,b version) |
| Fig. 4 | per-regime achievable-rate/closure outputs in `交付代码/09_口径统一/结果_20dB/` and `修改V3/tables_V4/` | `figures_final/Fig4.pdf` |
| Fig. 5 | `结果_20dB/table_by_regime.csv`, `frames_20dB.csv`, `Table5_corrected.csv` | `figures_final/Fig5.pdf` |
| Fig. 6 | `结果_20dB/table_bias.csv`, `table_bias_perregime.csv`, `Table_pred_sensitivity.csv` | `figures_final/Fig6.pdf` |
| Fig. 7 | `结果_sym/Major3_sym_overall540.csv`, `Major3_sym_regime.csv`, `Major3_sym_decomp_effects.csv`; controls in `结果_sym_control/` | `figures_final/Fig7.pdf` |
| Fig. 8 | `结果_sym/` (2x2 arms, gain bridge, reliability) and `结果_sym_control/` (equal-rate and granularity controls); final layout was restyled after the last script run | `figures_final/Fig8.pdf` |
| Fig. 9 | `结果_20dB/Table_conformal.csv`, `Table_conformal_bylevel.csv` | `figures_final/Fig9.pdf` |

The final figure files are the authoritative artwork. The Python scripts in `交付代码/定稿改版/` were used with the archived data; `make_figs_unified.py` regenerates the final-styled Figs. 2-6 and 9, `make_figs_sym.py` regenerates Fig. 7, and `make_fig3_ab.py` regenerates the final two-panel Fig. 3. The final Fig. 1 and Fig. 8 artwork/layout were finalized after the last generation run, so the supplied final files should be used as the final versions.

## What is in the main result folders?

- `结果_20dB/` — main calibration at the 20 dB turbulence-free reference; includes per-frame output (`frames_20dB.csv`), reliability/coverage sweeps, bias sensitivity, constrained matches, and margin tables. Key final files: `Table_conformal.csv`, `Table_conformal_bylevel.csv`, `Table5_corrected.csv`, `table_by_regime.csv`, `table_bias_perregime.csv`.
- `结果_valselect/` — earlier validation-select experiment; retained for provenance. The final decoding comparison reported in the paper is the equal-average-power/symmetric-q comparison in `结果_sym/`.
- `结果_sym/` — final equal-average-power decoding comparison (PCS vs MCS, 540 frames, same success rate 61.1%, pooled gain 17.3%); `Major3_sym_*` files.
- `结果_sym_control/` — old-q controls for that final comparison.
- `结果_PAS/` — PAS/DVB-S2 checks and associated intermediate outputs.
- `结果_20dB_fixedv_qcal/` — fast-fading (fixed wind speed) calibration check.
- `结果_V4_30dB/` — an earlier nominal-30 dB V4 calculation, retained for provenance.

## Channel, predictor data and model files

- `交付代码/07_数据与结果/01_信道mat/`: 100 phase-screen/channel realizations (`weak_imp01.mat` ... `very_strong_imp25.mat`) and `phase_summary.mat`.
- `交付代码/07_数据与结果/02_数据集与训练/`: dataset/prediction artifacts, including `gru_dataset_phys.mat`, `step4_gru_pred.mat`, `step4_gru_summary.csv`, and the baseline/window/architecture summaries.
- `修改V3/data/v3_sigma_step4.mat`: per-frame validation/test predictor statistics used by the final calibration scripts.
- `修改V3/data/v3_f02_gmi.mat`: mutual-information/entropy-table data.
- `修改V3/tables/`, `修改V3/tables_V4/`: final and intermediate predictor/entropy/decoding tables used by the final plotting scripts.

## Scope / assumptions

The data are from numerical simulation. Per-regime calibration depends on known turbulence-regime labels; the global quantile and sigma-normalized margins are label-free comparisons, not part of the proposed method. Decoding uses ideal CCDM. Full definitions, assumptions and results are in the manuscript.
