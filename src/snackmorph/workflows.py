"""Explicit local entry points; never overwrite inputs. Not a validated web service."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from . import jpeg, vox

def run_jpeg(path, calibration_csv, output, *, photo_key, lots, nrows, crop=None, width_method="legacy", cell_layout=None):
    if cell_layout is None and nrows != (10 if photo_key.endswith("_0") else 6): raise ValueError("Explicit layout required for nonstandard grids")
    if cell_layout is not None and set(cell_layout)!={(r,c) for r in range(nrows) for c in range(3)}: raise ValueError("Layout must cover each cell")
    out=Path(output); out.mkdir(parents=True,exist_ok=False)
    im,samples=jpeg.segment_photo(str(path),nrows,crop)
    if len(samples)!=nrows*3:
        raise ValueError(f'Expected {nrows*3} grid cells; detected {len(samples)}')
    cal=jpeg.load_caliper(calibration_csv)
    prof=jpeg.profile_table(samples,photo_key,lots,cal,width_method=width_method,cell_layout=cell_layout)
    if prof.empty: raise ValueError('No matching calibration rows')
    fit=jpeg.fit_all_profiles(prof)
    lab,bg=jpeg.photo_lab(im,samples)
    col,cp,ref=jpeg.colour_tables({photo_key:(im,samples,lab,bg)},{photo_key:lots},cell_layouts=None if cell_layout is None else {photo_key:cell_layout})
    cm=jpeg.fit_colour_profiles(cp)
    import cv2
    cv2.imwrite(str(out/'overlay.png'),cv2.cvtColor(jpeg.overlay_photo(im,samples),cv2.COLOR_RGB2BGR))
    for name,df in [('profiles',prof),('fit_legacy',fit),('fit_explicit_units',jpeg.explicit_amplitude(fit)),('colour',jpeg.colour_descriptors(col)),('colour_profiles',cp),('colour_fit',cm)]:
        df.to_csv(out/(name+'.csv'),index=False)
    (out/'run.json').write_text(json.dumps(dict(width_method=width_method,photo_key=photo_key,lots=lots,nrows=nrows,crop=crop,detected_cells=len(samples),fitted_samples=len(fit),expected_samples=2*len(samples)*len(lots),colour_Lref=float(ref),colour_reference_scope='single photograph; original cross-photo Lref requires joint processing'),indent=2))
    return fit

def run_vox(path, output, *, step, roi_path, sampling_mode, alignment_note, acquisition_psf_sigma_vox=None, exterior_air_level=None):
    if type(step) is not int or step<1: raise ValueError('Positive integer step required')
    if roi_path is None: raise ValueError('External ROI required')
    if sampling_mode not in ('media','ogni N'): raise ValueError('Explicit sampling mode required')
    if not alignment_note.strip(): raise ValueError('Document mask origin/orientation and sampling alignment')
    if (acquisition_psf_sigma_vox is None) != (exterior_air_level is None): raise ValueError('Specify both PSF sigma and exterior air level')
    if acquisition_psf_sigma_vox is not None:
        if step!=1 or vox.ANALYSIS_DS!=1: raise ValueError('Calibrated mode currently requires unsampled native grid')
        if not np.isfinite(acquisition_psf_sigma_vox) or acquisition_psf_sigma_vox<0 or not np.isfinite(exterior_air_level): raise ValueError('Invalid acquisition calibration')
    st=vox.resolve_settings(str(path))
    if not np.isfinite(st['pitch']) or st['pitch']<=0: raise ValueError('Positive finite voxel pitch required')
    reader=vox.open_volume(str(path),st); expected=tuple(n//step for n in reader.shape)
    roi=np.load(roi_path,allow_pickle=False)
    if roi.dtype!=bool or roi.shape!=expected or not roi.any(): raise ValueError('ROI must be nonempty boolean .npy on sampled ZYX grid')
    out=Path(output); out.mkdir(parents=True,exist_ok=False)
    red=vox.sample_volume(reader,sampling_mode,step,step,step); pitch=st['pitch']*step
    np.save(out/'roi.npy',roi)
    summary,_,_=vox.analyze_volume(red,roi,str(out/'scan'),pitch,vox.ANALYSIS_DS,acquisition_psf_sigma_vox=acquisition_psf_sigma_vox,exterior_air_level=exterior_air_level)
    pd.DataFrame([summary]).to_csv(out/'summary.csv',index=False)
    (out/'run.json').write_text(json.dumps(dict(sampling_step=step,sampling_mode=sampling_mode,original_shape_zyx=reader.shape,sampled_shape_zyx=expected,pitch_original_um=st['pitch'],working_voxel_um=pitch*vox.ANALYSIS_DS,roi_mode='supplied',alignment_note=alignment_note,alignment_independently_verified=False,parameter_policy='fixed defaults',phase_mode='legacy' if acquisition_psf_sigma_vox is None else 'calibrated',acquisition_psf_sigma_vox=acquisition_psf_sigma_vox,exterior_air_level=exterior_air_level,fast_edt_available=vox._edt_mod is not None,fast_sitk_available=vox._sitk is not None),indent=2,default=str))
    return summary
