exec(open('bb.py').read().split('# local tempo')[0])
from scipy.ndimage import gaussian_filter1d
O=gaussian_filter1d(o,2); O/=O[1200:].std(); O=np.minimum(O,6)
def track(t0,t1,T=.66,a=250):
    i0,i1=int(t0*200),int(t1*200); s=O[i0:i1]; n=len(s); C=s.copy(); B=-np.ones(n,int); P=T*200
    for i in range(n):
        lo,hi=max(0,int(i-1.25*P)),int(i-.8*P)
        if hi>lo:
            j=np.arange(lo,hi); v=C[j]-a*np.log((i-j)/P)**2; k=v.argmax()
            if v[k]>0: C[i]=s[i]+v[k]; B[i]=j[k]
    i=n-int(P)+C[-int(P):].argmax(); b=[]
    while i>=0: b.append(i); i=B[i]
    return np.array(b[::-1])/200+t0
if __name__=='__main__':
    b=track(0,90); d=np.diff(b); print(len(b)); print(' '.join(f'{t:.2f}' for t in b)); print('gaps',' '.join(f'{x*1000:.0f}' for x in d))
    # which beats carry kick / snare, and how each bar resembles the opening riff
    K=env(40,120); S=env(1800,6000); g=lambda E,t:E[max(0,int(t*200)-6):int(t*200)+7].max()
    print('kick ',' '.join(f'{g(K,t):.1f}' for t in b)); print('snare',' '.join(f'{g(S,t):.1f}' for t in b))
    N=4096; f=np.fft.rfftfreq(N,1/sr); pc=np.round(12*np.log2(np.maximum(f,1)/440)).astype(int)%12; m=(f>80)&(f<1200)
    def ch(t0,t1):
        v=np.zeros(12)
        for i in range(int(t0*sr),int(t1*sr)-N,N//2): X=np.abs(np.fft.rfft(x[i:i+N]*np.hanning(N))); np.add.at(v,pc[m],X[m])
        return v/np.linalg.norm(v)
    s0=int(np.argmin(abs(b-5.9))); print('riff starts at beat',s0,b[s0])
    bars=[np.concatenate([ch(b[i+q],b[i+q+1]) for q in range(4)]) for i in range(s0,len(b)-4,4)]; R=np.mean(bars[:4],0)
    print('bar:time like riff',' '.join(f'{k}:{b[s0+4*k]:.1f}:{v@R/np.linalg.norm(v)/np.linalg.norm(R):.2f}' for k,v in enumerate(bars)))
