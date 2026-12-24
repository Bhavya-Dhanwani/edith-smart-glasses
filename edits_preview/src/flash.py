import cv2,numpy as np,sys
for p in sys.argv[1:]:
    c=cv2.VideoCapture(p); L=[]
    while True:
        ok,i=c.read()
        if not ok: break
        L.append(cv2.resize(i,(48,20),interpolation=cv2.INTER_AREA).mean()/255)
    L=np.array(L+L[:24]); big=[]; a=L[0]; d=0
    for i,v in enumerate(L):
        if abs(v-a)>=.1 and np.sign(v-a)!=d: d=np.sign(v-a); big.append(i); a=v
        elif d and (v-a)*d>0: a=v
    print(p.split('/')[-1],'most flashes in a second (limit 3):',max(sum(s<=b<s+24 for b in big) for s in range(len(L)))/2)
