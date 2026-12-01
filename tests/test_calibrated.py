import json
from pathlib import Path
import numpy as np
import pytest
from snackmorph import vox
from snackmorph.workflows import run_vox

def test_calibrated_demo(tmp_path):
    demo=Path(__file__).resolve().parents[1]/'examples/demo'
    truth=json.loads((demo/'truth.json').read_text())['porosity_fraction']
    s=run_vox(demo/'demo.vox',tmp_path/'out',step=1,roi_path=demo/'roi.npy',sampling_mode='media',alignment_note='Synthetic aligned ZYX',acquisition_psf_sigma_vox=0,exterior_air_level=400)
    assert np.isclose(s['porosita_totale'],truth,atol=1e-8)
    assert s['phase_mode']=='calibrated'
    assert json.loads((tmp_path/'out/run.json').read_text())['acquisition_psf_sigma_vox']==0

def test_calibrated_missing_pair(tmp_path):
    with pytest.raises(ValueError,match='both'):
        run_vox('none',tmp_path/'out',step=1,roi_path='none',sampling_mode='media',alignment_note='test',acquisition_psf_sigma_vox=1)

def test_calibrated_sampling_guard(tmp_path):
    with pytest.raises(ValueError,match='native grid'):
        run_vox('none',tmp_path/'out',step=2,roi_path='none',sampling_mode='media',alignment_note='test',acquisition_psf_sigma_vox=1,exterior_air_level=400)
