# EDITH landing page

`npm install`, then `npm run dev`. Production build: `npm run build`.

The build also writes the page's words into `dist/index.html` (`prerender.mjs`), so search engines and link previews can read them.

Live at https://edith.bhavyadhanwani.dev. That address is written in `index.html`, `public/robots.txt` and `public/sitemap.xml`; change it in all three if the site moves.

## 3D glasses
The glasses on the page are drawn live from `src/assets/edith.glb`. After changing the Blender model, make that file again from the project folder. `film/export.py` lists the exact commands at the top.

Camera positions per chapter are in `src/features/launch/scene/shots.ts`. Part names, their notes and the order they go together are in `parts.ts` beside it.

## Launch film
Run from the project folder:

```
blender -b blender/EDITH_final.blend -P site/film/film.py -- wide 0 9999 1   # also: tall, stills
python site/film/cut.py wide                                                # words, sound, mp4. Also: tall
```

Changing only the words or the sound needs just the second command, as long as `site/film/_frames/` is still there.

## Music

One soundtrack runs down the whole page (`src/features/launch/sound/Soundtrack.ts`). The nearest film's song plays, muffled between films and open on them. Songs change on the beat, and the films are silent and follow the music's clock. The beat maths is in `mix.ts`; check it with `node mix.check.ts`. Each `song-*.m4a` is its film's exact loop with 0.25 s of itself at both ends.
