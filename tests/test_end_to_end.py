from pathlib import Path
import pandas as pd
import numpy as np
from snackmorph.workflows import run_vox

def test_known_roi_end_to_end(tmp_path):
    demo=Path(__file__).resolve().parents[1]/'examples/demo'
    summary=run_vox(demo/'demo.vox',tmp_path/'out',step=1,roi_path=demo/'roi.npy',sampling_mode='media',alignment_note='Synthetic aligned ZYX grid, origin 0')
    assert np.isclose(summary['porosita_totale'],0.12146648561905937,atol=1e-8)
    for key in ['parete_spessore_mediana_um','poro_spessore_mediana_um','DA_MIL_max_su_min']:
        assert np.isfinite(summary[key])
    assert (tmp_path/'out/scan_2D.csv').exists()
