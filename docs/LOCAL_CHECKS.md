# Release verification

Version 1.0.0 derives from the audited Research dev3 snapshot. The only change within `src`, `tests`, `examples` and `validation/generators` is the package version string in `src/snackmorph/__init__.py`. All numerical algorithms and archived synthetic reference tables are unchanged. The frozen integrity manifest has been regenerated for this version.

The previous development snapshot passed 17 automatic tests and the standard and calibrated synthetic benchmark replays in GitHub Actions. These results refer to that snapshot; v1.0.0 requires its own remote verification. No independent experimental metrology or Windows execution is claimed. Experimental images and volumes are not included.

Local v1.0.0 preparation: 21/21 frozen file fingerprints verified; 17/17 source tests and 17/17 installed-wheel tests passed under Linux/Python 3.13.5. Wheel metadata reports AGPL-3.0-only and includes LICENSE.txt and COPYRIGHT.txt. Archived standard regression: 183499 jointly finite values, maximum absolute difference zero, 13/13 criteria. This is a stored-evidence comparison, not a fresh full benchmark.
