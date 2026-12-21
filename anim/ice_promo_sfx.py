"""Sound effects for ice-climbing-promo.html, synthesised and placed on the animation's own event times."""
import numpy as np,sys,wave
sr=44100;D=15.5;N=int(sr*D);o=np.zeros(N);r=np.random.default_rng(4)
def add(t,s,v):
    i=int(t*sr)
    if i<0 or i>=N:return
    s=s[:N-i];o[i:i+len(s)]+=s*v
def T(d):return np.arange(int(sr*d))/sr
def band(x,lo,hi):
    f=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);f*=1/(1+(lo/np.maximum(q,1))**4)/(1+(q/hi)**4);return np.fft.irfft(f,len(x))
def noise(d,lo,hi):x=band(r.standard_normal(int(sr*d)),lo,hi);return x/np.abs(x).max()
def hit(v,t,big=1):
    x=T(.5);add(t,noise(.5,1400,9000)*np.exp(-x*38),.8*v);add(t,np.sin(2*np.pi*(95*x+30*(1-np.exp(-x*30))/30))*np.exp(-x*17),.75*v*big)
    for f in(2350,3710,5230):add(t,np.sin(2*np.pi*f*x)*np.exp(-x*(24+f/300)),.10*v)
    for k in range(int(12*v)):  # chips tinkling down
        y=T(.09);add(t+.08+r.random()*.75,np.sin(2*np.pi*r.uniform(3000,7600)*y)*np.exp(-y*75),.07*v*r.random())
def whoosh(t,d,v):x=np.linspace(0,1,int(sr*d));add(t,noise(d,350,2600)*np.sin(np.pi*x)**2*x,v)
def crunch(t,v):
    for k in range(7):y=T(.05);add(t+k*.022+r.random()*.01,noise(.05,900,5200)*np.exp(-y*70),v*r.uniform(.4,1))
w=noise(D,120,700);l=np.interp(np.arange(N)/sr,np.arange(0,D+1,.7),r.uniform(.35,1,len(np.arange(0,D+1,.7))));o+=w*l*.085
for h in(.92,2.28):whoosh(h-.34,.36,.5)
hit(.85,.92);hit(1.1,2.28,1.2);whoosh(2.95,.42,.4)
P,A=1.14,3.35
for i,off in enumerate([0,.5,.25,.75]):
    for k in range(-1,6):
        t=P*(k+.32-off)
        if 0<=t<3.7:(hit(.42,A+t,.6) if i<2 else crunch(A+t-.03,.3))
C=7.2;whoosh(C-.12,.4,.4)
for a,b in((.42,.98),(1.14,1.6)):whoosh(C+a-.05,.3,.22);crunch(C+b,.6)
G=9.36;whoosh(G-.32,.45,.45);x=T(.4);add(G+.62,np.sin(2*np.pi*(120*x-60*x*x))*np.exp(-x*15),.75);crunch(G+.62,.6)
for k in range(5):y=T(.06);add(G+1.17+k*.11,noise(.06,500,1800)*np.exp(-y*60),.3)
y=T(.12);add(G+1.75,noise(.12,300,4000)*np.exp(-y*45),.7)
for k,f in enumerate((1046.5,1318.5,1568,2093,2637)):x=T(1.7);add(G+1.8+k*.075,(np.sin(2*np.pi*f*x)+.35*np.sin(2*np.pi*f*2.76*x)*np.exp(-x*6))*np.exp(-x*3.3),.17)
crunch(G+2.5,.35);o=np.tanh(o*1.1);o/=np.abs(o).max()/.9
with wave.open(sys.argv[1],'wb')as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((o*32767).astype('<i2').tobytes())
