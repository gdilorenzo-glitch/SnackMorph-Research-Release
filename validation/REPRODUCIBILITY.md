# Reproducing SnackMorph Research 1.0.0

All numerical tables in `evidence` are synthetic. The standard segmentation and JPEG functions were evaluated in earlier Research development versions; the acquisition-calibrated mode was added in dev3. Version 1.0.0 preserves the numerical algorithms of the audited dev3 snapshot. The stored results are prior executions, not a claim that every campaign was rerun on this repository. The geometry split was established previously; this is not new blinded validation.

## Environment
Python 3.13.5 on Linux; install `requirements-tested.txt` and `pip install --no-deps -e .`. Set `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MPLBACKEND=Agg`. Optional acceleration libraries are not part of the frozen benchmark. Use fresh output paths.

## Standard benchmarks
```bash
python validation/generators/generate_jpeg.py --out DATA/JPEG
python validation/generators/generate_vox.py --out DATA/VOX
python validation/run_research_benchmark.py --data DATA --out REPLAY/test --split test --workers 2
python validation/verify_replay.py --replay REPLAY/test --reference validation/evidence/historical_test --out comparison.json
python validation/run_research_benchmark.py --data DATA --out REPLAY/development --split development --workers 2
python validation/run_legacy_development.py --data DATA --out REPLAY/legacy --workers 2
python validation/run_full_ct_audit.py --data DATA/VOX --out REPLAY/full_ct --workers 2
python validation/run_colour_audit.py --data DATA/JPEG --out REPLAY/colour --ids J10_clean J10_illumination J12_clean J12_illumination
python validation/run_background_audit.py --data DATA/JPEG --out REPLAY/background
```
The standard test comparison requires exact identifiers, discrete counts and nonfinite patterns, all 13 acceptance criteria, 183499 jointly finite values and an absolute tolerance of 1e-7 (zero relative tolerance) for continuous values. The tolerance was introduced after the first remote replay; it is not a measurement-accuracy threshold. Exact equality and per-column deviations are reported separately. The development, full-CT and colour scripts generate separate diagnostics. `--pilot` on the standard runner selects one case per modality.

## Acquisition-calibrated benchmark
```bash
python validation/run_calibrated_benchmark.py --out REPLAY/calibrated --workers 2 --full-pipeline
```
Use `--pilot` for six blur/noise configurations at 26.7 µm. Without it, six geometries × four pitches × three acquisition conditions = 72 configurations; standard, calibrated and ±20% PSF error modes. The runner reproduces the original phantom definitions and metrics and calls the Research source. Stored results refer to the four modes reproduced by the runner. Reference comparisons use explicit numeric tolerances; six optional full pipelines write descriptor tables. The acquisition PSF and exterior-air level are known in the simulated images. This is not a real-scanner calibration or generalised experimental accuracy claim.

## Evidence
`historical_test`, `research_test`, `historical_development`, `development_subpixel`, `development_legacy`: standard geometry-grouped synthetic campaigns. `full_ct_*`, `colour_*` and `background_*`: further standard-mode diagnostics. `calibrated/`: archived calibrated segmentation comparisons, sensitivity summaries and six complete descriptor pipeline summaries. Prior environment/source fingerprints are retained as provenance, not asserted to be fingerprints of v1.0.0. `research_core_sha256.json` identifies this exact repository source/test/example/generator snapshot.

Real photographs, CT sections, masks, calibration inputs, real-data results and manuscript figures are held separately pending release permission; the experimental examples cannot be independently replayed from this snapshot alone. The 40 original synthetic files identified in `../DATA_LICENSE.txt` are licensed under CC BY 4.0. The software and its documentation remain AGPL-3.0-only. Rights clearance and the final code/data availability statement must be confirmed before public release.
