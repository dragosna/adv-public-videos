import cv2,numpy as np
im=cv2.imread('/mnt/user-data/uploads/1bfe8804-image.jpg');H,W=im.shape[:2]
R=[[(785,300,70),(700,340,110),(640,440,110),(635,600,115),(645,700,125),(660,900,140),(680,1070,150)],[(640,1140,190),(780,1140,80)],[(610,1200,150),(630,1400,170),(690,1560,190),(780,1690,190),(860,1660,100)],[(850,1750,60),(830,1850,130),(815,1990,140),(825,2100,90),(820,2250,85),(825,2400,85),(820,2575,85)],[(790,300,50),(830,420,60),(850,480,40)]]
L=[[(570,450,70),(500,500,110),(410,600,110),(365,740,115),(370,900,125),(385,1050,135),(410,1270,140)],[(330,1370,180),(500,1310,80)],[(310,1420,150),(340,1580,170),(420,1720,170),(490,1810,110)],[(510,1900,60),(490,2000,80),(485,2120,60),(470,2250,75),(455,2400,85),(450,2575,85)],[(560,440,40),(700,560,40),(708,630,30)]]
def ln(ps,k,add=0):
    m=np.zeros((H,W),np.uint8)
    for p in ps:
        for a,b in zip(p,p[1:]): cv2.line(m,a[:2],b[:2],255,max(2,int((a[2]+b[2])/2*k)+add))
    return m
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);h,s,v=cv2.split(hsv)
warm=(((h<38)|(h>135))&(s>70)&(v>50)).astype(np.uint8)*255
out=[]
for ps,n in((R,'r'),(L,'l')):
    g=np.full((H,W),cv2.GC_BGD,np.uint8);g[ln(ps,1.0,46)>0]=cv2.GC_PR_BGD;g[ln(ps,.8)>0]=cv2.GC_PR_FGD
    z=ln(ps,1.0,30)>0;g[z&(warm>0)]=cv2.GC_FGD;g[z&(v<38)&(ln(ps,.9)>0)]=cv2.GC_FGD
    g[ln(ps[:3],.35)>0]=cv2.GC_FGD
    if n=='l': g[out[0]>0]=cv2.GC_BGD
    cv2.grabCut(im,g,None,np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_MASK)
    m=((g==1)|(g==3)).astype(np.uint8)*255
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9)))
    k,lab,st,_=cv2.connectedComponentsWithStats(m)
    for i in range(1,k):
        if st[i,4]<2500:m[lab==i]=0
    out.append(m);cv2.imwrite(f'm_{n}.png',m)
v2=im.copy();v2[out[0]>0]=v2[out[0]>0]//2+np.array([0,0,127],np.uint8);v2[out[1]>0]=v2[out[1]>0]//2+np.array([0,127,0],np.uint8)
# background plate: borrow real ice from beside each axe
bg=im.copy().astype(np.float32);allm=cv2.dilate(cv2.bitwise_or(*out),np.ones((25,25)))
def patch(m,dx,dy):
    global bg
    M=np.float32([[1,0,-dx],[0,1,-dy]]);src=cv2.warpAffine(im,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    m=cv2.dilate(m,np.ones((25,25)))
    # match low-frequency colour through a blurred, hole-filled base
    w=(allm==0).astype(np.float32);b=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
    base=b(bg*w[...,None],60)/(b(w,60)[...,None]+1e-3);sl=b(src.astype(np.float32),60)
    fill=np.clip(src-sl+base,0,255);a=b(m.astype(np.float32)/255,6)[...,None];a=np.maximum(a,(cv2.dilate(m,np.ones((3,3)))>0)[...,None]*1.) ;a=b(a[...,0],4)[...,None]
    bg=bg*(1-a)+fill*a
patch(out[1],-235,0);patch(out[0],345,40)
bg=bg.astype(np.uint8);cv2.imwrite('bg.png',bg)
cv2.imwrite('chk.jpg',cv2.resize(np.hstack([v2,bg]),None,fx=.55,fy=.55))
