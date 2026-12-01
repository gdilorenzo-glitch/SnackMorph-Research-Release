import argparse,json
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description='SnackMorph Research internal preview')
    sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('jpeg'); a.add_argument('image'); a.add_argument('calibration'); a.add_argument('output'); a.add_argument('--photo-key',required=True); a.add_argument('--lot',required=True); a.add_argument('--day',type=int,choices=[0,15,30],required=True); a.add_argument('--rows',type=int,required=True); a.add_argument('--crop',type=int,nargs=4); a.add_argument('--width-method',choices=['legacy','subpixel'],default='legacy'); a.add_argument('--layout-json')
    a=sub.add_parser('vox'); a.add_argument('volume'); a.add_argument('output'); a.add_argument('--step',type=int,required=True); a.add_argument('--roi',required=True); a.add_argument('--sampling-mode',choices=['media','ogni N'],required=True); a.add_argument('--alignment-note',required=True); a.add_argument('--acquisition-psf-sigma-vox',type=float); a.add_argument('--exterior-air-level',type=float)
    a=sub.add_parser('verify'); a.add_argument('output')
    x=p.parse_args()
    if x.command=='jpeg':
        from .workflows import run_jpeg
        layout=None
        if x.layout_json:
            records=json.loads(Path(x.layout_json).read_text()); layout={(r['row'],r['col']):(r['configuration'],r['power'],r['tau']) for r in records}
            if len(layout)!=len(records): p.error('Duplicate layout cells')
        run_jpeg(x.image,x.calibration,x.output,photo_key=x.photo_key,lots=[(x.lot,x.day)],nrows=x.rows,crop=x.crop,width_method=x.width_method,cell_layout=layout)
    elif x.command=='vox':
        from .workflows import run_vox
        run_vox(x.volume,x.output,step=x.step,roi_path=x.roi,sampling_mode=x.sampling_mode,alignment_note=x.alignment_note,acquisition_psf_sigma_vox=x.acquisition_psf_sigma_vox,exterior_air_level=x.exterior_air_level)
    else:
        from .verification import run
        print(json.dumps(run(x.output),indent=2))
if __name__=='__main__': main()
