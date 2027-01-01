import pyreadstat,pandas as pd,numpy as np,glob,json
g=glob.glob('/tmp/hc/Moh*/HCMST 2017 to 2022*.sav')[0]
n,_=pyreadstat.read_sav(g);o,_=pyreadstat.read_sav('/tmp/hc/lunageens_HowCouplesMeetandStayTogether/HCMST_2009_Data_ver_3.04.sav')
C=['friends','family','work','bar','church','school','college','neighbors','online']
def w(p,y,ss,wt):
    d=n[n[ss]!=1] if ss else n
    pre=p+'_q24_'
    return pd.DataFrame(dict(y=d[y],w=d[wt],friends=d[pre+'met_through_friend'],family=d[pre+'met_through_family'],work=d[pre+'met_as_through_cowork'],bar=d[pre+'bar_restaurant'],church=d[pre+'church'],school=d[pre+'school'],college=d[pre+'college'],neighbors=d[pre+'met_through_as_nghbrs'],online=d[pre+'met_online'],src=p))
d=o[o.same_sex_couple==0]
print(sorted(n.w1_same_sex_couple.dropna().unique()),sorted(o.same_sex_couple.dropna().unique()),o.how_long_ago_first_met.describe()[['min','max']].tolist())
A=pd.DataFrame(dict(y=2009-d.how_long_ago_first_met,w=d.weight2,friends=d.met_through_friends,family=d.met_through_family,work=d.met_through_as_coworkers,bar=d.q24_bar_restaurant,church=d.q24_church,school=d.q24_school,college=d.q24_college,neighbors=d.met_through_as_neighbors,online=d.q24_met_online,src='2009'))
B=w('w1','w1_q21a_year','w1_same_sex_couple','w1_weight_combo')
E2=w('w2','w2_q21a_year','w2_same_sex_couple','w2_combo_weight');E3=w('w3','w3_Q21A_year','w3_same_sex_couple','w3_combo_weight')
D=pd.concat([A,B,E2,E3]).dropna();D=D[(D.y>1930)&(D.y<2023)]
for s,x in D.groupby('src'):D.loc[x.index.intersection(D.index)[:0],'w']=0
D=D.reset_index(drop=True);D['w']=D.groupby('src').w.transform(lambda x:x/x.mean())
print(D.groupby('src').size().to_dict())
b=pd.cut(D.y,[1930,1945,1950,1955,1960,1965,1970,1975,1980,1985,1990,1995,2000,2005,2010,2013,2016,2019,2022])
t=D.groupby(b,observed=True).apply(lambda x:pd.Series({**{c:round(100*np.average(x[c],weights=x.w),1) for c in C},'n':len(x)}));print(t.to_string())
Y=np.arange(1940,2022)
def sm(c,h):
    r=[]
    for y in Y:
        k=D.w*np.exp(-.5*((D.y-y)/h)**2);X=np.c_[np.ones(len(D)),D.y-y];W=k.values
        be=[np.average(D[c],weights=W)] if c!='online' else np.linalg.solve((X*W[:,None]).T@X,(X*W[:,None]).T@D[c].values);r.append(max(0,be[0]*100))
    return r
S={c:sm(c,2.2 if c=='online' else 5) for c in C}
S['online']=[0 if y<1993 else v for y,v in zip(Y,S['online'])]
T=pd.DataFrame(S,index=Y).round(1);print(T.iloc[[0,5,10,20,30,40,50,55,60,65,69,73,75,77,79,81]].to_string())
T.to_csv('met.csv')
