"""Appendix Table A4: composition of private-sector credit by borrower, 2015-2025.
Run from the repository root: python code/appendix_composition.py"""
import pandas as pd
d = pd.read_excel("data/Oman_dataset_full_1990_2025.xlsx", "Annual_Data").set_index("Year").loc[2015:2025]
rows = [f"{y} & {r.CBO_PrivCredit_OMRbn:.2f} & {r.CA_NFC_SHARE:.1f} & {r.CA_HH_SHARE:.1f} & {r.CA_FIN_SHARE:.1f} & {r.CA_OTHER_SHARE:.1f} \\\\"
        for y, r in d.iterrows()]
open("tables/tA3_composition.tex", "w").write("\n".join(rows))
print("\n".join(rows))
