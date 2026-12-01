import numpy as np
from snackmorph import jpeg, vox

def test_subpixel_axis_aligned_width():
    m=np.zeros((41,41),bool); m[5:36,15:25]=True
    w,_,_=jpeg.chord_subpixel(m,19.5,20,1,0)
    assert np.isclose(w,10)

def test_profile_table_width_method(monkeypatch):
    import pandas as pd
    calls=[]
    def fake_width(mask, *, method):
        calls.append(method)
        return {f: 10.0 if f==.5 else 8.0 for f in jpeg.FRACS}, 50.0
    monkeypatch.setattr(jpeg, 'width_normals', fake_width)
    samples={(0,0):{'A':np.ones((2,2),bool),'B':np.ones((2,2),bool)}}
    cal=pd.DataFrame([dict(lotto='B-02',t_gg=0,tecnologia='MW',potenza=40,tau=.2,d_ini=1.,d_cal=2.)])
    a=jpeg.profile_table(samples,'B02_0',[('B-02',0)],cal)
    b=jpeg.profile_table(samples,'B02_0',[('B-02',0)],cal,width_method='subpixel')
    assert calls==['legacy','legacy','subpixel','subpixel']
    assert len(b)==46 and np.allclose(b.loc[b.f==.5,'D'],2.)
    pd.testing.assert_frame_equal(a,b)
