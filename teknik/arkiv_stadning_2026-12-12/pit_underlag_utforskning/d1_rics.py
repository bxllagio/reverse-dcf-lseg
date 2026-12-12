"""D1/D2: ISIN -> RIC för nya PIT-bolag, plus noterings-/avnoteringsdatum från LSEG."""
import sys; sys.path.insert(0,'.')
import warnings; warnings.filterwarnings('ignore')
import lseg.data as ld, pandas as pd
from lseg_utils import open_session, setup_logging
log=setup_logging('pit_d1'); open_session(log)
pd.set_option('display.width',250); pd.set_option('display.max_columns',12); pd.set_option('display.max_rows',200)
a=pd.read_csv('pit_underlag/all_sto.csv')
a=a[a['isin'].astype(str).str.match(r'^[A-Z]{2}[A-Z0-9]{9}\d$')]
isins=a.drop_duplicates('isin')[['company','name','isin']]
out=[]
for i in range(0,len(isins),50):
    b=isins.iloc[i:i+50]
    try:
        r=ld.get_data(b['isin'].tolist(),['TR.RIC','TR.CommonName','TR.ExchangeName','TR.IPODate','TR.FirstTradeDate','TR.DelistedDate','TR.InstrumentIsActive'])
        out.append(r)
    except Exception as e: print('ERR',str(e)[:200])
r=pd.concat(out); print(list(r.columns)); r=r.rename(columns={r.columns[0]:'isin'})
r=isins.merge(r,on='isin',how='left')
r.to_csv('pit_underlag/isin_ric.csv',index=False)
print(len(r), r.ric.notna().sum())
ld.close_session()
