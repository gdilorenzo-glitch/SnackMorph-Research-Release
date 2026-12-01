# SnackMorph Research — 1.0.0

SnackMorph Research is a Python workflow for spatially resolved multiscale characterisation of expanded food materials. It combines curved-axis diameter measurements, longitudinal expansion and relative colour models, and three-dimensional microstructural descriptors from X-ray micro-CT volumes with supplied regions of interest.

The software and accompanying original documentation are licensed under [GNU AGPL version 3 only](LICENSE.txt). See [COPYRIGHT.txt](COPYRIGHT.txt) for the copyright notice. The 40 original synthetic data and numerical reference files expressly listed in [DATA_LICENSE.txt](DATA_LICENSE.txt) are licensed separately under CC BY 4.0. Third-party dependencies retain their own licences. This source snapshot is a release candidate pending clearance and final remote checks; it is not an industrial product.

## Scope
- JPEG: controlled three-column photographs, two specimens per cell, legacy and subpixel chord estimators, expansion and colour profiles. Default layout follows the six-/ten-row experiment; an explicit JSON mapping allows different row counts and exposure values. Supply an explicit layout for historical nonstandard times. The calibration aggregation is unchanged: the first diameter record for each condition is used for both specimens. Verify the input data and this convention before scientific use. Colour correction with the single-photo CLI uses one photograph's background; cross-photo correction requires joint use of the Python functions.
- CT: VOX/XML input; external boolean ROI on the sampled ZYX grid is mandatory. The ROI encloses both solid and pores. No automatic ROI generation, no automatic parameter scaling. Standard mode uses fixed analysis defaults. Optional calibrated mode requires a known Gaussian PSF and exterior-air grey level, and the CLI requires step 1. Both historical block-mean (`media`) and regular (`ogni N`) sampling are explicit. Shape checking cannot establish physical alignment. Users must document origin, orientation, pitch, sampling mode and step, including truncation at boundaries. Check outputs, especially topology, thickness and small features.
- The experiment-specific statistical analysis is not part of this package.
- The deterministic synthetic generators and numerical reference tables cover the standard JPEG/CT benchmarks and the calibrated CT sensitivity study; see `validation/REPRODUCIBILITY.md`.

## Installation (separate Python environment)
Python >=3.10, use a fresh venv. From this folder:
```
python -m pip install .
python -m snackmorph --help
```
Install this package in a separate environment because the package exposes the `snackmorph` module. This bundle contains source and examples, not a prebuilt wheel. Dependencies must already be installed or retrievable by pip. Tested locally on Python 3.13, Linux, NumPy 2.3.5, SciPy 1.17.0, scikit-image 0.26.0, OpenCV 4.13.0, pandas 2.2.3; optional EDT/SimpleITK not installed. Windows not tested.

## Example commands (from the source archive)
```
python -m snackmorph jpeg examples/demo/demo.jpg examples/demo/calibration.csv output_jpeg --photo-key demo_15 --lot DEMO --day 15 --rows 1 --layout-json examples/demo/layout.json --width-method subpixel
python -m snackmorph vox examples/demo/demo.vox output_ct --step 1 --roi examples/demo/roi.npy --sampling-mode media --alignment-note "Synthetic shared ZYX grid, origin zero, 35.6 um"
python -m snackmorph verify output_verify
```
Each output directory must not already exist. JPEG demo: 6 synthetic specimens, not a held-out benchmark. CT demo: two spherical pore primitives within a known ROI, voxel pitch 35.6 µm. `truth.json` gives the discrete reference porosity. The demo outputs are not experimental data. 

## Tests
```
python -m pip install -e ".[test]"
python -m pytest -q
```
Tests cover retained functions, exclusions, ROI checks, explicit layout and a small CT workflow. Passing tests do not establish the metrological accuracy of the software. The replay runners and numerical evidence are included; see `validation/REPRODUCIBILITY.md`.

## Repository documentation

- [User guide](docs/USER_GUIDE.md): input conventions, supplied ROI and output interpretation.
- [Reproducibility](validation/REPRODUCIBILITY.md): generation and replay of the retained synthetic benchmark.
- [Citation metadata](CITATION.cff): provisional software citation, no assigned DOI.
- [SoftwareX metadata draft](docs/SOFTWAREX_METADATA_DRAFT.md): fields awaiting release approval.
- `python validation/check_integrity.py` verifies the frozen source, tests, examples and generators against their recorded SHA-256 fingerprints.

GitHub Actions configurations are provided for unit tests and stored-evidence verification on pushes, and for manually triggered standard and calibrated synthetic benchmark replays. The preceding audited development snapshot was successfully replayed in GitHub Actions. The v1.0.0 snapshot changes the licence, version metadata and documentation, not the numerical algorithms; its own remote checks must be completed before release. Bitwise numerical equality across platforms is not required. The replay verifier requires exact identifiers, discrete counts and nonfinite patterns, an absolute tolerance of 1e-7 (zero relative tolerance) for continuous numeric results, the expected 183499 finite entries, and all 13 historical criteria. The tolerance was introduced after the first remote replay exposed a maximum absolute difference of 7.22e-8; it is a regression criterion, not a measurement-accuracy threshold. Exact equality and per-column deviations are reported separately. The full benchmark may require substantial RAM and disk space.

## Optional calibrated micro-CT mode
Use the two flags `--acquisition-psf-sigma-vox` and `--exterior-air-level` together only when independently calibrated for the working grid. The exterior must be approximately air; do not use this correction for contact with high-attenuation fixtures. The PSF is a Gaussian standard deviation in voxels, not FWHM. Standard segmentation is the default. See the user guide and the calibrated synthetic validation protocol. Real experimental data and unpublished manuscript documents are not distributed in this snapshot. Synthetic examples and reference tables listed in DATA_LICENSE.txt are provided under CC BY 4.0 for benchmark reproduction. Public distribution remains subject to rights clearance.
