"""Song files for the website: each film's exact loop, plus 0.25 s of itself at both ends so the loop point never touches the encoder's edges."""
import wave,numpy as np,subprocess
for n,o in {'holo':'hologram','edith':'edith','build':'build','suit':'suit'}.items():
    w=wave.open(f'D:/work/clg/edith_tmp/a_{n}.wav'); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2); p=sr//4
    f=f'D:/work/clg/edith/site/src/assets/song-{o}.m4a'
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(sr),'-ac','2','-i','-','-c:a','aac','-b:a','256k','-cutoff','20000','-movflags','+faststart',f],input=np.concatenate([x[-p:],x,x[:p]]).tobytes(),check=True)
    y=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','s16le','-'],capture_output=True).stdout,'<i2').reshape(-1,2).astype(float)
    m=sr*8; a=x[:m,0].astype(float); b=y[p:p+m,0]; c=np.fft.irfft(np.fft.rfft(b,2*m)*np.conj(np.fft.rfft(a,2*m))); k=int(c.argmax()); k=k-2*m if k>m else k
    L=len(x); j=np.r_[y[p+L-2400:p+L,0],y[p:p+2400,0]]; d=np.abs(np.diff(j)); print(o,f'{L/sr:.3f}s shift {k} samples, loop jump {d[2399]:.0f} vs typical {np.percentile(d,95):.0f}')
