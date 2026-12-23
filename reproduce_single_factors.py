"""Portable offline reconstruction of all 29 original singles and two benchmarks."""
from pathlib import Path
import json,hashlib,platform
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/'evidence/CURRENT_SNAPSHOT.json').read_text())
SNAP=ROOT/'evidence'/cfg['relative_path']

def run():
    source=json.loads((SNAP/'data/source_manifest.json').read_text())
    for row in source['records']:
        assert row['status']=='ok',row
        relative=Path(row['file'].replace('\\','/'))
        assert hashlib.sha256((SNAP/relative).read_bytes()).hexdigest()==row['sha256']
    panel=pd.read_csv(SNAP/'data/panels/expanded.csv')
    references=pd.read_csv(SNAP/'results/last_year_review_v1/all_model_forecasts.csv')
    references=references[references.factor_count.le(1)].copy()
    for col in ['origin','baseline_available_at','target_at','target_available_at']+[c for c in panel if c.startswith('available_')]:
        panel[col]=pd.to_datetime(panel[col],utc=True)
    references.origin=pd.to_datetime(references.origin,utc=True)
    models=sorted(references.loc[references.factor_count.eq(1),'model'].unique())
    assert len(models)==29
    wanted=set(references.origin)
    assert all(t>=pd.Timestamp('2025-10-24T11:00Z') for t in wanted),'Earlier reserved-year evaluation is prohibited'
    saved=references.set_index(['origin','model'])
    maximum=0.;n=0
    for _,row in panel[panel.origin.isin(wanted)].iterrows():
        train=panel[(panel.origin<row.origin)&(panel.origin>=row.origin-pd.Timedelta(weeks=156))&(panel.target_available_at<=row.origin)]
        assert len(train)>=104 and train.target_available_at.max()<=row.origin
        assert row.baseline_available_at<=row.origin
        y=(train.actual/train.baseline-1).to_numpy()
        for model in models+['unchanged','historical_mean']:
            if model=='unchanged':ret=0.
            elif model=='historical_mean':ret=float(y.mean())
            else:
                assert row['available_'+model]<=row.origin
                x=train['x_'+model].to_numpy(float)
                mean=x.mean();sd=x.std(ddof=0);sd=1. if sd<1e-12 else sd
                z=(x-mean)/sd
                slope=float(z@(y-y.mean())/(z@z+1.))
                ret=float(y.mean()+slope*(float(row['x_'+model])-mean)/sd)
            forecast=float(row.baseline*(1+ret));record=saved.loc[(row.origin,model)]
            error=100*abs(forecast-row.actual)/row.actual
            marks=max(0.,50-5*error)
            maximum=max(maximum,abs(forecast-record.forecast))
            assert abs(marks-record.accuracy_marks)<1e-8
            assert record.n_train==len(train)
            n+=1
    assert n==len(references) and maximum<1e-8
    report=dict(status='pass',evaluated_origins=len(wanted),factor_models=len(models),benchmarks=2,
        forecasts_reproduced=n,max_forecast_difference_points=maximum,raw_source_hashes_verified=len(source['records']),
        immature_labels_used=0,earlier_reserved_year_candidate_forecasts_generated=0,network_calls=0,
        python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__)
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__':run()
