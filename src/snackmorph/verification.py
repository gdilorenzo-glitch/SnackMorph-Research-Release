"""Small synthetic diagnostic, not validation."""
from pathlib import Path
import json, tempfile
import numpy as np
import pandas as pd
from . import jpeg,vox
from .workflows import run_vox

def run(output):
    out=Path(output); out.mkdir(parents=True,exist_ok=False)
    f=np.array(jpeg.FRACS); fit=jpeg.fit_profile(f,jpeg.profile_model(f,5.5,4.4,.4,5.6),5.5)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); z,y,x=np.ogrid[:40,:48,:48]; roi=(z-20)**2+(y-24)**2+(x-24)**2<18**2
        pores=(((z-20)**2+(y-21)**2+(x-24)**2<8**2)|((z-20)**2+(y-32)**2+(x-24)**2<6**2))&roi
        vox.write_vox(str(td/'demo.vox'),np.where(roi&~pores,15000,300).astype(np.uint16),35.6);np.save(td/'roi.npy',roi)
        summary=run_vox(td/'demo.vox',out/'ct',step=1,roi_path=td/'roi.npy',sampling_mode='ogni N',alignment_note='Synthetic shared grid, ZYX, origin 0')
    result={'jpeg_profile_Pk':fit['Pk'],'jpeg_profile_Pk_ref':1.8,'ct_porosity':summary['porosita_totale'],'ct_porosity_ref':float(pores.sum()/roi.sum()),'interpretation':'Synthetic smoke diagnostic only'}
    (out/'metrics.json').write_text(json.dumps(result,indent=2)); return result
