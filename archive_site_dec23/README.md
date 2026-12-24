# EDITH landing page

`npm install`, then `npm run dev`. Production build: `npm run build`.

Product renders and `public/models/edith.glb` come from `model3d/EDITH_final.blend`.

## Films
The three videos in `public/media/` come from `blender/EDITH_final.blend`. Run these from the project folder:

```
blender -b blender/EDITH_final.blend -P site/film/film.py -- wide 0 9999 1    # also: tall, reel
python site/film/cut.py                                                       # words, sound, mp4 files
```

Changing only the words or the sound needs just the second command, as long as `site/film/_frames/` is still there.
