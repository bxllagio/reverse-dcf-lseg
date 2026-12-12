import sys; sys.path.insert(0,'.')
import warnings; warnings.filterwarnings('ignore')
import lseg.data as ld, pandas as pd
from lseg_utils import open_session, setup_logging
log=setup_logging('pit_d1'); open_session(log)
pd.set_option('display.width',250)
cands=['EPIRa.ST','EPIRb.ST','LIFCOb.ST','LOOMIS.ST','LOOMb.ST','MTGb.ST','MTGa.ST','NETENTb.ST','NETb.ST','SWMA.ST','FINGb.ST','NOBI.ST','EPROb.ST','LUNE.ST','EVOG.ST']
for c in cands:
    try:
        r=ld.get_data(c,['TR.CommonName','TR.ISIN','TR.IPODate','TR.InstrumentIsActive'])
        print(c, r.iloc[0,1:].tolist())
    except Exception as e: print(c,'ERR',str(e)[:80])
# sök avnoterade via ISIN med SymbolConversion
try:
    from lseg.data.discovery import convert_symbols, SymbolTypes
    for isin in ['SE0012455525','SE0000310336','SE0011089200']:
        try: print(isin, convert_symbols(isin, from_symbol_type=SymbolTypes.ISIN, to_symbol_types=[SymbolTypes.RIC]).to_dict('records'))
        except Exception as e: print(isin,'conv ERR',str(e)[:80])
except Exception as e: print('no discovery',e)
ld.close_session()
