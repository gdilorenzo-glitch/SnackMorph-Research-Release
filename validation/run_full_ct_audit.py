"""Research-only end-to-end diagnostic. No tuning; references distinguished from invariants."""
import argparse, json, math, time, traceback, contextlib, platform
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from snackmorph import vox

def run(task):
 root, out, row, feats=task
 vid=row['volume_id']; folder=root/vid; d=out/vid; d.mkdir(parents=True,exist_ok=True)
 rec={k:row[k] for k in ('volume_id','group','split','family','variant','pitch_um')}; t=time.perf_counter()
 try:
  vox._edt_mod=vox._sitk=None
  # Disable optional image exports only; all numerical paths enabled.
  vox.SAVE_EXAMPLES=False
  assert vox.RUN_3D and vox.RUN_2D and vox.COMPUTE_THICKNESS and vox.COMPUTE_PORE_OBJECTS and vox.COMPUTE_ANISOTROPY
  path=str(folder/f'{vid}.VOX'); st=vox.resolve_settings(path); reader=vox.open_volume(path,st); raw=vox.sample_volume(reader,'ogni N',1,1,1)
  with np.load(folder/'truth.npz',allow_pickle=False) as f: roi=f['roi']; pores=f['pores']; solid=f['solid']
  p=float(row['pitch_um']); stem=str(d/vid)
  with (d/'pipeline.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
   s,dist,df=vox.analyze_volume(raw,roi,stem,p,1)
  pd.DataFrame([s]).to_csv(d/'summary.csv',index=False)
  rec.update(status='completed',porosity_ref=row['porosity_total'],porosity_pred=s['porosita_totale'],porosity_error_pp=100*(s['porosita_totale']-row['porosity_total']),component_ref=row['connected_pore_components_6'],component_pred=s['n_pori_connessi'],roi_volume_error_mm3=s['volume_roi_mm3']-row['roi_mm3'],phase_closure_error=abs(s['porosita_totale']-s['porosita_aperta']-s['porosita_chiusa']))
  rec['missing_output_keys']=';'.join(k for k in ['numero_di_euler','densita_connettivita_per_mm3','superficie_specifica_per_volume_roi_1_per_mm','DA_MIL_max_su_min','parete_spessore_mediana_um','poro_spessore_mediana_um','n_pori_separati','pori_diametro_equivalente_mediano_um','2D_z_n_slice','2D_y_n_slice','2D_x_n_slice'] if k not in s or not np.isfinite(s[k]))
  # Independent discrete slice porosity from reference masks, using reported physical coordinate.
  ref=[]
  for _,r in df.iterrows():
   ax={'z':0,'y':1,'x':2}[r.piano]; idx=round(r.posizione_mm*1000/p); a=np.take(roi,idx,axis=ax); b=np.take(pores,idx,axis=ax)
   ref.append(b.sum()/a.sum())
  df['truth_porosity']=ref; df['error_pp']=100*(df.porosita_2D-df.truth_porosity); df.to_csv(d/'slice_reference.csv',index=False)
  rec.update(slices=len(df),slice_porosity_mae_pp=float(df.error_pp.abs().mean()),slice_porosity_max_abs_pp=float(df.error_pp.abs().max()))
  for k,v in dist.items(): rec[k+'_histogram_sum']=float(v.frazione_volume.sum())
  # Closed non-overlapping spherical cavities: analytic continuous reference, separate from discrete mask counts.
  if row['family']=='closed_spheres':
   n=len(feats); diameter=feats[0]['diameter_um']; rec.update(sphere_count_ref=n,sphere_diameter_ref_um=diameter,euler_ref=1+n,euler_pred=s.get('numero_di_euler',np.nan),sphere_watershed_count=s['n_pori_separati'],sphere_equiv_diam_pred_um=s.get('pori_diametro_equivalente_mediano_um',np.nan),sphere_feret_min_pred_um=s.get('pori_feret_min_um_medio',np.nan),sphere_feret_max_pred_um=s.get('pori_feret_max_um_medio',np.nan),sphere_DA_pred=s.get('DA_MIL_max_su_min',np.nan))
   # All spherical surfaces lie in eroded ROI; denominator follows documented inner ROI convention.
   inner=ndi.binary_erosion(roi,iterations=vox.SURFACE_EROSION)
   rec['sphere_specific_surface_ref_mm_inv']=n*math.pi*diameter**2/(inner.sum()*p**3)*1000
   rec['sphere_specific_surface_pred_mm_inv']=s.get('superficie_specifica_per_volume_roi_1_per_mm',np.nan)
  # Lamellae and network: no unsupported scalar analytical MIL/Feret truth.
 except Exception as e:
  rec.update(status='failed',error=repr(e)); (d/'error.log').write_text(traceback.format_exc())
 rec['seconds']=time.perf_counter()-t; (d/'audit.json').write_text(json.dumps(rec,indent=2,default=str)); return rec

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--data',type=Path,required=True); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--workers',type=int,default=2); ap.add_argument('--ids',nargs='*'); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=False)
 m=pd.read_csv(a.data/'manifest_truth.csv'); f=json.loads((a.data/'primitive_geometry.json').read_text());
 if a.ids: m=m[m.volume_id.isin(a.ids)]; assert len(m)==len(set(a.ids))
 tasks=[(a.data,a.out,r,[x for x in f if x['group']==r['group']]) for r in m.to_dict('records')]
 with ProcessPoolExecutor(max_workers=a.workers) as pool:
  for r in pool.map(run,tasks): print(r['volume_id'],r['status'],r.get('seconds'),flush=True)
 rows=[json.loads(p.read_text()) for p in sorted(a.out.glob('*/audit.json'))]; pd.DataFrame(rows).to_csv(a.out/'full_ct_audit.csv',index=False)
if __name__=='__main__': main()
