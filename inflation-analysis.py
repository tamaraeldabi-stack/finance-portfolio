"""New CPI forecasting project, not a reconstruction of prior assessed work."""
from pathlib import Path
import urllib.request,json,hashlib,warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import acorr_ljungbox

ROOT=Path(__file__).resolve().parent; RAW=ROOT/'raw'
RAW.mkdir(exist_ok=True); OUT=ROOT/'results'/'inflation'; OUT.mkdir(exist_ok=True)
path=RAW/'CPIAUCSL.csv'; url='https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL'
if not path.exists(): path.write_bytes(urllib.request.urlopen(url,timeout=60).read())
cpi=pd.read_csv(path,index_col=0,parse_dates=True).iloc[:,0].apply(pd.to_numeric,errors='coerce').loc['1990-01-01':'2024-12-01']
# October 2025 is missing in the downloaded source; use complete years through
# 2024 rather than interpolating a target or treating a two-month move as monthly.
assert cpi.index.to_period('M').is_unique and len(cpi)==420 and cpi.notna().all()
inflation=100*np.log(cpi).diff().dropna()
models=['historical_mean','last_inflation','AR1','AR2','ARMA11']
rows=[]; failed=[]
for date in inflation.loc['2015-01-01':].index:
    train=inflation.loc[inflation.index<date]
    assert train.index.max()<date
    for model in models:
        if model=='historical_mean': pred=float(train.mean())
        elif model=='last_inflation': pred=float(train.iloc[-1])
        elif model in ['AR1','AR2']:
            p=int(model[-1]); t=pd.concat([train.rename('y')]+[train.shift(k).rename('lag'+str(k)) for k in range(1,p+1)],axis=1).dropna()
            coef=np.linalg.lstsq(np.column_stack([np.ones(len(t)),t.iloc[:,1:]]),t.y,rcond=None)[0]
            pred=float(np.r_[1.,train.iloc[-p:][::-1].to_numpy()]@coef)
        else:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter('always')
                fit=ARIMA(train.to_numpy(),order=(1,0,1),trend='c').fit()
            if not fit.mle_retvals.get('converged',False):
                failed.append({'date':str(date.date()),'model':model,'issue':'nonconvergence'})
                raise RuntimeError('ARMA fit failed; do not silently substitute results')
            pred=float(fit.forecast(1)[0])
        actual=float(inflation.loc[date]); split='validation' if date.year<=2019 else 'test'
        rows.append(dict(target_month=str(date.date()),latest_training_month=str(train.index.max().date()),split=split,model=model,forecast_monthly_log_inflation_pct=pred,actual_monthly_log_inflation_pct=actual,error_pp=pred-actual,abs_error_pp=abs(pred-actual),squared_error_pp=(pred-actual)**2))
r=pd.DataFrame(rows)
s=r.groupby(['split','model']).agg(n=('error_pp','size'),mae_pp=('abs_error_pp','mean'),rmse_pp=('squared_error_pp',lambda a:np.sqrt(a.mean()))).reset_index()
chosen=s[s.split=='validation'].sort_values('rmse_pp').iloc[0]['model']
diagnostics={}
for name,y in [('log_CPI',np.log(cpi.loc[:'2019'])),('monthly_log_inflation',inflation.loc[:'2019'])]:
    a=adfuller(y,regression='c',autolag='AIC'); diagnostics[name]={'adf_statistic':float(a[0]),'p_value':float(a[1]),'lags':int(a[2])}
train=inflation.loc[:'2019']
with warnings.catch_warnings():
    warnings.simplefilter('ignore'); fit=ARIMA(train.to_numpy(),order=(1,0,1),trend='c').fit()
diagnostics['ARMA11_validation_end_ljung_box_lag12_p']=float(acorr_ljungbox(fit.resid,lags=[12],model_df=2).iloc[0].lb_pvalue)
t=pd.DataFrame({'y':train,'lag':train.shift(1)}).dropna()
coef=np.linalg.lstsq(np.column_stack([np.ones(len(t)),t['lag']]),t.y,rcond=None)[0]
resid=t.y-np.column_stack([np.ones(len(t)),t['lag']])@coef
diagnostics['AR1_validation_end_ljung_box_lag12_p']=float(acorr_ljungbox(resid,lags=[12],model_df=1).iloc[0].lb_pvalue)
s.to_csv(OUT/'model_comparison.csv',index=False); r.to_csv(OUT/'historical_predictions.csv',index=False)
test=s[s.split=='test'].set_index('model')
result={'analysis':'New US CPI monthly inflation forecasting project','sample':'1990-01 to 2024-12','validation':'2015-01 to 2019-12','test':'2020-01 to 2024-12','selected_using_validation_rmse':chosen,'test_selected_rmse_pp':float(test.loc[chosen,'rmse_pp']),'test_last_inflation_rmse_pp':float(test.loc['last_inflation','rmse_pp']),'test_n':int(test.loc[chosen,'n']),'diagnostics':diagnostics,'training_dates_checked':bool((pd.to_datetime(r.latest_training_month)<pd.to_datetime(r.target_month)).all()),'nonconverged_fits':failed,'limitations':['October 2025 was missing in the source; the test endpoint was revised to the last complete calendar year, 2024, before running comparisons. No missing target was interpolated.','Current revised seasonally adjusted CPI, not real-time vintages.','Pseudo-out-of-sample ordering by observation month; release calendars and vintage revisions are not reproduced.','One-step monthly forecasts, not a trading strategy or an estimate of investable returns.','Test period includes pandemic and inflation shocks; validation ranking may not generalise.']}
json.dump(result,open(OUT/'results.json','w'),indent=2)
json.dump({'url':url,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},open(OUT/'data_manifest.json','w'),indent=2)
print(json.dumps(result,indent=2))
