import pandas as pd,glob,re,sys
rows=[]
for f in sorted(glob.glob('dl/*.xls*')):
    x=pd.ExcelFile(f)
    s=[n for n in x.sheet_names if n.strip().lower()=='nordic list'][0]
    d=pd.read_excel(f,sheet_name=s,header=None)
    d=d.iloc[:,:7]; d.columns=['name','cur','exch','seg','sector','short','isin']
    d=d[(d.exch=='STO')]
    d['file']=f.split('/')[-1]
    rows.append(d)
a=pd.concat(rows)
a['company']=a['name'].str.replace(r'\s*,?\s*(ser\.|series|Ser\.)\s*\w+$','',regex=True).str.replace(r'\s+(SDB|ADR)$','',regex=True).str.strip()
a.to_csv('all_sto.csv',index=False)
print(a.groupby(['file','seg']).company.nunique().unstack())
