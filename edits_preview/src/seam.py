import cv2,sys,numpy as np
for p in sys.argv[1:]:
    c=cv2.VideoCapture(p); F=[]
    while True:
        ok,i=c.read()
        if not ok: break
        F.append(cv2.resize(i,(480,200),interpolation=cv2.INTER_AREA).astype('float32'))
    d=[np.abs(F[(i+1)%len(F)]-F[i%len(F)]).mean() for i in range(len(F)-6,len(F)+5)]
    print(p.split('/')[-1],len(F),'frame-to-frame change around the join (join in the middle):',np.round(d,2)); assert d[5]<=max(d[0:5]+d[6:])*1.5
