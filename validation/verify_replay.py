"""Compare a replay with scoped historical reference CSVs and evaluate the 13 historical criteria."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd

FILES={'jpeg_metrics.csv':['image_id','label'],'jpeg_widths.csv':['image_id','label','fraction'],'vox_metrics.csv':['volume_id','roi_mode']}

# Cross-platform regression tolerance, not a scientific accuracy threshold.
FLOAT_ATOL = 1e-7
EXPECTED_FINITE = 183499
DISCRETE = {'pred_row', 'pred_col', 'components', 'components_ref',
            'pore_thickness_eval_voxels', 'wall_thickness_eval_voxels'}

def compare(replay,reference):
    report={}; ignored={'runtime_s','error','geometry_error','colour_error'}
    for name,keys in FILES.items():
        a=pd.read_csv(replay/name).set_index(keys).sort_index(); b=pd.read_csv(reference/name).set_index(keys).sort_index()
        if not a.index.equals(b.index): raise AssertionError(f'Key mismatch: {name}')
        if set(a.columns)-ignored != set(b.columns)-ignored: raise AssertionError(f'Column mismatch: {name}')
        if not a.index.is_unique or not b.index.is_unique: raise AssertionError(f'Duplicate keys: {name}')
        cols=[c for c in a.columns.intersection(b.columns) if c not in ignored]
        if not cols: raise AssertionError(f'No columns: {name}')
        n=0; maximum=0.; numeric=[]; other=[]; failures=[]; column_differences={}
        for c in cols:
            if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]) and not pd.api.types.is_bool_dtype(a[c]):
                x=a[c].to_numpy(dtype=float);y=b[c].to_numpy(dtype=float)
                if not (np.array_equal(np.isnan(x),np.isnan(y)) and np.array_equal(np.isposinf(x),np.isposinf(y)) and np.array_equal(np.isneginf(x),np.isneginf(y))): raise AssertionError(f'Nonfinite mismatch: {name}: {c}')
                fin=np.isfinite(x)&np.isfinite(y); n+=int(fin.sum())
                delta=float(np.max(abs(x[fin]-y[fin]))) if fin.any() else 0.
                maximum=max(maximum,delta); numeric.append(c)
                exact=c in DISCRETE or pd.api.types.is_integer_dtype(a[c]) or pd.api.types.is_integer_dtype(b[c])
                limit=0. if exact else FLOAT_ATOL
                column_differences[c]={'max_absolute_difference':delta,'absolute_tolerance':limit}
                if delta>limit: failures.append(c)
            else:
                if not a[c].fillna('NA').equals(b[c].fillna('NA')): raise AssertionError(f'Field mismatch: {name}: {c}')
                other.append(c)
        report[name]={'rows':len(a),'jointly_finite_numeric_entries':n,'max_absolute_difference':maximum,'numeric_columns':numeric,'other_equal_columns':other,'column_differences':column_differences,'failed_numeric_columns':failures}
    return report

def summarize(path):
    j=pd.read_csv(path/'jpeg_metrics.csv');w=pd.read_csv(path/'jpeg_widths.csv');v=pd.read_csv(path/'vox_metrics.csv')
    assert len(j)==2160 and j.image_id.nunique()==60 and len(v)==20 and v.volume_id.nunique()==20
    assert v.status.eq('ok').all(), 'Not all known-ROI volumes completed'
    checks=[]
    def add(name,value,op,limit):checks.append({'criterion':name,'observed':float(value),'operator':op,'limit':limit,'passed':bool(value>=limit if op=='>=' else value<=limit)})
    def relative(g,p,r):return abs((g[p]-g[r])/g[r])*100
    add('JPEG match fraction',j.matched.mean(),'>=',.98)
    table=[]
    for variant,g in j.groupby('variant'):
        ed=relative(g,'ED','ED_ref').median(); dice=g.dice.median();add(f'{variant} median Dice',dice,'>=',.95);add(f'{variant} median absolute relative ED error (%)',ed,'<=',10.)
        table.append({'variant':variant,'expected':len(g),'matched':int(g.matched.sum()),'median_dice':float(dice),'median_absolute_relative_ED_error_pct':float(ed),'median_deltaE76':float(g.deltaE76.median())})
    err=abs(v.porosity_total-v.porosity_total_ref)*100
    add('VOX median pore Dice',v.pore_dice.median(),'>=',.90);add('VOX median absolute porosity error (percentage points)',err.median(),'<=',1.)
    metrics={'jpeg_images':int(j.image_id.nunique()),'jpeg_matched':int(j.matched.sum()),'jpeg_expected':len(j),'jpeg_fits_returned':int(j.fit_ok.sum()),'jpeg_expected_fits':int(j.family.isin(['flat_top','curved_flat_top']).sum()),'chords':len(w),'diameter_MAE_mm':float(abs(w.width_mm-w.width_ref_mm).mean()),'diameter_signed_error_mm':float((w.width_mm-w.width_ref_mm).mean()),'median_absolute_relative_ED_error_pct':float(relative(j,'ED','ED_ref').median()),'maximum_absolute_relative_ED_error_pct':float(relative(j,'ED','ED_ref').max()),'median_deltaE76':float(j.deltaE76.median()),'known_ROI_volumes':len(v),'known_ROI_completed':int(v.status.eq('ok').sum()),'median_pore_Dice':float(v.pore_dice.median()),'minimum_pore_Dice':float(v.pore_dice.min()),'median_absolute_porosity_error_pp':float(err.median()),'maximum_absolute_porosity_error_pp':float(err.max()),'correct_component_counts':int((v.components==v.components_ref).sum()),'median_absolute_relative_pore_thickness_error_pct':float(relative(v,'pore_thickness_um','pore_thickness_ref_um').median())}
    return {'metrics':metrics,'jpeg_table':table,'criteria':checks,'criteria_passed':sum(c['passed'] for c in checks),'criteria_total':len(checks)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    r=compare(a.replay,a.reference); s=summarize(a.replay);s['comparison']=r;s['jointly_finite_numeric_entries']=sum(x['jointly_finite_numeric_entries'] for x in r.values());s['maximum_absolute_difference']=max(x['max_absolute_difference'] for x in r.values());s['interpretation']='Regression of the historical geometry split, not independent validation. Numeric entries include reference values; identifiers and runtimes are excluded.'
    s['floating_point_absolute_tolerance']=FLOAT_ATOL
    s['expected_finite_numeric_entries']=EXPECTED_FINITE
    s['exact_numeric_equality']=s['maximum_absolute_difference']==0
    s['failed_numeric_columns']={name:x['failed_numeric_columns'] for name,x in r.items() if x['failed_numeric_columns']}
    s['regression_passed']=(not s['failed_numeric_columns'] and s['jointly_finite_numeric_entries']==EXPECTED_FINITE and s['criteria_passed']==s['criteria_total']==13)
    a.out.write_text(json.dumps(s,indent=2)); print(json.dumps({k:s[k] for k in ('jointly_finite_numeric_entries','maximum_absolute_difference','criteria_passed','criteria_total','floating_point_absolute_tolerance','exact_numeric_equality','failed_numeric_columns','regression_passed')},indent=2))
    if not s['regression_passed']: raise SystemExit(1)
if __name__=='__main__':main()
