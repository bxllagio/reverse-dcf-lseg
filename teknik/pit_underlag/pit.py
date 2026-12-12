import pandas as pd
a=pd.read_csv('all_sto.csv'); a['seg']=a.seg.str.upper()
YE={2009:'65904',2010:'68959',2011:'73823',2013:'88639',2014:'96071',2015:'100514',2016:'103919',2017:'106737',2018:'109576',2019:'110306',2020:'110499'}
L={}
for y,k in YE.items():
    f=[x for x in a.file.unique() if x.startswith(k)][0]
    L[y]=set(a[(a.file==f)&(a.seg=='LARGE')].company)
# 2012: no list; show bracket union for info
L2012_lo=L[2011]; L2012_hi=set(a[(a.file.str.startswith('87749'))&(a.seg=='LARGE')].company)
EXCL_FIN={'Atrium Ljungberg AB','Avanza Bank Holding AB','Castellum AB','Collector AB','EQT AB','Fabege AB','Fastighets AB Balder','Fastighets AB Balder pref.','Fastpartner AB','Fastpartner AB pref.','Hemfosa Fastigheter AB','Hemfosa Fastigheter AB pref','Hufvudstaden AB','Industrivärden, AB','Investor AB','Kinnevik AB','Kinnevik, Investment AB','Klövern AB','Klövern AB pref.','Kungsleden AB','Latour, Investmentab.','Lundbergföretagen AB, L E','Melker Schörling AB','Nordea Bank AB','Nordea Bank Abp','Arion Banki hf.','Arion banki hf.','Nyfosa AB','Pandox AB','Ratos AB','Ratos AB pref','Ratos AB pref.','Resurs Holding AB','Sagax AB','Sagax AB pref','Samhällsbyggnadsbolaget i Norden AB','Skandinaviska Enskilda Banken','Svenska Handelsbanken','Swedbank AB pref','Swedbank AB ser A','Wallenstam AB','Wihlborgs Fastigheter AB','Hakon Invest AB','Fastighets AB Balder pref.'}
EXCL_FOREIGN={'ABB Ltd','AstraZeneca PLC','Autoliv Inc.','Stora Enso Oyj','Lundin Mining Corporation','Millicom International Cellular S.A.','Africa Oil Corp.','EnQuest plc','SEMAFO Inc.','Tieto Oyj','TietoEVRY Oyj','Ahlstrom-Munksjö Oyj','Veoneer, Inc.','Kindred Group Plc','Unibet Group Plc','Oriflame Cosmetics S.A,','Oriflame Holding AG','Alliance Oil Company Ltd.','Alliance Oil Company Ltd. SDB pref','Fenix Outdoor International AG','TRATON SE','Evolution Gaming Group AB'}
EXCL_OTHER={'Svenska Cellulosa AB SCA'}
OURS={'AAK AB':'AAK','AarhusKarlshamn AB':'AAK','Addtech AB':'ADDT','Alfa Laval AB':'ALFA','ASSA ABLOY AB':'ASSA','Atlas Copco AB':'ATCO','Axfood AB':'AXFO','Beijer Ref AB':'BEIJ','Betsson AB':'BETS','BillerudKorsnäs AB':'BILL','Boliden AB':'BOL','Electrolux, AB':'ELUX','Elekta AB':'EKTA','Ericsson, Telefonab. L M':'ERIC','Getinge AB':'GETI','Hennes & Mauritz AB, H & M':'HM','Hexagon AB':'HEXA','Holmen AB':'HOLM','JM AB':'JM','Mycronic AB':'MYCR','NCC AB':'NCC','NIBE Industrier AB':'NIBE','Nolato AB':'NOLA','Peab AB':'PEAB','SAAB AB':'SAAB','SKF, AB':'SKF','SSAB  AB':'SSAB','SSAB AB':'SSAB','SWECO AB':'SWEC','Sandvik AB':'SAND','Securitas AB':'SECU','Skanska AB':'SKA','Tele2 AB':'TEL2','Telia Company AB':'TELIA','TeliaSonera AB':'TELIA','Trelleborg AB':'TREL','Vitrolife AB':'VITR','Volvo, AB':'VOLV','ÅF AB':'AFRY','ÅF Pöyry AB':'AFRY'}
rows=[]
for y,s in sorted(L.items()):
    for c in s:
        cat='egen' if c in OURS else 'fin' if c in EXCL_FIN else 'utl' if c in EXCL_FOREIGN else 'SCA' if c in EXCL_OTHER else 'NY'
        rows.append((y,c,cat))
d=pd.DataFrame(rows,columns=['year','company','cat'])
print(d.pivot_table(index='year',columns='cat',values='company',aggfunc='count').fillna(0).astype(int))
ny=d[d.cat=='NY'].groupby('company').year.apply(lambda s:','.join(str(v)[2:] for v in sorted(s)))
print(ny.to_string())
eg=d[d.cat=='egen'].assign(t=lambda x:x.company.map(OURS)).groupby('t').year.apply(lambda s:','.join(str(v)[2:] for v in sorted(s)))
print(eg.to_string())
print('2012 bracket diff (in Sep13 not Mar11):',sorted(L2012_hi-L2012_lo),'\n(in Mar11 not Sep13):',sorted(L2012_lo-L2012_hi))
d.to_csv('pit_years.csv',index=False)
