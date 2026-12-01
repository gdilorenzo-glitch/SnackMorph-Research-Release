"""Controlled Lab shift, jointly processed images; diagnostic, not camera calibration."""
import argparse,json
from pathlib import Path
import cv2,numpy as np,pandas as pd
from scipy.optimize import linear_sum_assignment
from snackmorph import jpeg

def main():
 p=argparse.ArgumentParser(); p.add_argument('--data',type=Path,required=True); p.add_argument('--out',type=Path,required=True); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=False); cv2.setNumThreads(1)
 layout={(r,c):('synthetic',r*3+c,.2) for r in range(6) for c in range(3)}; allr=[]; logs=[]
 for iid in ('J10_clean','J12_clean'):
  d=a.out/iid; d.mkdir(); im=cv2.imread(str(a.data/'images'/f'{iid}.jpg')); base=cv2.cvtColor(im.astype('float32')/255,cv2.COLOR_BGR2LAB)
  for n,shift in [('base',(0,0,0)),('shift',(-5,3,-3))]:
   pix=im if n=='base' else np.rint(np.clip(cv2.cvtColor(base+np.array(shift,np.float32),cv2.COLOR_LAB2BGR),0,1)*255).astype('uint8'); cv2.imwrite(str(d/f'{n}.png'),pix)
  photos={}; lots={}; layouts={}
  for n in ('base','shift'):
   img,samples=jpeg.segment_photo(str(d/f'{n}.png'),6); lab,bg=jpeg.photo_lab(img,samples); photos[n]=(img,samples,lab,bg); lots[n]=[(n,0)]; layouts[n]=layout
  c,cp,ref=jpeg.colour_tables(photos,lots,cell_layouts=layouts); c.to_csv(d/'body.csv',index=False); cp.to_csv(d/'profiles.csv',index=False)
  keys=['tecnologia','potenza','tau','campione']; b=c[c.lotto=='base'].set_index(keys); s=c[c.lotto=='shift'].set_index(keys)
  # Verify A/B assignment using mask overlap on full coordinates, not only cell IDs.
  masks=[]
  for n in ('base','shift'):
   m={}
   for (r,cl),v in photos[n][1].items():
    y0,y1,x0,x1=v['box'];
    for i,k in enumerate(('A','B'),1):
     f=np.zeros(im.shape[:2],bool); f[y0:y1,x0:x1]=v[k]; m[('synthetic',r*3+cl,.2,i)]=f
   masks.append(m)
  # Pair spatially, not by A/B name. Restrict overlap calculation to each cell.
  pairs=[]; ds=[]
  for cell in range(18):
   kb=[k for k in masks[0] if k[1]==cell]; ks=[k for k in masks[1] if k[1]==cell]
   mat=np.array([[2*np.count_nonzero(masks[0][i]&masks[1][j])/max(1,masks[0][i].sum()+masks[1][j].sum()) for j in ks] for i in kb]); ii,jj=linear_sum_assignment(-mat)
   for i,j in zip(ii,jj):
    if mat[i,j]<=0: continue
    k,l=kb[i],ks[j]; di=float(mat[i,j]); ds.append(di); pairs.append((k,l))
    for ch,cor in [('L','Lc'),('a','ac'),('b','bc')]: allr.append(dict(image_id=iid,cell=k[1],sample_base=k[3],sample_shift=l[3],channel=ch,dice=di,raw_signed_difference=s.loc[l,ch]-b.loc[k,ch],corrected_signed_difference=s.loc[l,cor]-b.loc[k,cor]))
  logs.append(dict(image_id=iid,nominal_lab_shift=[-5,3,-3],background_base=photos['base'][3].tolist(),background_shifted=photos['shift'][3].tolist(),shared_Lref=ref,matched_objects=len(ds),minimum_mask_dice=min(ds),swapped_labels=sum(k[3]!=l[3] for k,l in pairs)))
 pd.DataFrame(allr).to_csv(a.out/'correction.csv',index=False); (a.out/'logs.json').write_text(json.dumps(logs,indent=2)); print(json.dumps(logs,indent=2))
if __name__=='__main__': main()
