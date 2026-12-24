"""Adds the words and the soundtrack to the frames from film.py and writes the site's mp4 files.
  python site/film/cut.py [wide tall build] [--sheet out.png]       (needs numpy, scipy, Pillow, ffmpeg)
"""
import os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.signal import butter, fftconvolve, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__)); MEDIA = os.path.join(HERE, '..', 'src', 'assets')
FPS, SR = 24, 48000
SHOTS = {'wake': 3.2, 'camera': 2.6, 'pov': 5.0, 'arm': 2.6, 'hero': 4.2}      # keep in step with film.py
BUILD = 33.0
NAME = {'wide': 'launch', 'tall': 'launch-tall', 'build': 'build'}
START = dict(zip(SHOTS, np.cumsum([0, *SHOTS.values()])))
END = sum(SHOTS.values())
font = lambda px: ImageFont.truetype(os.path.join(HERE, 'HankenGrotesk-500.ttf'), round(px))
ease = lambda a, b, t: (lambda x: x*x*(3 - 2*x))(min(1, max(0, (t - a)/(b - a))))

# ---------------------------------------------------------------- picture
is_pov = lambda cut, f: cut != 'build' and START['pov'] - 1e-6 <= f/FPS < START['arm'] - 1e-6
still = lambda cut, f: os.path.join(HERE, '_frames', cut, f"{f:04d}.{'webp' if cut == 'build' else 'jpg'}")
PAPER = '#ffffff'      # --bg in index.css: the build film is cut out and laid on the page's colour
def write(im, xy, text, px, col, a):
    if a <= 0: return
    d = Image.new('L', im.size); ImageDraw.Draw(d).text(xy, text, 255, font(px), spacing=px*.08)
    im.paste(Image.new('RGB', im.size, col), mask=d.point(lambda v: round(v*a)))

def caption(im, text, t, t0, t1, col=(241, 241, 238), px=None):
    """Bottom left, clear of the glasses. Rises a little as it fades in."""
    w, h = im.size; px = px or (h*.085 if w > h else w*.115); k = ease(t0, t0 + .45, t); lines = text.count('\n') + 1
    write(im, (w*.045, h*(.93 if w > h else .86) - px*1.12*lines + (1 - k)*px*.22), text, px, col, k*(1 - ease(t1 - .25, t1, t)))

def hud(im, t):
    """The answer on the lens: light added to the view, with a soft glow, the way a reflected screen looks."""
    w, h = im.size; wide = w > h; u = h/720 if wide else w/576; x, y = (w*.53, h*.235) if wide else (w*.2, h*.27)
    ask, big, small = 'How far is the Moon?', '384,400 km', 'Its light takes 1.3 seconds.'
    a = ease(.7, .95, t)*(1 - ease(4.75, 5, t)); lay = Image.new('L', im.size); d = ImageDraw.Draw(lay)
    d.text((x, y), ask[:round(np.interp(t, (.8, 1.75), (0, len(ask))))], 165, font(23*u))
    if 1.8 < t < 2.45:
        for i in range(3): d.ellipse([x + i*15*u, y + 50*u, x + (i*15 + 7)*u, y + 57*u], fill=round(120 + 110*np.sin(t*11 - i)))
    k = ease(2.45, 2.8, t); d.text((x - 2*u, y + (34 + 8*(1 - k))*u), big, round(255*k), font(62*u)); d.text((x, y + 112*u), small, round(190*ease(2.9, 3.25, t)), font(23*u))
    if not a: return im
    g = np.asarray(lay, float) + .55*np.asarray(lay.filter(ImageFilter.GaussianBlur(9*u)), float)
    return Image.fromarray(np.clip(np.asarray(im, float) + g[..., None]*a*np.array((.84, .96, 1.)), 0, 255).astype('uint8'))

LAYERS = {}
def pov(cut, t):
    """Look up: the sky settles down into view behind the fixed, out-of-focus edge of the glasses."""
    if cut not in LAYERS:
        a, b = (Image.open(os.path.join(HERE, '_frames', cut, f'pov_{n}.png')) for n in ('front', 'sky')); b = b.convert('RGB'); u = b.height/1000
        s = np.asarray(b.filter(ImageFilter.GaussianBlur(.7*u)), float); g = np.asarray(b.filter(ImageFilter.GaussianBlur(16*u)), float)
        a = a.convert('RGBa').filter(ImageFilter.GaussianBlur(5*u)).convert('RGBA'); a.putalpha(a.getchannel('A').point(lambda v: round(255*ease(150, 245, v))))      # drop the faint clear-glass edges that would cut across the Moon
        LAYERS[cut] = a, Image.fromarray(np.clip(s + .2*g, 0, 255).astype('uint8'))
    front, sky = LAYERS[cut]; w, h = front.size; k = t/SHOTS['pov']; far = lambda e: (1 - min(1, k/e))**4
    f = 747 if w > h else 683; dx, dy = f*(.05*far(.4) + .014*k), f*(.15*far(.34) + .014*k)
    im = sky.transform((w, h), Image.AFFINE, (1, 0, (sky.width - w)/2 + dx, 0, 1, (sky.height - h)/2 + dy), Image.BICUBIC); im.paste(front, mask=front.getchannel('A')); return im

def frame(cut, f):
    t = f/FPS; path = still(cut, f)
    im = pov(cut, t - START['pov']) if is_pov(cut, f) else Image.open(path)
    if cut == 'build': return Image.alpha_composite(Image.new('RGBA', im.size, PAPER), im.convert('RGBA')).convert('RGB')
    im = im.convert('RGB')
    if cut == 'tall': im = im.resize((720, 1280), Image.LANCZOS)
    shot = [s for s in SHOTS if t >= START[s] - 1e-6][-1]; t -= START[shot]; d = SHOTS[shot]
    if shot == 'pov': im = hud(im, t)
    if shot == 'camera': caption(im, 'It sees.', t, .25, d)
    if shot == 'arm': caption(im, 'It speaks.', t, .25, d)
    if shot == 'hero': caption(im, 'Built,\nnot bought.', t, .7, 99, (17, 17, 19))
    k = {'wake': ease(0, .5, t), 'pov': ease(0, .35, t)*(1 - ease(d - .15, d, t)), 'hero': 1 - ease(d - .35, d, t)}.get(shot, 1)
    return Image.blend(Image.new('RGB', im.size, (3, 3, 4)), im, k)

# ---------------------------------------------------------------- sound
rng = np.random.default_rng(3)
def score(length, chords, hits, risers, ticks):
    n = int(length*SR); T = np.arange(n)/SR; dry, wet = np.zeros((2, n)), np.zeros((2, n))
    def put(buf, t, s, pan=0.):
        i = int(t*SR); s = s[:max(0, n - i)]
        buf[0, i:i + len(s)] += s*np.sqrt((1 - pan)/2); buf[1, i:i + len(s)] += s*np.sqrt((1 + pan)/2)
    def band(s, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=SR, output='sos'), s)
    for t0, t1, notes in chords:                       # slow pad: detuned partials that open up and close
        m = int((t1 - t0 + 1.2)*SR); q = np.arange(m)/SR; env = np.clip(q/.7, 0, 1)**1.5*np.clip((t1 - t0 + 1.2 - q)/1.2, 0, 1)
        for j, f in enumerate(notes):
            for side in (-1, 1):
                s = sum(np.sin(2*np.pi*f*h*(1 + side*.0016*(1 + j*.3))*q + rng.uniform(0, 6))/h**1.9 for h in range(1, 7)); put(wet, t0, s*env*.05/(1 + j*.18), side*.7)
        put(dry, t0, np.sin(2*np.pi*notes[0]/2*q)*env*.10)
    for t, g in hits:                                  # deep soft hit with a short click on top
        q = np.arange(int(1.8*SR))/SR; put(dry, t, g*.5*np.sin(2*np.pi*(44*q + 5*(1 - np.exp(-q*22))))*np.exp(-q*3.2)*np.clip(q*400, 0, 1)); put(wet, t, g*.16*band(rng.standard_normal(len(q)), 300, 2600)*np.exp(-q*28))
    for t, d, g in risers:                             # air that swells into a cut
        q = np.arange(int(d*SR))/SR; put(wet, t - d, g*.13*band(rng.standard_normal(len(q)), 500, 5200)*(q/d)**3)
    for t, f, g, pan in ticks:                         # small glassy notes and plastic clicks
        q = np.arange(int(.7*SR))/SR
        s = np.sin(2*np.pi*f*q)*np.exp(-q*9) + .3*np.sin(2*np.pi*f*2.76*q)*np.exp(-q*22) if f else band(rng.standard_normal(len(q)), 1400, 6000)*np.exp(-q*130)*1.6
        put(wet, t, g*.11*s*np.clip(q*900, 0, 1), pan); put(dry, t, g*.06*s, pan)
    q = np.arange(int(2.2*SR))/SR; ir = np.stack([sosfilt(butter(1, 5200, fs=SR, output='sos'), rng.standard_normal(len(q)))*np.exp(-q*2.9) for _ in 'LR']); ir /= np.sqrt((ir**2).sum(1, keepdims=True))
    mix = dry + wet*.8 + .75*np.stack([fftconvolve(wet[i], ir[i])[:n] for i in (0, 1)])
    mix *= np.clip(T/.05, 0, 1)*np.clip((length - T)/.45, 0, 1); return np.tanh(mix/np.abs(mix).max()*1.25)*.8

D2, A2, B2, G2 = 73.42, 110., 123.47, 98.
def launch_sound():
    c, p, a, h = (START[k] for k in ('camera', 'pov', 'arm', 'hero')); typed = [(p + .8 + i*.0475*2, 1760 + 90*(i % 3), .16, .3) for i in range(10)]
    return score(END, [(0, c, (D2, D2*2, D2*3)), (c, p, (B2, B2*1.5, D2*4)), (p, a, (G2, D2*2, B2*2, D2*4)), (a, h, (A2, A2*1.5, 277.18)), (h, END, (D2, D2*2, 185., 220., 329.63))],
        [(c, .8), (p, .6), (a, .8), (h, 1.)], [(c, 1.1, .7), (p, .7, .5), (a, .8, .6), (h, 1.3, 1.)], typed + [(p + 2.45, 1174.66, .8, .4), (p + 2.57, 1760., .7, .4), (p + 2.95, 1479.98, .4, .4), (c + .55, 0, .8, .3), (a + .45, 880., .5, -.6), (a + .62, 1174.66, .5, -.6)])
def build_sound():
    """A click when each part lands (start + travel time from MOVES in film.py), louder for the printed shells."""
    small = [1.75, 2.85, 3.95, 5.05] + [9 + i*.75 + 1.15 for i in range(5)] + [15.7 + i*.8 + 1.15 for i in range(3)] + [19.1 + i*.65 + 1.15 for i in range(5)] + [28.15, 28.85]
    clicks = [(t, 0, .7, .5*(-1)**i) for i, t in enumerate(small)] + [(t, 0, 1.3, p) for t, p in ((7.45, 0), (19.25, .5), (25.65, -.6), (25.7, .6), (29.65, .4), (30.25, -.4), (30.3, .4))]
    pad = [(0, 7.4, (D2, D2*2, D2*3)), (7.4, 14, (B2, B2*1.5, D2*4)), (14, 23.5, (G2, D2*2, B2*2)), (23.5, 30.3, (A2, A2*1.5, 277.18)), (30.3, BUILD, (D2, D2*2, 185., 220., 329.63))]
    return score(BUILD, pad, [(7.45, .5), (25.7, .6), (30.3, 1.)], [(30.3, 1.4, .7)], clicks)

if __name__ == '__main__':
    args = sys.argv[1:]; sheet = args[args.index('--sheet') + 1] if '--sheet' in args else None
    for cut in [a for a in args if a in NAME] or NAME:
        total = round((BUILD if cut == 'build' else END)*FPS); missing = [f for f in range(total) if not is_pov(cut, f) and not os.path.exists(still(cut, f))]
        if missing and not sheet: sys.exit(f'{cut}: {len(missing)} of {total} frames are not rendered yet, first {missing[0]}')
        if sheet:
            have = [f for f in range(total) if f not in missing]; ims = [frame(cut, f) for f in have[::max(1, len(have)//12)][:12]]
            w, h = (480, round(480*ims[0].height/ims[0].width)); s = Image.new('RGB', (w*4, h*3))
            for i, im in enumerate(ims): s.paste(im.resize((w, h)), (i % 4*w, i//4*h))
            s.save(sheet); continue
        snd = build_sound() if cut == 'build' else launch_sound(); wav = os.path.join(HERE, '_frames', cut + '.wav')
        with wave.open(wav, 'wb') as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((snd.T*32767).astype('<i2').tobytes())
        size = frame(cut, 0).size
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}', '-r', str(FPS), '-i', '-', '-i', wav,
            '-vf', ('' if cut == 'build' else 'noise=alls=3:allf=t,') + 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21' if cut == 'build' else '19', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', os.path.join(MEDIA, NAME[cut] + '.mp4')], stdin=subprocess.PIPE)
        for f in range(total): ff.stdin.write(frame(cut, f).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit('ffmpeg failed')
        print(NAME[cut] + '.mp4', total, 'frames')
