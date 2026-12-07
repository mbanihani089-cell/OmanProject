"""Extended analysis. Run from project root after estimate.py: python code/extensions.py"""
import pandas as pd, numpy as np, json, warnings, statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan, linear_reset, breaks_cusumolsresid
from statsmodels.stats.stattools import jarque_bera
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.regression.quantile_regression import QuantReg
from linearmodels.iv import IV2SLS
from scipy.stats import norm
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Liberation Serif","TeX Gyre Termes","DejaVu Serif"],"font.size":10})
warnings.filterwarnings("ignore"); rng=np.random.default_rng(42)
d=pd.read_excel("data/Oman_dataset_full_1990_2025.xlsx","Annual_Data").set_index("Year")
d=d.rename(columns={"MCAP_GDP_WDI":"MCAP","VALTRADED_GDP_WDI":"VT","TURNOVER_WDI":"TURN","LISTED_FIRMS":"FIRMS","GOVEXP_GDP_IMF":"GOV","CREDIT_EXT":"CREDIT","GDP_GROWTH_WDI":"GROWTH","TRADE_EXT":"TRADE"})
d["LNOIL"]=np.log(d.BRENT_USD); d["LNFIRMS"]=np.log(d.FIRMS)
CTRL=["LNOIL","GROWTH","TRADE","COVID"]
star=lambda p:"^{***}" if p<.01 else "^{**}" if p<.05 else "^{*}" if p<.1 else ""
def prep(y,ctrl=CTRL,data=d,lo=1993,hi=2025):
    s=data.loc[lo:hi,[y,"GOV","CREDIT"]+ctrl].dropna().copy()
    s["G"]=s.GOV-s.GOV.mean(); s["C"]=s.CREDIT-s.CREDIT.mean(); s["GxC"]=s.G*s.C; return s
def ols(s,y,X,lags=2):
    return sm.OLS(s[y],sm.add_constant(s[X])).fit(cov_type="HAC",cov_kwds={"maxlags":lags})
R={}
# ---------------- 1. Diagnostics of main model
s=prep("MCAP"); X=["G","C","GxC"]+CTRL
r0=sm.OLS(s.MCAP,sm.add_constant(s[X])).fit()
bg1=acorr_breusch_godfrey(r0,nlags=1); bg2=acorr_breusch_godfrey(r0,nlags=2)
bp=het_breuschpagan(r0.resid,r0.model.exog); jb=jarque_bera(r0.resid); rs=linear_reset(r0,power=2,use_f=True)
cs=breaks_cusumolsresid(r0.resid,ddof=len(r0.params))
vif=[variance_inflation_factor(sm.add_constant(s[X]).values,i+1) for i in range(len(X))]
diag=[("Breusch and Godfrey LM, 1 lag",bg1[0],bg1[1]),("Breusch and Godfrey LM, 2 lags",bg2[0],bg2[1]),("Breusch and Pagan heteroskedasticity",bp[0],bp[1]),
("Jarque and Bera normality",jb[0],jb[1]),("Ramsey RESET (squared fitted values)",float(rs.fvalue),float(rs.pvalue)),("CUSUM of OLS residuals",cs[0],cs[1])]
rows=[f"{n} & {a:.3f} & {b:.3f} \\\\" for n,a,b in diag]
rows.append(f"Maximum variance inflation factor & {max(vif):.2f} & \\\\")
rows.append(f"Mean variance inflation factor & {np.mean(vif):.2f} & \\\\")
open("tables/t08_diag.tex","w").write("\n".join(rows)); R["diag"]={n:[a,b] for n,a,b in diag}; R["vif"]=dict(zip(X,vif))
# ---------------- 2. Block bootstrap CI for interaction (moving blocks of 3)
B=2000; L=3; n=len(s); idx=np.arange(n); boot=[]
for _ in range(B):
    starts=rng.integers(0,n-L+1,size=int(np.ceil(n/L))); ii=np.concatenate([idx[k:k+L] for k in starts])[:n]
    b=s.iloc[ii]; boot.append(sm.OLS(b.MCAP,sm.add_constant(b[X])).fit().params["GxC"])
ci=np.percentile(boot,[2.5,97.5]); R["boot_ci"]=list(ci); R["boot_share_pos"]=float(np.mean(np.array(boot)>0))
# Johnson-Neyman region (Newey-West)
rm_=ols(s,"MCAP",X); V=rm_.cov_params(); b1,b3=rm_.params.G,rm_.params.GxC
grid=np.linspace(s.CREDIT.min(),s.CREDIT.max(),2000); z=grid-s.CREDIT.mean()
me=b1+b3*z; se=np.sqrt(V.loc["G","G"]+z*z*V.loc["GxC","GxC"]+2*z*V.loc["G","GxC"]); t=me/se
neg=grid[t<-1.96]; pos=grid[t>1.96]
R["JN"]={"neg_upper":float(neg.max()) if len(neg) else None,"pos_lower":float(pos.min()) if len(pos) else None,"min":float(s.CREDIT.min()),"max":float(s.CREDIT.max())}
R["n_neg"]=int((s.CREDIT<=R["JN"]["neg_upper"]).sum()) if len(neg) else 0; R["n_pos"]=int((s.CREDIT>=R["JN"]["pos_lower"]).sum()) if len(pos) else 0
# ---------------- 3. Hansen (2000) threshold regression
def thr_fit(s,y,ctrl,gamma):
    lo=(s.CREDIT<=gamma).astype(float); X=pd.DataFrame({"GOV_lo":s.GOV*lo,"GOV_hi":s.GOV*(1-lo),"LO":lo},index=s.index)
    for c in ctrl+["CREDIT"]: X[c]=s[c]
    return sm.OLS(s[y],sm.add_constant(X)).fit(), X
s3=prep("MCAP"); cand=np.sort(s3.CREDIT.unique()); k=int(np.floor(0.15*len(cand)))
grid_g=cand[k:-k]; ssr=[thr_fit(s3,"MCAP",CTRL,g)[0].ssr for g in grid_g]
ghat=grid_g[int(np.argmin(ssr))]; rthr,Xthr=thr_fit(s3,"MCAP",CTRL,ghat)
rthr_hac=sm.OLS(s3.MCAP,sm.add_constant(Xthr)).fit(cov_type="HAC",cov_kwds={"maxlags":2})
lin=sm.OLS(s3.MCAP,sm.add_constant(s3[["GOV","CREDIT"]+CTRL])).fit()
F1=len(s3)*(lin.ssr-min(ssr))/min(ssr)
# bootstrap p-value (Hansen 1996): fixed-regressor bootstrap under linear null
Fb=[]
for _ in range(1000):
    ystar=lin.fittedvalues+lin.resid.values*rng.standard_normal(len(s3)); ss=s3.copy(); ss["MCAP"]=ystar
    l0=sm.OLS(ystar,sm.add_constant(ss[["GOV","CREDIT"]+CTRL])).fit().ssr
    m=min(thr_fit(ss,"MCAP",CTRL,g)[0].ssr for g in grid_g); Fb.append(len(ss)*(l0-m)/m)
pF=float(np.mean(np.array(Fb)>=F1))
# LR confidence set for threshold (Hansen 2000, 95% c=7.35)
LR=len(s3)*(np.array(ssr)-min(ssr))/min(ssr); cs_=grid_g[LR<=7.35]
R["thr"]={"gamma":float(ghat),"F":float(F1),"p":pF,"ci":[float(cs_.min()),float(cs_.max())],"n_lo":int((s3.CREDIT<=ghat).sum()),"n_hi":int((s3.CREDIT>ghat).sum()),
"b_lo":float(rthr_hac.params.GOV_lo),"se_lo":float(rthr_hac.bse.GOV_lo),"p_lo":float(rthr_hac.pvalues.GOV_lo),"b_hi":float(rthr_hac.params.GOV_hi),"se_hi":float(rthr_hac.bse.GOV_hi),"p_hi":float(rthr_hac.pvalues.GOV_hi),
"wald_p":float(rthr_hac.wald_test("GOV_lo = GOV_hi",use_f=True).pvalue),"r2":float(rthr_hac.rsquared_adj)}
# ---------------- 4. 2SLS
s4=d.loc[1993:2025,["MCAP","GOV","CREDIT"]+CTRL].copy()
s4["GOV_L1"]=d.GOV.shift(1).loc[1993:2025]; s4["GOV_L2"]=d.GOV.shift(2).loc[1993:2025]; s4=s4.dropna()
gm,cm=s4.GOV.mean(),s4.CREDIT.mean(); s4["G"]=s4.GOV-gm; s4["C"]=s4.CREDIT-cm; s4["GxC"]=s4.G*s4.C
s4["Z1"]=s4.GOV_L1-gm; s4["Z2"]=s4.GOV_L2-gm; s4["Z1xC"]=s4.Z1*s4.C; s4["Z2xC"]=s4.Z2*s4.C
iv=IV2SLS(s4.MCAP,sm.add_constant(s4[["C"]+CTRL]),s4[["G","GxC"]],s4[["Z1","Z2","Z1xC","Z2xC"]]).fit(cov_type="kernel",kernel="bartlett",bandwidth=2)
fs=iv.first_stage.diagnostics
R["iv"]={"b":iv.params.to_dict(),"se":iv.std_errors.to_dict(),"p":iv.pvalues.to_dict(),"n":int(iv.nobs),
"fsF":{k:float(fs.loc[k,"f.stat"]) for k in fs.index},"pr2":{k:float(fs.loc[k,"partial.rsquared"]) for k in fs.index}}
try: R["iv"]["sargan"]=[float(iv.sargan.stat),float(iv.sargan.pval)]
except Exception: R["iv"]["sargan"]=[float(iv.basmann.stat),float(iv.basmann.pval)]
try: R["iv"]["wu"]=[float(iv.wu_hausman().stat),float(iv.wu_hausman().pval)]
except Exception: R["iv"]["wu"]=[np.nan,np.nan]
# ---------------- 5. State-dependent local projections (Jorda 2005)
lp=[]
for h in range(0,4):
    s5=d.loc[1993:2025,["MCAP","GOV","CREDIT"]+CTRL].copy()
    s5["Y"]=d.MCAP.shift(-h).loc[1993:2025]-d.MCAP.shift(1).loc[1993:2025]
    s5["dG"]=d.GOV.diff().loc[1993:2025]; s5["Ylag"]=d.MCAP.diff().shift(1).loc[1993:2025]
    s5["HI"]=(d.CREDIT.shift(1).loc[1993:2025]>R["thr"]["gamma"]).astype(float)
    s5["dG_lo"]=s5.dG*(1-s5.HI); s5["dG_hi"]=s5.dG*s5.HI
    s5=s5.dropna()
    r5=sm.OLS(s5.Y,sm.add_constant(s5[["dG_lo","dG_hi","HI","LNOIL","GROWTH","TRADE","COVID"]])).fit(cov_type="HAC",cov_kwds={"maxlags":h+1})
    lp.append((h,int(r5.nobs),r5.params.dG_lo,r5.bse.dG_lo,r5.pvalues.dG_lo,r5.params.dG_hi,r5.bse.dG_hi,r5.pvalues.dG_hi))
R["lp"]=lp
# ---------------- 6. Quantile regressions
qr=[]
for q in [0.25,0.5,0.75]:
    rq=QuantReg(s.MCAP,sm.add_constant(s[X])).fit(q=q,max_iter=5000)
    qr.append((q,rq.params.G,rq.bse.G,rq.pvalues.G,rq.params.C,rq.bse.C,rq.pvalues.C,rq.params.GxC,rq.bse.GxC,rq.pvalues.GxC))
R["qr"]=qr
# ---------------- 7. Alternative dependent variables
alt={}
for y,lab in [("TURN","Turnover"),("LNFIRMS","ln listed firms")]:
    sa=prep(y); ra=ols(sa,y,X); alt[y]=(lab,ra,sa)
R["alt"]={y:{"b":v[1].params.to_dict(),"p":v[1].pvalues.to_dict(),"n":int(v[1].nobs),"r2":v[1].rsquared_adj,"lo":int(v[2].index.min()),"hi":int(v[2].index.max())} for y,v in alt.items()}
# ---------------- 8. Rolling windows (15 years)
roll=[]
for end in range(2007,2026):
    sr=prep("MCAP",lo=end-14,hi=end)
    if len(sr)<12: continue
    rr=sm.OLS(sr.MCAP,sm.add_constant(sr[["G","C","GxC","LNOIL","TRADE"]])).fit(cov_type="HAC",cov_kwds={"maxlags":1})
    roll.append((end,rr.params.GxC,rr.bse.GxC,len(sr)))
R["roll"]=roll
json.dump(R,open("code/extensions_results.json","w"),indent=1,default=float)
# ================= TABLES
f=lambda b,p:f"${b:.3f}{star(p)}$"
# Table 9 threshold + IV
t=R["thr"]; iv_=R["iv"]
rows=[f"Threshold estimate $\\hat{{\\gamma}}$ (CREDIT, \\% of GDP) & {t['gamma']:.2f} & \\\\",
f"95\\% confidence set for $\\gamma$ & [{t['ci'][0]:.2f}, {t['ci'][1]:.2f}] & \\\\",
f"Threshold F-statistic (bootstrap $p$-value) & {t['F']:.2f} & ({t['p']:.3f}) \\\\",
f"GOV, low-credit regime (CREDIT $\\leq\\hat{{\\gamma}}$) & {f(t['b_lo'],t['p_lo'])} & ({t['se_lo']:.3f}) \\\\",
f"GOV, high-credit regime (CREDIT $>\\hat{{\\gamma}}$) & {f(t['b_hi'],t['p_hi'])} & ({t['se_hi']:.3f}) \\\\",
f"Wald test, equal GOV effects ($p$-value) & {t['wald_p']:.3f} & \\\\",
f"Years in low / high regime & {t['n_lo']} / {t['n_hi']} & \\\\",
f"Adjusted $R^2$ & {t['r2']:.3f} & \\\\"]
open("tables/t09_thr.tex","w").write("\n".join(rows))
b,se,p=iv_["b"],iv_["se"],iv_["p"]
rows=[f"Government spending (GOV) & {f(b['G'],p['G'])} & ({se['G']:.3f}) \\\\",
f"Bank credit (CREDIT) & {f(b['C'],p['C'])} & ({se['C']:.3f}) \\\\",
f"GOV $\\times$ CREDIT & {f(b['GxC'],p['GxC'])} & ({se['GxC']:.3f}) \\\\",
f"First-stage F, GOV & {iv_['fsF']['G']:.2f} & \\\\",
f"First-stage F, GOV $\\times$ CREDIT & {iv_['fsF']['GxC']:.2f} & \\\\",
f"Partial $R^2$, GOV / GOV $\\times$ CREDIT & {iv_['pr2']['G']:.2f} / {iv_['pr2']['GxC']:.2f} & \\\\",
f"Sargan overidentification test ($p$-value) & {iv_['sargan'][0]:.2f} & ({iv_['sargan'][1]:.3f}) \\\\",
f"Wu and Hausman endogeneity test ($p$-value) & {iv_['wu'][0]:.2f} & ({iv_['wu'][1]:.3f}) \\\\",
f"Observations & {iv_['n']} & \\\\"]
open("tables/t10_iv.tex","w").write("\n".join(rows))
# Table 11 quantile + alt DV
rows=[]
for q,bg,sg,pg,bc,sc,pc,bi,si,pi in qr:
    rows.append(f"$\\tau={q:.2f}$ & {f(bg,pg)} & ({sg:.3f}) & {f(bc,pc)} & ({sc:.3f}) & {f(bi,pi)} & ({si:.3f}) \\\\")
open("tables/t11_qr.tex","w").write("\n".join(rows))
rows=[]
for y,(lab,ra,sa) in alt.items():
    rows.append(f"{lab} ({sa.index.min()}--{sa.index.max()}, $N$={int(ra.nobs)}) & {f(ra.params.G,ra.pvalues.G)} & ({ra.bse.G:.3f}) & {f(ra.params.C,ra.pvalues.C)} & ({ra.bse.C:.3f}) & {f(ra.params.GxC,ra.pvalues.GxC)} & ({ra.bse.GxC:.4f}) \\\\")
open("tables/t11_alt.tex","w").write("\n".join(rows))
# Table 12 LP
rows=[f"$h={h}$ & {N} & {f(bl,pl)} & ({sl:.3f}) & {f(bh,ph)} & ({sh:.3f}) \\\\" for h,N,bl,sl,pl,bh,sh,ph in lp]
open("tables/t12_lp.tex","w").write("\n".join(rows))
# ================= FIGURES
fig,ax=plt.subplots(1,2,figsize=(6.6,3.1))
ax[0].plot(grid_g,LR,color="#1F3864",lw=1.8); ax[0].axhline(7.35,color="#C00000",ls="--",lw=1,label="95% critical value (7.35)")
ax[0].set_xlabel("Candidate threshold (CREDIT, % of GDP)"); ax[0].set_ylabel("Likelihood ratio"); ax[0].legend(frameon=False,fontsize=8); ax[0].set_title("(a) Threshold likelihood ratio",fontsize=9.5)
e=[r[0] for r in roll]; bb=np.array([r[1] for r in roll]); ss_=np.array([r[2] for r in roll])
ax[1].plot(e,bb,color="#1F3864",lw=1.8,marker="o",ms=3); ax[1].fill_between(e,bb-1.96*ss_,bb+1.96*ss_,color="#1F3864",alpha=.15); ax[1].axhline(0,color="grey",lw=.8)
ax[1].set_xlabel("Last year of 15-year window"); ax[1].set_ylabel("GOV × CREDIT coefficient"); ax[1].set_title("(b) Rolling-window interaction",fontsize=9.5)
for a in ax: a.spines[["top","right"]].set_visible(False)
plt.tight_layout(); plt.savefig("figures/fig5_threshold_rolling.pdf"); plt.close()
fig,ax=plt.subplots(figsize=(6.5,3.6)); H=np.array([r[0] for r in lp])
for j,(col,lab,off) in enumerate([("#2166ac","Low-credit regime",-0.06),("#b2182b","High-credit regime",0.06)]):
    bcol=np.array([r[2] if j==0 else r[5] for r in lp]); scol=np.array([r[3] if j==0 else r[6] for r in lp])
    ax.errorbar(H+off,bcol,yerr=1.645*scol,fmt="o-",color=col,capsize=4,lw=1.8,label=lab)
ax.axhline(0,color="grey",lw=.8); ax.set_xticks(H); ax.set_xlabel("Horizon $h$ (years)"); ax.set_ylabel("Cumulative response of MCAP (pts of GDP)")
ax.legend(frameon=False,fontsize=8.5); ax.spines[["top","right"]].set_visible(False); plt.tight_layout(); plt.savefig("figures/fig6_lp.pdf"); plt.close()
import re as _re, glob as _glob
for _f in _glob.glob("tables/t0*.tex")+_glob.glob("tables/t1*.tex")+_glob.glob("tables/tA*.tex"):
    _s=open(_f).read(); _n=_re.sub(r'(&\s*)-(\d)',r'\1$-$\2',_s)
    if _n!=_s: open(_f,"w").write(_n)
print(json.dumps({k:R[k] for k in ["diag","vif","boot_ci","boot_share_pos","JN","n_neg","n_pos","thr","iv"]},indent=1,default=float))
print("LP",[tuple(round(x,3) for x in r) for r in lp]); print("QR",[tuple(round(x,3) for x in r) for r in qr])
print("ALT",{k:(round(v['b']['GxC'],4),round(v['p']['GxC'],3),v['n']) for k,v in R['alt'].items()}); print("ROLL",[(r[0],round(r[1],3),round(r[2],3)) for r in roll])
