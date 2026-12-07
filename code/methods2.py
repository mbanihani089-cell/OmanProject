"""Additional methodological tests. Run from project root after estimate.py and extensions.py:
    python code/methods2.py
Requires: statsmodels, arch, linearmodels.
Writes tables/t13_za.tex, t14_coint.tex, t15_lr.tex, t16_ty.tex, t17_inf.tex,
figures/fig7_cusum.pdf and code/methods2_results.json"""
import pandas as pd, numpy as np, json, warnings, statsmodels.api as sm
from statsmodels.tsa.stattools import zivot_andrews
from statsmodels.tsa.ardl import UECM, ardl_select_order
from statsmodels.stats.diagnostic import recursive_olsresiduals
from arch.unitroot.cointegration import engle_granger, phillips_ouliaris, FullyModifiedOLS, CanonicalCointegratingReg, DynamicOLS
from scipy.stats import norm, chi2
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Liberation Serif","TeX Gyre Termes","DejaVu Serif"],"font.size":10})
warnings.filterwarnings("ignore"); rng=np.random.default_rng(2026)
d=pd.read_excel("data/Oman_dataset_full_1990_2025.xlsx","Annual_Data").set_index("Year")
d=d.rename(columns={"MCAP_GDP_WDI":"MCAP","GOVEXP_GDP_IMF":"GOV","CREDIT_EXT":"CREDIT","GDP_GROWTH_WDI":"GROWTH","TRADE_EXT":"TRADE"})
d["LNOIL"]=np.log(d.BRENT_USD)
CTRL=["LNOIL","GROWTH","TRADE","COVID"]
star=lambda p:"^{***}" if p<.01 else "^{**}" if p<.05 else "^{*}" if p<.1 else ""
f3=lambda x:f"{x:.3f}".replace("-","$-$")
R={}

# ---------- 1. Zivot-Andrews unit root test with one endogenous break (intercept and trend, model C)
rows=[]; za={}
for v,l in [("MCAP","Market capitalization"),("GOV","Government expenditure"),("CREDIT","Bank credit"),("LNOIL","ln oil price"),("GROWTH","Real GDP growth"),("TRADE","Trade openness")]:
    x=d.loc[1993:2025,v].interpolate() if v=="MCAP" else d.loc[1990:2025,v]
    x=x.dropna()
    a=zivot_andrews(x.values,regression="ct",autolag="AIC",trim=0.15); b=zivot_andrews(x.diff().dropna().values,regression="ct",autolag="AIC",trim=0.15)
    by=int(x.index[a[4]]); byd=int(x.diff().dropna().index[b[4]])
    o="I(0)" if a[1]<.05 else ("I(1)" if b[1]<.05 else "inconclusive")
    za[v]={"t":a[0],"p":a[1],"break":by,"t_d":b[0],"p_d":b[1],"break_d":byd,"order":o}
    rows.append(f"{l} & {f3(a[0])} & {a[1]:.3f} & {by} & {f3(b[0])} & {b[1]:.3f} & {byd} & {o} \\\\")
open("tables/t13_za.tex","w").write("\n".join(rows)); R["za"]=za

# ---------- 2. ARDL: AIC lag selection and finite-sample bounds critical values
s=d.loc[1993:2025,["MCAP","GOV","CREDIT"]+CTRL].copy(); s["MCAP"]=s.MCAP.interpolate()
s["GOV_c"]=s.GOV-s.GOV.mean(); s["CR_c"]=s.CREDIT-s.CREDIT.mean(); s["INT"]=s.GOV_c*s.CR_c
Xv=["GOV_c","CR_c","INT","LNOIL"]; fx=s[["GROWTH","TRADE","COVID"]]
sel=ardl_select_order(s.MCAP,2,s[Xv],2,ic="aic",fixed=fx,trend="c")
dl=sel.dl_lags or {}; arl=sel.ar_lags or []
p=max(1,max(arl) if len(arl) else 0); q={k:max(1,max(dl[k]) if k in dl and len(dl[k]) else 0) for k in Xv}
lags=[p]+[q[k] for k in Xv]  # UECM needs at least one lag of each level
u=UECM(s.MCAP,p,s[Xv],q,fixed=fx,trend="c").fit()
bt_a=u.bounds_test(case=3)
# finite-sample critical values by simulation (statsmodels' own finite-sample option fails here).
# DGP under H0 of no levels relationship: y is a random walk; the k regressors are either white noise
# (I(0) bound) or independent random walks (I(1) bound). The same UECM (unrestricted intercept, case 3,
# same lags, three fixed regressors) is estimated on samples of the same length.
def uecm_F(y,Xm,F_,p,qs):
    T=len(y); h=max([p]+qs); dy=np.diff(y,prepend=np.nan); dX=np.vstack([np.full(Xm.shape[1],np.nan),np.diff(Xm,axis=0)])
    rows=range(h,T); cols=[np.ones(len(rows)),y[h-1:T-1]]+[Xm[h-1:T-1,j] for j in range(Xm.shape[1])]
    nlev=1+Xm.shape[1]
    for l in range(1,p): cols.append(dy[h-l:T-l])
    for j,qj in enumerate(qs):
        for l in range(0,qj): cols.append(dX[h-l:T-l,j])
    for j in range(F_.shape[1]): cols.append(F_[h:T,j])
    Z=np.column_stack(cols); Y=dy[h:T]
    b,_,_,_=np.linalg.lstsq(Z,Y,rcond=None); e=Y-Z@b; s2=e@e/(len(Y)-Z.shape[1])
    Zi=np.linalg.inv(Z.T@Z); idx=list(range(1,1+nlev)); bb=b[idx]
    return float(bb@np.linalg.solve(Zi[np.ix_(idx,idx)],bb)/nlev/s2)
qs=[q[k] for k in Xv]
F_obs=uecm_F(s.MCAP.values,s[Xv].values,fx.values,p,qs)
T=len(s); kx=len(Xv); NS=20000; g=np.random.default_rng(7); sim={"lower":[],"upper":[]}
for bound in ["lower","upper"]:
    for _ in range(NS):
        y_=np.cumsum(g.standard_normal(T)); e_=g.standard_normal((T,kx)); X_=e_ if bound=="lower" else np.cumsum(e_,axis=0)
        sim[bound].append(uecm_F(y_,X_,g.standard_normal((T,3)),p,qs))
cv_f=pd.DataFrame({b:{a:float(np.percentile(sim[b],100-a)) for a in [10.0,5.0,2.5,1.0]} for b in ["lower","upper"]})
class _B: pass
bt_f=_B(); bt_f.stat=F_obs; bt_f.p_values={"lower":float(np.mean(np.array(sim["lower"])>=F_obs)),"upper":float(np.mean(np.array(sim["upper"])>=F_obs))}
cv_a=bt_a.critical_values
print("F statsmodels",bt_a.statistic,"F manual",F_obs)
R["ardl_sel"]={"order":[int(x) for x in lags],"used_p":p,"used_q":q,"F":float(bt_f.stat),"F_sm":float(bt_a.statistic),"p_up_asym_sm":float(bt_a.pvalue["upper"]),
 "p_up_fs":float(bt_f.p_values["upper"]),"p_low_fs":float(bt_f.p_values["lower"]),"n":int(T-max([p]+qs)),
 "cv_asym":cv_a.to_dict(),"cv_fs":cv_f.to_dict()}
ci=u.ci_params; cb=u.ci_bse
R["ardl_sel"]["lr"]={k:[float(-ci[k]),float(cb[k])] for k in Xv}
R["ardl_sel"]["ect"]=[float(u.params["MCAP.L1"]),float(u.pvalues["MCAP.L1"])]

# ---------- 3. Residual-based cointegration tests and long-run estimators (FMOLS, CCR, DOLS)
yv=s.MCAP; Xl=s[["GOV_c","CR_c","INT","LNOIL"]]
eg=engle_granger(yv,Xl,trend="c",method="aic",max_lags=2)
po_z=phillips_ouliaris(yv,Xl,trend="c",test_type="Zt"); po_a=phillips_ouliaris(yv,Xl,trend="c",test_type="Za")
R["coint"]={"EG":[float(eg.stat),float(eg.pvalue)],"PO_Zt":[float(po_z.stat),float(po_z.pvalue)],"PO_Za":[float(po_a.stat),float(po_a.pvalue)]}
fm=FullyModifiedOLS(yv,Xl,trend="c").fit(kernel="bartlett")
cc=CanonicalCointegratingReg(yv,Xl,trend="c").fit(kernel="bartlett")
do=DynamicOLS(yv,Xl,trend="c",lags=1,leads=1).fit(cov_type="robust",kernel="bartlett")
LR={}
for nm,r in [("FMOLS",fm),("CCR",cc),("DOLS",do)]:
    se_=pd.Series(np.asarray(r.std_errors),index=r.params.index); pv_=pd.Series(np.asarray(r.pvalues),index=r.params.index)
    LR[nm]={k:[float(r.params[k]),float(se_[k]),float(pv_[k])] for k in Xl.columns}
R["lr_est"]=LR
# marginal effects implied at P10 and P90 of credit
for nm in LR:
    b1,b3=LR[nm]["GOV_c"][0],LR[nm]["INT"][0]
    LR[nm]["tip"]=float(s.CREDIT.mean()-b1/b3) if b3!=0 else None
lab={"GOV_c":"Government spending (GOV)","CR_c":"Bank credit (CREDIT)","INT":"GOV $\\times$ CREDIT","LNOIL":"ln oil price"}
al=R["ardl_sel"]["lr"]; LR["ARDL"]={k:[al[k][0],al[k][1],float(2*(1-norm.cdf(abs(al[k][0]/al[k][1]))))] for k in Xv}
LR["ARDL"]["tip"]=float(s.CREDIT.mean()-LR["ARDL"]["GOV_c"][0]/LR["ARDL"]["INT"][0])
ML=["ARDL","FMOLS","CCR","DOLS"]
rows=[]
for k in Xl.columns:
    rows.append(lab[k]+" & "+" & ".join(f"${LR[m][k][0]:.3f}{star(LR[m][k][2])}$" for m in ML)+" \\\\")
    rows.append(" & "+" & ".join(f"({LR[m][k][1]:.3f})" for m in ML)+" \\\\[2pt]")
ec=R["ardl_sel"]["ect"]
rows.append(f"Error-correction term & ${ec[0]:.3f}{star(ec[1])}$ & & & \\\\")
rows.append(f" & ({u.bse['MCAP.L1']:.3f}) & & & \\\\[2pt]")
rows.append("\\midrule")
rows.append("Credit level at which GOV effect is zero (\\%) & "+" & ".join(f"{LR[m]['tip']:.1f}" for m in ML)+" \\\\")
rows.append("Observations & "+str(R["ardl_sel"]["n"])+" & "+" & ".join(str(int(r.resid.shape[0])) for r in [fm,cc,do])+" \\\\")
open("tables/t15_lr.tex","w").write("\n".join(rows))
crow=[("ARDL bounds F-statistic",bt_f.stat,None,f"I(0): {cv_f.loc[5.0,'lower']:.2f}; I(1): {cv_f.loc[5.0,'upper']:.2f}",bt_f.p_values["upper"]),
      ("Engle and Granger $\\tau$",eg.stat,None,f"{eg.critical_values[5]:.2f}",eg.pvalue),
      ("Phillips and Ouliaris $Z_t$",po_z.stat,None,f"{po_z.critical_values[5]:.2f}",po_z.pvalue),
      ("Phillips and Ouliaris $Z_\\alpha$",po_a.stat,None,f"{po_a.critical_values[5]:.2f}",po_a.pvalue)]
rows=[f"{n} & {f3(st)} & {cv.replace('-','$-$')} & {pv:.3f} \\\\" for n,st,_,cv,pv in crow]
open("tables/t14_coint.tex","w").write("\n".join(rows))
R["coint"]["cv"]={"EG":float(eg.critical_values[5]),"POZt":float(po_z.critical_values[5]),"POZa":float(po_a.critical_values[5])}

# ---------- 4. Toda-Yamamoto (1995) Granger non-causality in a levels VAR
from statsmodels.tsa.api import VAR
V=s[["MCAP","GOV","CREDIT"]].copy()
sel_var=VAR(V).select_order(maxlags=2); kopt=max(1,int(sel_var.aic)); dmax=1
vr=VAR(V).fit(kopt+dmax,trend="c")
def ty(caused,causing):
    names=vr.params.index; idx=[f"L{l}.{causing}" for l in range(1,kopt+1)]
    b=vr.params[caused].loc[idx].values; cov=vr.cov_params()
    ci_=[f"{i}" for i in idx]; full=[(f"{i}",caused) for i in idx]
    Vm=cov.loc[[(f"{i}",caused) for i in idx] if isinstance(cov.index,pd.MultiIndex) else [f"{i}" for i in idx]].values if False else None
    # build covariance of the selected coefficients
    k=len(names); eq=list(vr.params.columns).index(caused)
    pos=[eq*k+list(names).index(i) for i in idx]
    S=vr.cov_params().values[np.ix_(pos,pos)]
    W=float(b@np.linalg.solve(S,b)); return W,1-chi2.cdf(W,len(idx))
pairs=[("GOV","MCAP"),("MCAP","GOV"),("CREDIT","MCAP"),("MCAP","CREDIT"),("GOV","CREDIT"),("CREDIT","GOV")]
rows=[];TY={}
for a,b in pairs:
    W,pv=ty(b,a); TY[f"{a}->{b}"]=[W,pv]
    rows.append(f"{a} $\\rightarrow$ {b} & {W:.3f} & {pv:.3f} & {'Reject' if pv<.05 else ('Reject at 10\\%' if pv<.10 else 'Do not reject')} \\\\")
open("tables/t16_ty.tex","w").write("\n".join(rows)); R["ty"]={"k":kopt,"dmax":dmax,"tests":TY}

# ---------- 5. Small-sample inference on the interaction
m=d.loc[1993:2025,["MCAP","GOV","CREDIT"]+CTRL].dropna().copy()
m["G"]=m.GOV-m.GOV.mean(); m["C"]=m.CREDIT-m.CREDIT.mean(); m["GxC"]=m.G*m.C
X=sm.add_constant(m[["G","C","GxC"]+CTRL]); y=m.MCAP; n=len(y)
inf={}
for nm,kw in [("Newey and West, 2 lags",dict(cov_type="HAC",cov_kwds={"maxlags":2})),("Newey and West, 3 lags",dict(cov_type="HAC",cov_kwds={"maxlags":3})),
              ("Newey and West, 2 lags, small-sample t",dict(cov_type="HAC",cov_kwds={"maxlags":2},use_t=True)),("HC3",dict(cov_type="HC3")),("Conventional OLS",{})]:
    r=sm.OLS(y,X).fit(**kw); inf[nm]=[float(r.params.GxC),float(r.bse.GxC),float(r.pvalues.GxC)]
# wild restricted bootstrap-t (Webb six-point weights) under H0: beta3=0
r_u=sm.OLS(y,X).fit(cov_type="HC3"); t_obs=r_u.tvalues.GxC
Xr=X.drop(columns="GxC"); rr=sm.OLS(y,Xr).fit(); fit_r=rr.fittedvalues; e_r=rr.resid
w6=np.array([-np.sqrt(1.5),-1,-np.sqrt(.5),np.sqrt(.5),1,np.sqrt(1.5)])
B=9999; tb=np.empty(B)
for i in range(B):
    ys=fit_r+e_r*rng.choice(w6,size=n); tb[i]=sm.OLS(ys,X).fit(cov_type="HC3").tvalues.GxC
p_wild=float(np.mean(np.abs(tb)>=abs(t_obs)))
inf["Wild bootstrap-t (Webb weights, HC3)"]=[float(r_u.params.GxC),float(r_u.bse.GxC),p_wild]
ext=json.load(open("code/extensions_results.json"))
R["inf"]=inf
pf=lambda x:"$<$0.001" if x<0.001 else f"{x:.3f}"
rows=[f"{k} & {f3(v[0])} & {v[1]:.4f} & {pf(v[2])} \\\\" for k,v in inf.items()]
bc=ext.get("boot_ci")
if bc: rows.append(f"Moving-block bootstrap (block of 3) & {f3(inf['HC3'][0])} & \\multicolumn{{2}}{{c}}{{95\\% CI [{f3(bc[0])}, {f3(bc[1])}]}} \\\\")
open("tables/t17_inf.tex","w").write("\n".join(rows))

# ---------- 6. Recursive CUSUM and CUSUM of squares (Brown, Durbin and Evans 1975)
Xc=X.drop(columns="COVID")  # COVID dummy is zero before 2020, so early recursive fits would be singular
r0=sm.OLS(y,Xc).fit()
rres=recursive_olsresiduals(r0,skip=None)
rr_=rres[3]; k=Xc.shape[1]; w=rr_[k:]; w=w[~np.isnan(w)]; T=len(w)
sig=np.std(w,ddof=1); cus=np.cumsum(w)/sig
tt=np.arange(1,T+1); a=0.948; bnd=a*np.sqrt(T)+2*a*tt/np.sqrt(T)
cs2=np.cumsum(w**2)/np.sum(w**2)
# 5% critical value of the CUSUM of squares by simulation under the null of i.i.d. normal recursive residuals
_g=np.random.default_rng(11); _sim=[]
for _ in range(50000):
    _w=_g.standard_normal(T); _c=np.cumsum(_w**2)/np.sum(_w**2); _sim.append(np.max(np.abs(_c-np.arange(1,T+1)/T)))
c0=float(np.percentile(_sim,95))
exp_=tt/T
yrs=y.index[k:][:T]
R["cusum"]={"T":T,"max_abs_ratio":float(np.max(np.abs(cus)/bnd)),"cusumsq_maxdev":float(np.max(np.abs(cs2-exp_))),"c0":c0,
 "cusum_inside":bool(np.all(np.abs(cus)<=bnd)),"cusumsq_inside":bool(np.all(np.abs(cs2-exp_)<=c0))}
fig,ax=plt.subplots(1,2,figsize=(6.6,2.9))
ax[0].plot(yrs,cus,color="#1F3864",lw=1.8,label="CUSUM"); ax[0].plot(yrs,bnd,"--",color="#C00000",lw=1); ax[0].plot(yrs,-bnd,"--",color="#C00000",lw=1)
ax[0].set_title("(a) CUSUM",fontsize=9.5)
ax[1].plot(yrs,cs2,color="#1F3864",lw=1.8); ax[1].plot(yrs,exp_+c0,"--",color="#C00000",lw=1); ax[1].plot(yrs,exp_-c0,"--",color="#C00000",lw=1)
ax[1].set_title("(b) CUSUM of squares",fontsize=9.5)
for a_ in ax: a_.spines[["top","right"]].set_visible(False); a_.grid(alpha=.25); a_.set_xlabel("Year",fontsize=8.5); a_.tick_params(labelsize=8)
plt.tight_layout(); plt.savefig("figures/fig7_cusum.pdf"); plt.close()
json.dump(R,open("code/methods2_results.json","w"),indent=1,default=float)
print(json.dumps(R,indent=1,default=float))
