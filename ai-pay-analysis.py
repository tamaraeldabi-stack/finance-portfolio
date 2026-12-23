"""New public-data replication extension: cross-sectional association, not job-loss estimation."""
from pathlib import Path
import json,hashlib,urllib.request
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parent; RAW=ROOT/'raw'
RAW.mkdir(exist_ok=True); OUT=ROOT/'results'/'ai-pay'; OUT.mkdir(exist_ok=True)
sources={'language_exposure.xlsx':'https://raw.githubusercontent.com/AIOE-Data/AIOE/main/Language%20Modeling%20AIOE%20and%20AIIE.xlsx','occ_salary_data_2021.dta':'https://raw.githubusercontent.com/AIOE-Data/AIOE/main/Generative%20AI/occ_salary_data_2021.dta','occ_required_education.dta':'https://raw.githubusercontent.com/AIOE-Data/AIOE/main/Generative%20AI/occ_required_education.dta'}
for name,url in sources.items():
    if not (RAW/name).exists():
        (RAW/name).write_bytes(urllib.request.urlopen(url,timeout=60).read())
exposure=pd.read_excel(RAW/'language_exposure.xlsx',sheet_name='LM AIOE').rename(columns={'SOC Code':'occ_code','Occupation Title':'occupation','Language Modeling AIOE':'exposure'})
wage=pd.read_stata(RAW/'occ_salary_data_2021.dta')
edu=pd.read_stata(RAW/'occ_required_education.dta')
for frame in [exposure,wage,edu]:
    assert frame.occ_code.is_unique
d=exposure.merge(wage,on='occ_code',validate='one_to_one').merge(edu,on='occ_code',validate='one_to_one')
d=d.replace([np.inf,-np.inf],np.nan).dropna(subset=['exposure','mean_salary_2021','median_salary_2021','occ_req_education'])
d=d[(d.mean_salary_2021>0)&(d.median_salary_2021>0)].copy()
d['z_exposure']=(d.exposure-d.exposure.mean())/d.exposure.std(ddof=0)
d['major']=d.occ_code.str[:2]
d['log_mean_wage']=np.log(d.mean_salary_2021)
d['log_median_wage']=np.log(d.median_salary_2021)
specs={'unadjusted':'log_mean_wage ~ z_exposure','education':'log_mean_wage ~ z_exposure + occ_req_education','education_occupation_group':'log_mean_wage ~ z_exposure + occ_req_education + C(major)','median_wage_sensitivity':'log_median_wage ~ z_exposure + occ_req_education + C(major)'}
rows=[]
for name,formula in specs.items():
    m=smf.ols(formula,d).fit(cov_type='HC3')
    lo,hi=m.conf_int().loc['z_exposure']
    rows.append(dict(specification=name,n=int(m.nobs),beta_log_wage_per_sd=float(m.params.z_exposure),percent_association=100*np.expm1(m.params.z_exposure),ci95_low_percent=100*np.expm1(lo),ci95_high_percent=100*np.expm1(hi),p_value=float(m.pvalues.z_exposure),r_squared=float(m.rsquared)))
pd.DataFrame(rows).to_csv(OUT/'regression_results.csv',index=False)
d[['occ_code','occupation','exposure','z_exposure','major']].to_csv(OUT/'matched_occupation_coverage.csv',index=False)
result={'analysis':'New US occupational cross-section, not original undergraduate project','exposure_occupations':len(exposure),'wage_occupations':len(wage),'matched_complete_occupations':len(d),'wage_year':2021,'spearman_rho_exposure_mean_wage':float(spearmanr(d.exposure,d.mean_salary_2021).statistic),'models':rows,'limitations':['Wages precede the widespread release of generative AI: this cannot estimate its effect on wages or employment.','Exposure measures potential task overlap, not adoption, displacement or realised job loss.','Cross-sectional associations can reflect skills, education, occupational composition and unobserved confounding.','Exact occupation-code matching omits unmatched occupations; no speculative code crosswalk was applied.','Education is an O*NET-derived ordinal requirement measure, not years of schooling.','No employment panel or difference-in-differences analysis was possible with these inputs.']}
json.dump(result,open(OUT/'results.json','w'),indent=2)
json.dump([{'file':n,'source':u,'sha256':hashlib.sha256((RAW/n).read_bytes()).hexdigest()} for n,u in sources.items()],open(OUT/'data_manifest.json','w'),indent=2)
print(json.dumps(result,indent=2))
