"""2.5D film from one photo: cut-out axes over rebuilt ice. film.py <workdir> out.mp4 | film.py <workdir> sheet.jpg t1 t2 ..."""
import cv2,numpy as np,sys,subprocess,math
wd=sys.argv[1];rd=lambda f,m=1:cv2.imread(f'{wd}/{f}',m)
im=cv2.imread('/mnt/user-data/uploads/1bfe8804-image.jpg');bg=rd('bg.png');mr=rd('m_r.png',0);ml=rd('m_l.png',0);H,W=mr.shape
def line(m,ps,w):
    for a,b in zip(ps,ps[1:]):cv2.line(m,a,b,255,w)
line(ml,[(570,436),(480,505),(402,595),(352,695),(328,800),(322,905)],24);line(mr,[(780,280),(692,326),(628,402),(599,500),(592,640)],22)
line(ml,[(488,2110),(470,2250),(455,2400),(450,2576)],58);line(mr,[(822,2080),(818,2250),(822,2400),(822,2576)],58)
ml[mr>0]=0
cv2.ellipse(bg,(556,1335),(34,62),0,0,360,(0,0,0),-1);k=np.zeros((H,W),np.uint8);cv2.ellipse(k,(556,1335),(36,64),0,0,360,255,-1)
src=np.roll(im,-(-150),axis=0);a=cv2.GaussianBlur(cv2.dilate(k,np.ones((9,9))),(0,0),7)[...,None]/255.;bg=(bg*(1-a)+cv2.warpAffine(bg,np.float32([[1,0,0],[0,1,170]]),(W,H))*a).astype(np.uint8)
def layer(m):
    a=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))),(0,0),1.1);p=(im*(a[...,None]/255.)).astype(np.uint8);return np.dstack([p,a])
LR,LL=layer(mr),layer(ml)
OW,OH=1080,1920;XX,YY=np.meshgrid(np.arange(OW,dtype=np.float32),np.arange(OH,dtype=np.float32))
sm=lambda x:(lambda q:q*q*(3-2*q))(min(1,max(0,x)));eo=lambda x:1-(1-min(1,max(0,x)))**3
CUT=[0,3.5,7.4,11.6,15.6];END=22.5;HIT=(.5,3.95)
KF=[((770,725,810),(752,640,700)),((690,1288,1440),(700,1230,1290)),((560,1260,800),(700,1640,760)),((1050,820,640),(1060,1150,600)),((700,1240,1180),(700,1288,1430))]
PX=[(-26,14),(-34,34),(-22,26),(-10,10),(28,-20)]   # parallax travel of the near layer, in photo pixels
vig=1-.42*np.clip(((XX/OW-.5)**2*1.5+(YY/OH-.45)**2*1.25),0,1)
rng=np.random.default_rng(3)
fl=np.c_[rng.random((150,2)),rng.random(150)**2.2,rng.random((150,2))]
def chips(seed,n):
    q=np.random.default_rng(seed);an=q.uniform(-2.9,.9,n);sp=q.uniform(180,1500,n)
    return [(math.cos(a)*s,math.sin(a)*s-260,q.uniform(5,26),q.uniform(-9,9),q.uniform(.72,1),[(math.cos(b)*r,math.sin(b)*r) for b,r in zip(np.sort(q.uniform(0,6.28,5)),q.uniform(.5,1.1,5))]) for a,s in zip(an,sp)]
CH=[chips(5,95),chips(8,60)]
def rot(p,deg):c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg));return np.array([[c,-s,p[0]-c*p[0]+s*p[1]],[s,c,p[1]-s*p[0]-c*p[1]],[0,0,1]])
def swing(t,h,big):  # raised, whips in, tiny recoil
    u=t-h
    if u<-.42:return -big
    if u<0:return -big*(1-((u+.42)/.42)**3.2)
    return 1.3*math.exp(-u*13)*math.sin(u*58)
def comp(out,L,M):
    w=cv2.warpAffine(L,M[:2],(OW,OH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);a=w[...,3];x,y,ww,hh=cv2.boundingRect(a)
    if ww and hh:
        s=np.s_[y:y+hh,x:x+ww];ia=cv2.cvtColor(255-a[s],cv2.COLOR_GRAY2BGR);out[s]=cv2.add(cv2.multiply(out[s],ia,scale=1/255),w[s][...,:3])
def shot(t):
    i=max(k for k in range(5) if t>=CUT[k]);e=CUT[i+1] if i<4 else END;return i,(t-CUT[i])/(e-CUT[i]),t-CUT[i]
def still(t):
    i,p,l=shot(t);A,B=KF[i];q=p if i!=4 else eo(p*1.5);q=.35*sm(q)+.65*q
    cx,cy,w=[a+(b-a)*q for a,b in zip(A,B)]
    if i:w*=1-.20*(1-eo(l/.38))
    dx=PX[i][0]+(PX[i][1]-PX[i][0])*q;sh=0
    for h,am in zip(HIT,(15,11)):
        u=t-h
        if 0<=u<.6 and i==shot(h)[0]:sh=am*math.exp(-u*8);cx+=sh*math.sin(u*75);cy+=sh*math.cos(u*61);w*=1-.05*math.exp(-u*7)
    h=w*OH/OW;w=min(w,W-2);h=w*OH/OW;cx=min(max(cx,w/2),W-w/2);cy=min(max(cy,h/2),H-h/2);z=OW/w
    sx=XX/z+cx-w/2;sy=YY/z+cy-h/2
    n=np.clip((sx-520)/420,0,1);n=n*n*(3-2*n)
    o=cv2.remap(bg,sx-dx*(.12+.36*n),sy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    V=np.array([[z,0,-z*(cx-w/2)],[0,z,-z*(cy-h/2)],[0,0,1]]);T=lambda d:np.array([[1,0,d],[0,1,0],[0,0,1]])
    MR=V@T(dx)@(rot((800,1720),swing(t,HIT[0],24)) if i==0 else np.eye(3));ML=V@T(dx*.72)@(rot((500,1830),swing(t,HIT[1],17)) if i==1 else np.eye(3))
    if i!=3:
        for L,M,sd in((LL,ML,7),(LR,MR,12)):
            s=cv2.warpAffine(L[...,3],(T(0)@np.array([[.25,0,sd*z*.25],[0,.25,sd*z*.35],[0,0,1]])@M)[:2],(OW//4,OH//4));s=cv2.resize(cv2.GaussianBlur(s,(0,0),4),(OW,OH))
            o=cv2.multiply(o,cv2.cvtColor(255-(s*.5).astype(np.uint8),cv2.COLOR_GRAY2BGR),scale=1/255);comp(o,L,M)
    return o,(i,p,l,z,V@T(dx))
def light(o,t,i,p):  # a band of light travelling over the bright ice
    s=cv2.resize(o,(OW//4,OH//4));g=cv2.cvtColor(s,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    d=(XX[::4,::4]*.9+YY[::4,::4]*.45)/1600;b=np.exp(-((d-(-.25+1.7*((t*.36)%1)))/.13)**2)*np.clip(g*1.9-.55,0,1)
    gl=cv2.GaussianBlur((s*b[...,None]),(0,0),5)*.36+s*b[...,None]*.24;return cv2.add(o,cv2.resize(np.clip(gl*np.array([1,1,.95]),0,255).astype(np.uint8),(OW,OH)))
VG=(cv2.merge([vig]*3)*255).astype(np.uint8)
def frame(t):
    i,p,l=shot(t);fast=(i==0 and .1<t<.52) or (i==1 and HIT[1]-.4<t<HIT[1]+.02) or (i and l<.3)
    if fast:
        acc=np.zeros((OH,OW,3),np.uint16)
        for k in range(6):acc+=still(max(CUT[i],t+(k-5)/6/30*.8))[0]
        o=(acc//6).astype(np.uint8);inf=still(t)[1]
    else:o,inf=still(t)
    z,V=inf[3],inf[4];o=light(o,t,i,p)
    for h,c,tip,sc in((HIT[0],CH[0],(853,482),1),(HIT[1],CH[1],(742,600),.55)):
        u=t-h
        if u<0 or u>1.7 or i!=shot(h)[0]:continue
        P=V@np.array([*tip,1.])
        if u<.75:  # powder burst
            pf=np.zeros((OH//4,OW//4),np.float32);q=np.random.default_rng(1)
            for _ in range(26):
                a,r=q.uniform(-3,.6),q.uniform(20,230)*sc*eo(u*2.2);cv2.circle(pf,(int((P[0]+math.cos(a)*r)/4),int((P[1]+math.sin(a)*r+60*u*u)/4)),int((14+70*eo(u*2))*sc/4*q.uniform(.5,1.2))+1,1,-1)
            pf=cv2.resize(cv2.GaussianBlur(pf,(0,0),6),(OW,OH))*(.75*(1-u/.75)**1.4);o=(o*(1-pf[...,None])+pf[...,None]*np.array([255,246,226])).astype(np.uint8)
        for vx,vy,s,sp,br,sh in c:
            x,y=P[0]+vx*sc*u*(1-.22*u),P[1]+vy*sc*u+1500*sc*u*u
            if y>OH+40 or y<-40:continue
            an=sp*u;co,si=math.cos(an),math.sin(an);pts=np.array([[(x+(a*co-b*si*.6)*s*(.7+.6*sc)),(y+(a*si+b*co)*s*(.7+.6*sc))] for a,b in sh])
            f=min(1,(1.7-u)*2);col=np.array([255,236,196])*br;cv2.fillPoly(o,[np.int32(pts*16)],tuple(float(x) for x in col*f+np.array([215,160,95])*(1-f)),cv2.LINE_AA,4);cv2.polylines(o,[np.int32(pts[:3]*16)],False,(255,255,255),1,cv2.LINE_AA,4)
        if u<.12:o=cv2.addWeighted(o,1-.45*(1-u/.12),np.full_like(o,(255,238,205)),.45*(1-u/.12),0)
    sn=np.zeros((OH//2,OW//2),np.uint8);big=np.zeros((OH//4,OW//4),np.uint8)
    for x,y,d,a,b in fl:
        r=1+d*4.2;yy=((y+t*(.05+.16*d))%1.06-.03)*OH;xx=((x+.02*math.sin(t*1.3+a*6)+t*(.012+.05*d)*(1 if b>.2 else -.4))%1.06-.03)*OW
        if d<.6:cv2.circle(sn,(int(xx*8),int(yy*8)),int(r*8),int(120+110*b),-1,cv2.LINE_AA,4)
        else:cv2.circle(big,(int(xx*4),int(yy*4)),int((r*2.6)*4),int(70+60*b),-1,cv2.LINE_AA,4)
    s=cv2.add(cv2.resize(cv2.GaussianBlur(sn,(0,0),.7),(OW,OH)),cv2.resize(cv2.GaussianBlur(big,(0,0),2.2),(OW,OH)))
    o=cv2.add(o,cv2.cvtColor(s,cv2.COLOR_GRAY2BGR));o=cv2.multiply(o,VG,scale=1/255)
    if i==3:o=cv2.convertScaleAbs(o,alpha=.62)
    return o
if len(sys.argv)>3:
    cv2.imwrite(sys.argv[2],np.hstack([cv2.resize(frame(float(x)),(360,640),interpolation=cv2.INTER_AREA) for x in sys.argv[3:]]))
else:
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
    for n in range(int(END*30)):ff.stdin.write(frame(n/30).tobytes())
    ff.stdin.close();sys.exit(ff.wait())
