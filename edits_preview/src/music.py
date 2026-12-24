"""Cuts one licensed track to one edit: its drop lands on the edit's drop, and the bar after the end rings out under the start so the loop has no gap."""
import subprocess,sys,wave,re; from edit import *; from scipy.signal import resample
SR=48000
#        file        bpm      first beat  beat number of the drop
SONG={'build':('loser',166.010,.360,29),'holo':('starboy',93.0,.528,236),'edith':('sunflower',90.015,.045,106),'suit':('black',None,None,None)}
name=sys.argv[1]; f,bpm,p0,kd=SONG[name]; e=EDL(name); n=e.n*SR//24; r=1 if bpm is None else (e.units/12*60/bpm)/(e.n/24)      # r: under 0.2%, so the loop is a whole number of beats and a whole number of frames
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'mu/dl/{f}.mp3','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'<f4').reshape(-1,2)
t0=float(open('sheets/suit.beats').readline()) if bpm is None else p0+(kd-e.dropu/12)*60/bpm; pad=.25; tail=e.beat/24; L=pad+n/SR+tail+pad
seg=x[int(round((t0-pad*r)*SR)):][:int(round(L*r*SR))]; seg=resample(seg,int(round(L*SR)),axis=0); a=int(pad*SR); m=int(tail*SR)
out=seg[a:a+n].copy(); ring=seg[a+n:a+n+m]*(np.linspace(1,0,m)**2)[:,None]; out[:m]+=ring
k=int(.012*SR); out[-k:]=out[-k:]*np.linspace(1,1,k)[:,None]+seg[a-k:a]*np.linspace(0,1,k)[:,None]
def lufs(y):
    w=wave.open(f'D:/work/clg/edith_tmp/a_{name}.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes()); w.close()
    s=subprocess.run(['ffmpeg','-hide_banner','-i',f'D:/work/clg/edith_tmp/a_{name}.wav','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',s)[-1])
out*=.5/np.abs(out).max(); g=10**((-14-lufs(out))/20); g=min(g,.84/np.abs(out).max()); l=lufs(out*g); out*=g
# lines spoken in the user's Starboy file, laid over the quiet intro: (from, to) there -> start here
from scipy.signal import butter,sosfiltfilt
for A,B_,at in {'suit':[(1.42,2.22,2.10),(9.12,10.06,4.22)]}.get(name,[]):
    v=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','mu/dl/starboy.mp3','-t','12','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'<f4').reshape(-1,2).mean(1)
    v=sosfiltfilt(butter(3,80,'high',fs=SR,output='sos'),v)[int(A*SR):int(B_*SR)].copy(); q=int(.04*SR); v[:q]*=np.linspace(0,1,q); v[-3*q:]*=np.linspace(1,0,3*q)
    v*=.6/np.abs(v).max(); i=int(at*SR); out[i:i+len(v)]+=v[:,None]; print('line at',at,'to',round(at+len(v)/SR,2),'peak',round(float(np.abs(out[i:i+len(v)]).max()),2))
lufs(out)
mono=out.mean(1); d=np.abs(np.diff(np.r_[mono[-2400:],mono[:2400]])); db=lambda s:20*np.log10(np.sqrt((s**2).mean())+1e-9); D=e.drop*2000; B=int(e.beat*2000)
print(name,f,f'{e.n} frames {n/SR:.2f}s, speed x{r:.4f}, from {t0:.2f}s | {l:.1f} LUFS | join jump {d[2399]:.3f} vs typical {np.percentile(d,95):.3f} | level last/first beat {db(mono[-B:]):.1f}/{db(mono[:B]):.1f} | before/after drop {db(mono[D-B:D]):.1f}/{db(mono[D:D+B]):.1f}')
