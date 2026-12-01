"""Replay the synthetic acquisition-calibration campaign using installed Research dev3.
The geometry definitions, image conditions and metrics are unchanged from the study.
No experimental images or alternate source snapshots are required.
"""
import argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import contextlib
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from snackmorph import vox
G=['spheres_B','channels_B','lamella_B','lamella_C','ellipsoids_B','network_B'];P=[8.9,17.8,26.7,35.6];C=['clean','blur_noise','low_contrast']
def phantom(g,p,c):
 n=int(np.ceil(1350/p)); z,y,x=np.ogrid[:n,:n,:n]; z=(z-(n-1)/2)*p+13.; y=(y-(n-1)/2)*p-9.; x=(x-(n-1)/2)*p+19.
 roi=np.broadcast_to((x*x+y*y<=495**2)&(abs(z)<=505),(n,n,n)).copy(); pore=np.zeros_like(roi)
 if g=='spheres_B':
  for cz,cy,cx,r in [(-175,-185,-170,109),(180,155,-170,142),(-80,-150,170,95),(150,150,175,125)]:pore|=(z-cz)**2+(y-cy)**2+(x-cx)**2<=r*r
 elif g=='channels_B':
  for cy,cx,r in [(0,0,97),(218,20,88),(-215,0,107),(15,210,76),(0,-220,112)]:pore|=np.broadcast_to((y-cy)**2+(x-cx)**2<=r*r,roi.shape)
 elif g=='lamella_B':pore|=np.broadcast_to(np.mod(z+505+57,105+223)>=105,roi.shape)
 elif g=='lamella_C':pore|=np.broadcast_to(np.mod(z+505+81,166+191)>=166,roi.shape)
 elif g=='ellipsoids_B':
  co,si=np.cos(.54),np.sin(.54)
  for cy,cx in [(-175,-178),(175,-178),(-175,178),(175,178)]:
   xx=x-cx; yy=y-cy;u=co*z+si*xx;v=-si*z+co*xx;pore|=(u/178)**2+(v/93)**2+(yy/103)**2<=1
 else:
  for a in [-176,0,176]:
   for b in [-176,0,176]:
    pore|=np.broadcast_to((x-a)**2+(y-b)**2<=72**2,roi.shape);pore|=np.broadcast_to((z-a)**2+(x-b)**2<=72**2,roi.shape);pore|=np.broadcast_to((z-a)**2+(y-b)**2<=72**2,roi.shape)
 pore&=roi; solid=roi&~pore; arr=np.full(roi.shape,380,np.float32);arr[solid]=5100 if c!='low_contrast' else 1360
 blur=0 if c=='clean' else (16 if c=='blur_noise' else 12)/p
 if blur:
  arr=ndi.gaussian_filter(arr,blur);rng=np.random.default_rng(2026120200+G.index(g)*100+P.index(p)*3+C.index(c));arr+=rng.normal(0,55 if c=='blur_noise' else 95,arr.shape).astype(np.float32)
 return np.clip(np.rint(arr),0,65535).astype('float32'),roi,pore,blur,380.

def metrics(pred,roi,truth,T):
 v=roi.sum(); dice=2*np.count_nonzero(pred&truth)/max(pred.sum()+truth.sum(),1);local=[]
 for ax in range(3):
  axes=tuple(i for i in range(3) if i!=ax); r=roi.sum(axis=axes); e=100*(pred.sum(axis=axes).astype(float)-truth.sum(axis=axes))/np.maximum(r,1);local.extend(abs(e[r>=50]))
 return dict(threshold=T,truth_porosity=truth.sum()/v,porosity=pred.sum()/v,error_pp=100*(int(pred.sum())-int(truth.sum()))/v,dice=dice,component_ref=ndi.label(truth)[1],component_pred=ndi.label(pred)[1],local_max_pp=max(local),local_mae_pp=float(np.mean(local)))

def run(task):
    g,p,c=task
    img,roi,truth,psf,air=phantom(g,p,c)
    img,roi,info=vox.prepare_working(img,roi,1,vox.PAD_VOXELS)
    truth=truth[tuple(slice(o,o+s) for o,s in zip(info['origin'],info['shape']))]
    rows=[]
    for mode in ('baseline','calibrated','psf_minus20','psf_plus20'):
        if mode=='baseline':
            _,T,_,pred,_=vox.segment(img,roi,vox.SEG_SIGMA,vox.THRESHOLD,vox.MIN_OBJECT_VOXELS)
        else:
            factor={'calibrated':1.,'psf_minus20':.8,'psf_plus20':1.2}[mode]
            _,T,_,pred,_=vox.segment_calibrated(img,roi,psf*factor,air)
        rows.append(dict(geometry=g,pitch_um=p,condition=c,mode=mode,**metrics(pred,roi,truth,T)))
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--workers',type=int,default=1)
    ap.add_argument('--pilot',action='store_true',help='Six cases at 26.7 um, blur/noise only')
    ap.add_argument('--full-pipeline',action='store_true',help='Also execute six complete calibrated descriptor workflows')
    args=ap.parse_args()
    if args.workers<1: ap.error('workers must be positive')
    args.out.mkdir(parents=True,exist_ok=False)
    tasks=[(g,p,c) for g in G for p in P for c in C if not args.pilot or (p==26.7 and c=='blur_noise')]
    rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(run,tasks):
            rows.extend(result); print(result[0]['geometry'],result[0]['pitch_um'],result[0]['condition'],flush=True)
    df=pd.DataFrame(rows); df.to_csv(args.out/'metrics.csv',index=False)
    ref=pd.read_csv(Path(__file__).parent/'evidence/calibrated/calibrated_experiment.csv')
    keys=['geometry','pitch_um','condition','mode']; a=df.merge(ref,on=keys,suffixes=('_new','_ref'),validate='one_to_one')
    if len(a)!=len(df): raise AssertionError('Missing reference rows')
    diffs={k:float(np.max(np.abs(a[k+'_new']-a[k+'_ref']))) for k in df.columns if k not in keys}
    print('Maximum absolute differences:',diffs)
    # Floating-point threshold differences can be platform-dependent; no tolerance on counts.
    for k in diffs:
        np.testing.assert_allclose(a[k+'_new'],a[k+'_ref'],rtol=1e-6 if k=='threshold' else 1e-8,atol=1e-6 if k=='threshold' else 1e-8)
    df['count_ok']=df.component_ref==df.component_pred
    summary=df.groupby('mode').agg(n=('dice','size'),median_abs_pp=('error_pp',lambda s:s.abs().median()),max_abs_pp=('error_pp',lambda s:s.abs().max()),median_dice=('dice','median'),min_dice=('dice','min'),max_slice_pp=('local_max_pp','max'),count_ok=('count_ok','sum'))
    summary.to_csv(args.out/'summary.csv');print(summary.to_string())
    if args.full_pipeline:
        vox.SAVE_EXAMPLES=False;vox._edt_mod=vox._sitk=None
        for g in G:
            img,roi,truth,psf,air=phantom(g,26.7,'blur_noise')
            out=args.out/'full_pipeline'/g;out.mkdir(parents=True)
            with (out/'pipeline.log').open('w') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
                s,_,_=vox.analyze_volume(img,roi,str(out/'case'),26.7,1,acquisition_psf_sigma_vox=psf,exterior_air_level=air)
            pd.DataFrame([s]).to_csv(out/'summary.csv',index=False)
            print('Full pipeline:',g,flush=True)
if __name__=='__main__':main()
