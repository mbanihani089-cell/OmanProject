"""Estimation for: Government spending and stock market development in Oman.
Run from the project root:  python code/estimate.py
Writes tables/*.tex, figures/*.pdf and code/results.json"""
import pandas as pd, numpy as np, json, warnings, statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.ardl import UECM
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","Liberation Serif","TeX Gyre Termes","Nimbus Roman","DejaVu Serif"],"font.size":10})
warnings.filterwarnings("ignore")
d=pd.read_excel("data/Oman_dataset_full_1990_2025.xlsx","Annual_Data").set_index("Year")
d=d.rename(columns={"MCAP_GDP_WDI":"MCAP","VALTRADED_GDP_WDI":"VT","GOVEXP_GDP_IMF":"GOV","GOVCONS_GDP_WDI":"GOVC",
 "CREDIT_EXT":"CREDIT","PRIVCRED_TOTAL_WDI":"CREDIT_T","GDP_GROWTH_WDI":"GROWTH","TRADE_EXT":"TRADE","INFLATION":"INFL"})
d["LNOIL"]=np.log(d.BRENT_USD); d=d.loc[1990:2025]
R={}
star=lambda p:"^{***}" if p<.01 else "^{**}" if p<.05 else "^{*}" if p<.1 else ""
def fit(y,gov,mod,ctrl,data=d,inter=True):
    s=data[[y,gov,mod]+ctrl].dropna().copy()
    s["GOV_c"]=s[gov]-s[gov].mean(); s["MOD_c"]=s[mod]-s[mod].mean()
    X=["GOV_c","MOD_c"]+(["INT"] if inter else [])+ctrl
    if inter: s["INT"]=s.GOV_c*s.MOD_c
    r=sm.OLS(s[y],sm.add_constant(s[X])).fit(cov_type="HAC",cov_kwds={"maxlags":2})
    return r,s
CTRL=["LNOIL","GROWTH","TRADE","COVID"]
# ---------- Table 1 descriptives
desc_vars=[("MCAP","Market capitalization (\\% GDP)"),("VT","Value traded (\\% GDP)"),("GOV","Government expenditure (\\% GDP)"),
("GOVC","Government consumption (\\% GDP)"),("CREDIT","Bank credit to private sector (\\% GDP)"),("LNOIL","ln Brent oil price"),
("GROWTH","Real GDP growth (\\%)"),("TRADE","Trade openness (\\% GDP)"),("INFL","Inflation (\\%)"),
("CA_NFC_SHARE","Credit share: non-financial firms (\\%)"),("CA_HH_SHARE","Credit share: households (\\%)")]
rows=[]
for v,l in desc_vars:
    x=d.loc[1993:2025,v].dropna() if not v.startswith("CA_") else d[v].dropna()
    rows.append(f"{l} & {len(x)} & {x.mean():.2f} & {x.std():.2f} & {x.min():.2f} & {x.median():.2f} & {x.max():.2f} & {x.index.min()}--{x.index.max()} \\\\")
open("tables/t02_descriptives.tex","w").write("\n".join(rows))
# ---------- ADF
rows=[]
for v,l in [("MCAP","Market capitalization"),("GOV","Government expenditure"),("GOVC","Government consumption"),("CREDIT","Bank credit"),("LNOIL","ln oil price"),("GROWTH","Real GDP growth"),("TRADE","Trade openness")]:
    x=d.loc[1993:2025,v].dropna() if v=="MCAP" else d.loc[1990:2025,v].dropna()
    a=adfuller(x,autolag="AIC"); b=adfuller(x.diff().dropna(),autolag="AIC")
    o="I(0)" if a[1]<.05 else ("I(1)" if b[1]<.05 else "?")
    rows.append(f"{l} & {a[0]:.3f} & {a[1]:.3f} & {b[0]:.3f} & {b[1]:.3f} & {o} \\\\")
open("tables/tA2_adf.tex","w").write("\n".join(rows))
# ---------- correlations
cv=["MCAP","GOV","GOVC","CREDIT","LNOIL","GROWTH","TRADE"]; C=d.loc[1993:2025,cv].corr()
lab=["MCAP","GOV","GOVC","CREDIT","LNOIL","GROWTH","TRADE"]
rows=[]
for i,v in enumerate(cv):
    rows.append(f"({i+1}) {lab[i]} & "+" & ".join(f"{C.iloc[i,j]:.2f}" if j<=i else "" for j in range(len(cv)))+" \\\\")
open("tables/tA1_corr.tex","w").write("\n".join(rows))
# ---------- main regressions
M={}
M[1]=fit("MCAP","GOV","CREDIT",CTRL,inter=False)
M[2]=fit("MCAP","GOV","CREDIT",CTRL)
M[3]=fit("MCAP","GOVC","CREDIT",CTRL)
M[4]=fit("MCAP","GOV","CREDIT",["LNOIL","GROWTH","COVID"])
def regtab(models,fname,names):
    order=[("GOV_c","Government spending (GOV)"),("MOD_c","Bank credit (CREDIT)"),("INT","GOV $\\times$ CREDIT"),("LNOIL","ln oil price"),("GROWTH","Real GDP growth"),("TRADE","Trade openness"),("INFL","Inflation"),("COVID","COVID dummy"),("const","Constant")]
    rows=[]
    for k,l in order:
        if not any(k in r.params for r,_ in models): continue
        c=[f"${r.params[k]:.3f}{star(r.pvalues[k])}$" if k in r.params else "" for r,_ in models]
        se=[f"({r.bse[k]:.3f})" if k in r.params else "" for r,_ in models]
        rows.append(l+" & "+" & ".join(c)+" \\\\"); rows.append(" & "+" & ".join(se)+" \\\\[2pt]")
    rows.append("\\midrule")
    rows.append("Sample & "+" & ".join(f"{s.index.min()}--{s.index.max()}" for _,s in models)+" \\\\")
    rows.append("Observations & "+" & ".join(str(int(r.nobs)) for r,_ in models)+" \\\\")
    rows.append("Adjusted $R^2$ & "+" & ".join(f"{r.rsquared_adj:.3f}" for r,_ in models)+" \\\\")
    open(fname,"w").write("\n".join(rows))
regtab([M[1],M[2],M[3],M[4]],"tables/t03_main.tex",None)
# ---------- marginal effects (main model 2, and model 3)
def me(r,s,mod="CREDIT"):
    out=[];V=r.cov_params()
    for q in [.10,.25,.50,.75,.90]:
        c=s[mod].quantile(q); z=c-s[mod].mean(); b=r.params.GOV_c+r.params.INT*z
        se=np.sqrt(V.loc["GOV_c","GOV_c"]+z*z*V.loc["INT","INT"]+2*z*V.loc["GOV_c","INT"]); out.append((q,c,b,se))
    return out
rows=[]
m2=me(*M[2]); m3=me(*M[3])
for (q,c,b,se),(q3,c3,b3,se3) in zip(m2,m3):
    from scipy.stats import norm
    rows.append(f"P{int(q*100)} & {c:.1f} & ${b:.3f}{star(2*(1-norm.cdf(abs(b/se))))}$ & ({se:.3f}) & ${b3:.3f}{star(2*(1-norm.cdf(abs(b3/se3))))}$ & ({se3:.3f}) \\\\")
open("tables/t04_marginal.tex","w").write("\n".join(rows))
# threshold where effect crosses zero
r2,s2=M[2]; thr=s2.CREDIT.mean()-r2.params.GOV_c/r2.params.INT
# ---------- robustness
RB={}
RB[1]=fit("VT","GOV","CREDIT",CTRL)
RB[2]=fit("MCAP","GOV","PRIVCRED_GDP_GFDD",["LNOIL","GROWTH","TRADE"])
RB[3]=fit("MCAP","GOV","CREDIT",["LNOIL","GROWTH","TRADE"],data=d.loc[:2019])
RB[4]=fit("MCAP","GOV","CREDIT",CTRL+["INFL"])
regtab([RB[1],RB[2],RB[3],RB[4]],"tables/t05_robust.tex",None)
# ---------- ARDL bounds
s=d.loc[1993:2025,["MCAP","GOV","CREDIT","LNOIL","TRADE","GROWTH","COVID"]].copy(); s["MCAP"]=s.MCAP.interpolate(limit_area="inside")
s["GOV_c"]=s.GOV-s.GOV.mean(); s["CR_c"]=s.CREDIT-s.CREDIT.mean(); s["INT"]=s.GOV_c*s.CR_c; s=s.dropna()
u=UECM(s.MCAP,1,s[["GOV_c","CR_c","INT","LNOIL"]],1,fixed=s[["GROWTH","TRADE","COVID"]],trend="c").fit()
bt=u.bounds_test(case=3); ci=u.ci_params; cb=u.ci_bse
ect=u.params["MCAP.L1"]; ectp=u.pvalues["MCAP.L1"]
from scipy.stats import t as tdist
lr={k:(-ci[k],cb[k],-ci[k]/cb[k]) for k in ["GOV_c","CR_c","INT","LNOIL"]}
cvals=bt.critical_values
rows=[f"F-statistic & {bt.stat:.3f} \\\\" if hasattr(bt,'stat') else f"F-statistic & {bt.statistic:.3f} \\\\",
      f"$p$-value, I(0) bound & {bt.pvalue['lower']:.4f} \\\\", f"$p$-value, I(1) bound & {bt.pvalue['upper']:.4f} \\\\"]
open("tables/t06_ardl_a.tex","w").write("\n".join(rows))
lab={"GOV_c":"Government spending (GOV)","CR_c":"Bank credit (CREDIT)","INT":"GOV $\\times$ CREDIT","LNOIL":"ln oil price"}
from scipy.stats import norm
rows=[f"{lab[k]} & ${c:.3f}{star(2*(1-norm.cdf(abs(t))))}$ & ({se:.3f}) & {t:.2f} \\\\" for k,(c,se,t) in lr.items()]
rows.append(f"Error-correction term & ${ect:.3f}{star(ectp)}$ & ({u.bse['MCAP.L1']:.3f}) & {u.tvalues['MCAP.L1']:.2f} \\\\")
open("tables/t06_ardl_b.tex","w").write("\n".join(rows))
# ---------- figures
fig,ax=plt.subplots(3,1,figsize=(6.5,6.6),sharex=True)
for a,(v,l,c) in zip(ax,[("MCAP","Market capitalization (% GDP)","#1F3864"),("GOV","Government expenditure (% GDP)","#C55A11"),("CREDIT","Bank credit to private sector (% GDP)","#548235")]):
    a.plot(d.loc[1990:2025,v],color=c,lw=1.8,marker="o",ms=2.5); a.set_ylabel(l,fontsize=8.5); a.spines[["top","right"]].set_visible(False); a.grid(alpha=.25)
ax[-1].set_xlabel("Year"); plt.tight_layout(); plt.savefig("figures/fig1_series.pdf"); plt.close()
fig,ax=plt.subplots(figsize=(6.5,3.9))
for (r,s_),col,lb in [(M[2],"#1F3864","Government expenditure (column 2)"),(M[3],"#C55A11","Government consumption (column 3)")]:
    g=np.linspace(s_.CREDIT.quantile(.05),s_.CREDIT.quantile(.95),40); z=g-s_.CREDIT.mean(); V=r.cov_params()
    b=r.params.GOV_c+r.params.INT*z; se=np.sqrt(V.loc["GOV_c","GOV_c"]+z*z*V.loc["INT","INT"]+2*z*V.loc["GOV_c","INT"])
    ax.plot(g,b,color=col,lw=2,label=lb); ax.fill_between(g,b-1.96*se,b+1.96*se,color=col,alpha=.13)
ax.axhline(0,color="grey",lw=.8); ax.set_xlabel("Bank credit to the private sector (% of GDP)"); ax.set_ylabel("Marginal effect of GOV on MCAP")
ax.legend(frameon=False,fontsize=8.5); ax.spines[["top","right"]].set_visible(False); plt.tight_layout(); plt.savefig("figures/fig2_marginal.pdf"); plt.close()
res={"main":{k:{"n":int(r.nobs),"adjr2":r.rsquared_adj,"b":r.params.to_dict(),"p":r.pvalues.to_dict(),"se":r.bse.to_dict()} for k,(r,s_) in M.items()},
 "robust":{k:{"n":int(r.nobs),"adjr2":r.rsquared_adj,"b":r.params.to_dict(),"p":r.pvalues.to_dict()} for k,(r,s_) in RB.items()},
 "me2":[(q,c,b,se) for q,c,b,se in m2],"me3":[(q,c,b,se) for q,c,b,se in m3],"threshold":thr,
 "ardl":{"F":float(bt.statistic),"p_low":float(bt.pvalue['lower']),"p_up":float(bt.pvalue['upper']),"ect":float(ect),"ectp":float(ectp),"lr":{k:list(map(float,v)) for k,v in lr.items()},"n":int(u.nobs)},
 "credit_mean":float(s2.CREDIT.mean())}
json.dump(res,open("code/results.json","w"),indent=1,default=float)
print(json.dumps({k:res[k] for k in ["threshold","ardl","credit_mean"]},indent=1,default=float))
for k,(r,s_) in M.items(): print(k,int(r.nobs),round(r.rsquared_adj,3)); print(pd.DataFrame({"b":r.params,"p":r.pvalues}).round(3))
for k,(r,s_) in RB.items(): print("RB",k,int(r.nobs),round(r.rsquared_adj,3)); print(pd.DataFrame({"b":r.params,"p":r.pvalues}).round(3))
print(m2); print(m3)

# typeset negative numbers in generated table rows as math minus signs
import re as _re, glob as _glob
for _f in _glob.glob("tables/t0*.tex")+_glob.glob("tables/tA*.tex"):
    _s=open(_f).read(); _n=_re.sub(r'(&\s*)-(\d)',r'\1$-$\2',_s)
    if _n!=_s: open(_f,"w").write(_n)
