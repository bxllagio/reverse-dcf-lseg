import sys; sys.path.insert(0,'.')
import warnings; warnings.filterwarnings('ignore')
import lseg.data as ld, pandas as pd
from lseg_utils import open_session, setup_logging
log=setup_logging('pit_d1'); open_session(log)
pd.set_option('display.width',250); pd.set_option('display.max_columns',10)
for q in ['NetEnt','Swedish Match','Lundin Energy']:
    try:
        r=ld.discovery.search(view=ld.discovery.Views.EQUITY_QUOTES, query=q, top=15,
            filter="ExchangeCode eq 'STO'", select='RIC,DTSubjectName,ExchangeCode,IsPrimaryQuote,RetireDate,AssetState')
        print(q); print(r)
    except Exception as e: print(q,'ERR',str(e)[:150])
for c in ['NETENTb.ST^L20','NETb.ST^L20','SWMA.ST^L22','SWMA.ST^K22','SWMA.ST^A23','NETEb.ST^L20']:
    try:
        r=ld.get_data(c,['TR.CommonName']); print(c, r.iloc[0,1:].tolist())
    except Exception as e: print(c,'ERR',str(e)[:60])
ld.close_session()
