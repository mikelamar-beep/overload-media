import numpy as np,soundfile as sf,sys,csv
SR=48000;k=sys.argv[1]
END={'A':15.6,'B':14.4,'C':14.6,'D':14.6}[k];CARD=END+(5 if k=='A' else 4.6);DUR=END+(6.6 if k=='A' else 6.2)
R1=END+(.7 if k not in 'CD' else .6);R2=END+(2.5 if k=='A' else 2.3)
N=int(SR*DUR);o=np.zeros((N+SR*3,2));rng=np.random.default_rng(3)
def add(x,t,v=1,pan=0):
    i=int(t*SR);x=x[:len(o)-i];o[i:i+len(x),0]+=x*v*(1-pan*.5);o[i:i+len(x),1]+=x*v*(1+pan*.5)
mid=lambda m:440*2**((m-69)/12)
def pluck(m,d=.7):
    t=np.arange(int(SR*d))/SR;f=mid(m);return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)*np.exp(-9*t)+.18*np.sin(2*np.pi*f*3.98*t)*np.exp(-22*t))*np.exp(-5.5*t)*np.minimum(1,t/.003)
def pad(ms,d):
    t=np.arange(int(SR*d))/SR;e=np.minimum(1,t/.5)*np.minimum(1,(d-t)/.5)
    return sum(np.sin(2*np.pi*mid(m)*t*(1+x))*(.6+.4*np.sin(2*np.pi*.3*t+m)) for m in ms for x in(-.0015,.0015))*e/len(ms)
def kick():
    t=np.arange(int(SR*.35))/SR;return np.sin(2*np.pi*(48*t+9*(1-np.exp(-28*t))))*np.exp(-9*t)
def hat():
    t=np.arange(int(SR*.05))/SR;x=rng.normal(size=len(t));return np.diff(x,prepend=0)*np.exp(-90*t)
bt=60/112;CH=[[50,57,62,66],[47,54,59,62],[43,50,55,59],[45,52,57,61]]
SC=[62,64,66,69,71,74,76,78,81,83,86,88]
b=0;t=0
while t<END-.05:
    bar=int(b//8);c=CH[bar%4];pr=t/END
    if b%8==0:add(pad(c,bt*4+.4),t,.10)
    if k in 'CD':
        import bisect
        Y=np.interp(t,[0,.9,5.6,6.9,14.6],[1890,1896,1956,1958,2026]);rows=[(int(r['year']),float(r['women' if k=='C' else 'men'])) for r in csv.DictReader(open('age.csv'))]
        a=np.interp(Y,*zip(*rows));i=int(np.clip(((a-20)/(28.6-20) if k=='C' else (a-22.4)/8.1)*9,0,9))+[0,1,2,1][b%4]
    else: i=int(pr*7)+[0,2,4,2,3,1,4,2][b%8]
    add(pluck(SC[min(i,11)]),t,.16+.05*(b%4==0),[-.5,.5][b%2])
    if b%2==0 and t>1:add(kick(),t,.42)
    if t>END*.45:add(hat(),t+bt/4,.018+.02*pr)
    b+=1;t=b*bt/2
# riser into the reveal
d=2.2;t=np.arange(int(SR*d))/SR;x=rng.normal(size=len(t));x=np.convolve(x,np.ones(12)/12,'same');add(x*(t/d)**2.5,R1-d,.35)
t=np.arange(int(SR*1.6))/SR;add(np.sin(2*np.pi*(41*t+14*(1-np.exp(-16*t))))*np.exp(-3*t),R1,.8)
for j,m in enumerate([62,69,74]):add(pluck(m,1.6),R1+j*.03,.2)
add(pad(CH[2],R2-R1+.5),R1,.13)
for j,m in enumerate([66,69,74,78]):add(pluck(m,1.8),R2+j*.07,.24)
add(pad(CH[0],DUR-R2),R2,.14)
for j,m in enumerate([74,78,81,86]):add(pluck(m,2),CARD+j*.09,.24)
dl=int(.23*SR);w=o.copy()
for q in range(1,4):w[dl*q:]+=o[:-dl*q,::-1]*.28**q
w=w[:N];w[-int(.3*SR):]*=np.linspace(1,0,int(.3*SR))[:,None]
w=np.tanh(w*1.25);w*=.89/abs(w).max();sf.write(f's{k}.wav',w,SR)
