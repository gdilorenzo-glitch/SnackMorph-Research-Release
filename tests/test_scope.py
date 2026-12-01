import importlib.util
import numpy as np
import pytest
from snackmorph import vox,jpeg
from snackmorph.workflows import run_vox

def test_scope():
    assert importlib.util.find_spec('snackmorph.physical') is None
    assert importlib.util.find_spec('snackmorph.statistics') is None
    assert not hasattr(vox,'roi_volume')

def test_layout():
    assert jpeg.layout('demo_0',5,0,'demo',cell_layout={(5,0):('MWF',40,.25)})==('MWF',40,.25)

def test_no_roi(tmp_path):
    with pytest.raises(ValueError,match='External'): run_vox('none',tmp_path/'out',step=1,roi_path=None,sampling_mode='media',alignment_note='test')
    assert not (tmp_path/'out').exists()
@pytest.mark.parametrize('bad',[np.zeros((4,4,4),bool),np.ones((4,4,4),np.uint8),np.ones((2,2,2),bool)])
def test_invalid_roi(tmp_path,bad):
    p=tmp_path/'x.vox';vox.write_vox(str(p),np.ones((4,4,4),np.uint16),35.6);r=tmp_path/'r.npy';np.save(r,bad)
    with pytest.raises(ValueError,match='ROI'):run_vox(p,tmp_path/'out',step=1,roi_path=r,sampling_mode='media',alignment_note='test')
    assert not (tmp_path/'out').exists()
