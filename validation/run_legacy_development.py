"""Replay development JPEG cases using legacy width estimator (frozen code)."""
import argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import cv2, pandas as pd, json
from run_research_benchmark import jpeg_case

def run(t):
 root,row,truth,profiles=t; cv2.setNumThreads(1)
 return row.image_id,jpeg_case(root,row,truth,profiles,candidate=False)

def main():
 p=argparse.ArgumentParser(); p.add_argument('--data',type=Path,required=True); p.add_argument('--out',type=Path,required=True); p.add_argument('--workers',type=int,default=2); a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=False)
 root=a.data/'JPEG'; m=pd.read_csv(root/'manifest.csv'); t=pd.read_csv(root/'objects_truth.csv'); pr=pd.read_csv(root/'profiles_truth.csv'); tasks=[(root,SimpleNamespace(**r._asdict()),t[t.image_id==r.image_id],pr[pr.image_id==r.image_id]) for r in m[m.split=='development'].itertuples(index=False)]
 with ProcessPoolExecutor(max_workers=a.workers) as pool:
  for iid,(records,widths,log) in pool.map(run,tasks):
   d=a.out/iid; d.mkdir(); pd.DataFrame(records).to_csv(d/'metrics.csv',index=False); pd.DataFrame(widths).to_csv(d/'widths.csv',index=False); (d/'log.json').write_text(json.dumps(log,indent=2,default=str)); print(iid,flush=True)
 for name in ['metrics','widths']:
  pd.concat([pd.read_csv(x) for x in sorted(a.out.glob('*/'+name+'.csv'))],ignore_index=True).to_csv(a.out/('jpeg_'+name+'.csv'),index=False)
if __name__=='__main__': main()
