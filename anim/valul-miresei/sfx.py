"""Sound effects for valul-miresei/film.py, synthesised and placed on the animation's own event times."""
import numpy as np,sys,wave
sr=44100;D=22.5;N=int(sr*D);o=np.zeros(N);r=np.random.default_rng(4)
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
w=noise(D,120,700);l=np.interp(np.arange(N)/sr,np.arange(0,D+1,.7),r.uniform(.35,1,len(np.arange(0,D+1,.7))));o+=w*l*.08
whoosh(.12,.4,.6);hit(1.2,.5,1.3);whoosh(3.3,.35,.4);whoosh(3.6,.36,.45);hit(.8,3.95,1.2)
for c in(7.4,12.4,16.6):whoosh(c-.2,.42,.45)
for c,f in((12.45,48),(16.65,42)):
    x=T(1.4);add(c,np.sin(2*np.pi*(f*x+18*(1-np.exp(-x*9))/9))*np.exp(-x*3.2),.8)
for k in range(7):y=T(.06);add(13.55+k*.11,noise(.06,1800,6000)*np.exp(-y*80),.22)
for k,f in enumerate((1046.5,1318.5,1568,2093)):x=T(1.7);add(17.3+k*.075,np.sin(2*np.pi*f*x)*np.exp(-x*3.3),.12)
o=np.tanh(o*1.1);o/=np.abs(o).max()/.9
with wave.open(sys.argv[1],'wb')as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((o*32767).astype('<i2').tobytes())
