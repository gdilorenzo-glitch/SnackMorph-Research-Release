"""Exploratory colour-profile audit against nominal sRGB point samples, not calibrated camera data."""
import argparse,json,contextlib,traceback
from pathlib import Path
import cv2,numpy as np,pandas as pd
from PIL import Image
from scipy.optimize import linear_sum_assignment
from snackmorph import jpeg

def main():
 p=argparse.ArgumentParser(); p.add_argument('--data',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--ids',nargs='+',required=True); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=False); cv2.setNumThreads(1)
 truth=pd.read_csv(a.data/'objects_truth.csv'); profiles=pd.read_csv(a.data/'profiles_truth.csv'); allrows=[]; logs=[]
 for iid in a.ids:
  d=a.out/iid; d.mkdir(); log={'image_id':iid}
  try:
   im,samples=jpeg.segment_photo(str(a.data/'images'/f'{iid}.jpg'),6); lab,bg=jpeg.photo_lab(im,samples)
   layout={(r,c):('synthetic',r*3+c,.2) for r in range(6) for c in range(3)}
   cols,cp,ref=jpeg.colour_tables({iid:(im,samples,lab,bg)},{iid:[('synthetic',0)]},cell_layouts={iid:layout}); fits=jpeg.fit_colour_profiles(cp)
   cols.to_csv(d/'body.csv',index=False); cp.to_csv(d/'profiles.csv',index=False); fits.to_csv(d/'fits.csv',index=False)
   labels=np.asarray(Image.open(a.data/'labels'/f'{iid}.png')); preds=[]
   for (r,c),v in sorted(samples.items()):
    y0,y1,x0,x1=v['box']; sl=(slice(y0,y1),slice(x0,x1))
    for k,name in enumerate(('A','B'),1):
     m=v[name]; sid=f'synthetic|0|synthetic|{r*3+c}|0.2|{k}'; preds.append((sid,sl,m))
   area=np.bincount(labels.ravel(),minlength=37)[1:37]; ov=np.array([np.bincount(labels[sl][m],minlength=37)[1:37] for _,sl,m in preds]); union=np.array([m.sum() for _,_,m in preds])[:,None]+area-ov; pi,ti=linear_sum_assignment(-ov/np.maximum(union,1))
   for i,j in zip(pi,ti):
    if ov[i,j]<=0: continue
    sid,sl,m=preds[i]; q=cp[cp.id==sid].sort_values('posizione'); r=profiles[(profiles.image_id==iid)&(profiles.label==j+1)].sort_values('fraction'); yy,xx=np.nonzero(m); ax=jpeg.axis_pca(jpeg.clean(m)); direction=r[['centre_x_px','centre_y_px']].iloc[-1].to_numpy()-r[['centre_x_px','centre_y_px']].iloc[0].to_numpy(); rev=np.dot(ax[-1]-ax[0],direction)<0
    # True profile is symmetric for these gradient groups; match by coordinate, not by minimum error.
    if rev: q=q.assign(posizione=100-q.posizione).sort_values('posizione')
    ff=q.posizione.to_numpy()/100; end=(ff<=.1000001)|(ff>=.8999999)
    for ch, col in [('L','Lc'),('a','ac'),('b','bc')]:
     yy=q[col].to_numpy(); nominal=np.interp(ff,r.fraction,r['nominal_'+ch]); a0=yy[end].mean(); b0=nominal[end].mean()
     if not np.isfinite(a0*b0) or abs(a0)<1e-8 or abs(b0)<1e-8: continue
     for f,y,z in zip(ff,yy/a0,nominal/b0): allrows.append(dict(image_id=iid,label=j+1,channel=ch,fraction=f,normalized_pred=y,normalized_nominal=z,abs_error=abs(y-z)))
   log.update(status='completed',cells=len(samples),body_rows=len(cols),profile_rows=len(cp),fit_rows=len(fits),finite_fit_fields={c:int(np.isfinite(fits[c]).sum()) for c in fits if c.startswith('R2_')},background_lab=list(map(float,bg)),Lref=ref)
  except Exception as e: log.update(status='failed',error=repr(e)); (d/'error.txt').write_text(traceback.format_exc())
  logs.append(log); (d/'log.json').write_text(json.dumps(log,indent=2)); print(iid,log['status'],flush=True)
 pd.DataFrame(allrows).to_csv(a.out/'colour_nominal_comparison.csv',index=False); (a.out/'logs.json').write_text(json.dumps(logs,indent=2))
if __name__=='__main__': main()
