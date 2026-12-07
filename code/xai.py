"""XAI robustness: tree ensembles + SHAP. Run from project root: python code/xai.py"""
import pandas as pd, numpy as np, shap, json, warnings
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.inspection import permutation_importance
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Liberation Serif","TeX Gyre Termes","DejaVu Serif"],"font.size":10})
warnings.filterwarnings("ignore")
d=pd.read_excel("data/Oman_dataset_full_1990_2025.xlsx","Annual_Data").set_index("Year"); d["LNOIL"]=np.log(d.BRENT_USD)
F={"GOVEXP_GDP_IMF":"GOV","CREDIT_EXT":"CREDIT","LNOIL":"ln oil price","GDP_GROWTH_WDI":"Real GDP growth","TRADE_EXT":"Trade openness"}
s=d.loc[1993:2025,["MCAP_GDP_WDI"]+list(F)].dropna().rename(columns=F); y=s.pop("MCAP_GDP_WDI"); X=s
M={"Linear regression (OLS)":LinearRegression(),
"Random forest":RandomForestRegressor(n_estimators=500,max_depth=3,min_samples_leaf=3,random_state=42),
"Extremely randomized trees":ExtraTreesRegressor(n_estimators=500,max_depth=3,min_samples_leaf=3,random_state=42),
"Gradient boosting":GradientBoostingRegressor(n_estimators=300,max_depth=2,learning_rate=0.05,subsample=0.8,min_samples_leaf=3,random_state=42)}
rows=[];perf={}
for n,m in M.items():
    p=cross_val_predict(m,X,y,cv=LeaveOneOut()); m.fit(X,y)
    rmse=np.sqrt(((y-p)**2).mean()); r2=1-((y-p)**2).sum()/((y-y.mean())**2).sum(); perf[n]=(rmse,r2,m.score(X,y))
    rows.append(f"{n} & {rmse:.2f} & {r2:.3f} & {m.score(X,y):.3f} \\\\")
open("tables/t07_xai_a.tex","w").write("\n".join(rows))
best=min([k for k in perf if k!="Linear regression (OLS)"],key=lambda k:perf[k][0]); mb=M[best]
ex=shap.TreeExplainer(mb); sv=ex.shap_values(X); iv=ex.shap_interaction_values(X)
pi=permutation_importance(mb,X,y,n_repeats=200,random_state=42)
imp=pd.DataFrame({"f":X.columns,"shap":np.abs(sv).mean(0),"pi":pi.importances_mean,"pisd":pi.importances_std}).sort_values("shap",ascending=False)
rows=[f"{r.f} & {r.shap:.3f} & {r.pi:.3f} & ({r.pisd:.3f}) \\\\" for r in imp.itertuples()]
open("tables/t07_xai_b.tex","w").write("\n".join(rows))
cols=list(X.columns); inter=sorted([(cols[i]+" $\\times$ "+cols[j],2*np.abs(iv[:,i,j]).mean()) for i in range(len(cols)) for j in range(i+1,len(cols))],key=lambda t:-t[1])
gi=cols.index("GOV"); ci=cols.index("CREDIT"); g=sv[:,gi]; c=X.CREDIT; med=c.median(); gx=X.GOV
low=np.polyfit(gx[c<=med],g[c<=med],1)[0]; high=np.polyfit(gx[c>med],g[c>med],1)[0]
rank_int=[k for k,_ in inter].index("GOV $\\times$ CREDIT")+1
rows=[f"Low-credit years (CREDIT $\\leq$ {med:.1f}\\%) & {int((c<=med).sum())} & {low:.3f} \\\\",f"High-credit years (CREDIT $>$ {med:.1f}\\%) & {int((c>med).sum())} & {high:.3f} \\\\"]
open("tables/t07_xai_c.tex","w").write("\n".join(rows))
plt.figure(); shap.summary_plot(sv,X,show=False,plot_size=(6.5,3.6),color_bar_label="Feature value"); plt.tight_layout(); plt.savefig("figures/fig3_shap_summary.pdf"); plt.close()
fig,ax=plt.subplots(figsize=(6.5,3.9)); sc=ax.scatter(gx,g,c=c,cmap="coolwarm",s=40,edgecolor="k",lw=.4)
for mask,col,lb,sl in [(c<=med,"#2166ac","Low-credit years",low),(c>med,"#b2182b","High-credit years",high)]:
    xx=np.linspace(gx[mask].min(),gx[mask].max(),10); ax.plot(xx,np.polyval(np.polyfit(gx[mask],g[mask],1),xx),color=col,lw=2,label=f"{lb} (slope {sl:.2f})")
cb=plt.colorbar(sc); cb.set_label("CREDIT (% of GDP)"); ax.axhline(0,color="grey",lw=.8)
ax.set_xlabel("Government expenditure (% of GDP)"); ax.set_ylabel("SHAP value of GOV"); ax.legend(frameon=False,fontsize=8.5); ax.spines[["top","right"]].set_visible(False)
plt.tight_layout(); plt.savefig("figures/fig4_shap_dependence.pdf"); plt.close()
out={"best":best,"perf":perf,"imp":imp.to_dict("records"),"inter":inter,"rank_int":rank_int,"low":low,"high":high,"med":med,"n":len(X)}
json.dump(out,open("code/xai_results.json","w"),indent=1,default=float); print(json.dumps(out,indent=1,default=float))

# typeset negative numbers in generated table rows as math minus signs
import re as _re, glob as _glob
for _f in _glob.glob("tables/t0*.tex")+_glob.glob("tables/tA*.tex"):
    _s=open(_f).read(); _n=_re.sub(r'(&\s*)-(\d)',r'\1$-$\2',_s)
    if _n!=_s: open(_f,"w").write(_n)
