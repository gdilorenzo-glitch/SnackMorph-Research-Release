# User guide — SnackMorph Research 1.0.0

This guide describes the Research implementation; it is not an industrial deployment guide. See the [README](../README.md) for installation and the [benchmark protocol](../validation/REPRODUCIBILITY.md) for numerical evidence.

## JPEG analysis

Use a controlled photograph of specimens against a light background, in a three-column grid with two specimens per cell. Supply a CSV with the exact column names shown in `examples/demo/calibration.csv`: `lotto,t_gg,tecnologia,potenza,tau,d_ini,d_fin_cal`. The demonstration uses synthetic calibration values. Diameter columns are in mm. Each row describes a condition; the first matching final diameter record calibrates both specimens in that condition. This is not an independent dimensional reference for the same diameter. The default layouts are experiment-specific; for other exposure configurations supply a JSON array with zero-based `row`, `col`, `configuration`, `power` and `tau` fields. Cover every grid cell once, as in `examples/demo/layout.json`. The CLI accepts day 0, 15 or 30.

```bash
python -m snackmorph jpeg examples/demo/demo.jpg examples/demo/calibration.csv output_jpeg --photo-key demo_15 --lot DEMO --day 15 --rows 1 --layout-json examples/demo/layout.json --width-method subpixel
```

Inspect `overlay.png` before using the tabulated results. `profiles.csv` contains the diameter profiles; `fit_legacy.csv` and `fit_explicit_units.csv` describe the fitted geometry; `colour.csv`, `colour_profiles.csv` and `colour_fit.csv` contain colour descriptors and profiles. `run.json` records configuration and detection counts. The legacy and subpixel width methods are both available; the retained held-out benchmark uses subpixel measurement. The single-photo CLI uses a within-photo background reference; the original joint processing workflow requires joint use of Python functions. Colour is relative, not calibrated colorimetry.

## Micro-CT analysis

Provide a supported reconstructed VOX volume and compatible XML metadata when required, together with a nonempty Boolean NumPy ROI file (`.npy`). The ROI must include the complete specimen envelope, including voids; it must exclude unrelated material. Its axes must be ZYX and its shape must match the sampled volume exactly. For a uniform sampling step `s`, the expected shape is `(Z//s, Y//s, X//s)`; the pitch is multiplied by `s`. The user must verify alignment, orientation, physical origin and treatment of truncated boundaries before running the workflow. Shape equality alone is insufficient. Use `media` for block averaging or quote `ogni N` for regular sampling. The CLI requires explicit sampling choices and an alignment note.

```bash
python -m snackmorph vox examples/demo/demo.vox output_ct --step 1 --roi examples/demo/roi.npy --sampling-mode media --alignment-note "Synthetic shared ZYX grid, origin zero, 35.6 um"
```

Inspect the supplied ROI, segmentation and thickness diagnostics. The workflow writes `roi.npy`, `summary.csv`, scan-level derived outputs and `run.json`. Fixed analysis parameters are used. Thresholds, topology and thickness estimates can be sensitive to resolution and material contrast; a valid ROI does not guarantee phase-segmentation accuracy. Optional accelerators are not covered by the frozen replay environment.

## Verification

```bash
python -m snackmorph verify output_verify
python -m pytest -q
```

Use a fresh output directory for each CLI run. The two demonstrations contain synthetic inputs only. They are smoke tests, not independent experimental validation. For standard and calibrated benchmark reproduction, follow `validation/REPRODUCIBILITY.md`.

## Optional acquisition-calibrated CT
Provide both `--acquisition-psf-sigma-vox SIGMA` and `--exterior-air-level AIR` with `--step 1`. SIGMA is the independently measured isotropic Gaussian standard deviation in native voxels and AIR the calibrated exterior grey level. Do not assume values from the synthetic study for an experimental scan. The ROI must be aligned; surrounding material must be approximately air. The standard mode is selected if both flags are omitted. Inspect outputs and record calibration uncertainties; synthetic improvements do not establish real-scanner accuracy.
