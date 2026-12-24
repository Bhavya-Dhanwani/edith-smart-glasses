// Puts the page's words into dist/index.html, for search engines and link previews that don't run JavaScript.
import assert from 'node:assert'
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { html } from './node_modules/.prerender/prerender.js'

const slot = '<div id="root"></div>'
const page = readFileSync('dist/index.html', 'utf8')
assert(page.includes(slot), 'index.html has no empty root')
assert(html.includes('<h1'), 'the page came out without a heading')
for (const [, file] of html.matchAll(/(?:src|poster)="(\/[^"]+)"/g)) assert(existsSync('dist' + file), `${file} is missing from the build`)
// The 3D code and model are otherwise only found after the main script has run. Fetch them at once.
const find = (test) => { const f = readdirSync('dist/assets').filter((n) => test.test(n)); assert(f.length === 1, `expected one file for ${test}`); return `/assets/${f[0]}` }
const early = `<link rel="modulepreload" crossorigin href="${find(/^GlassesScene-.*\.js$/)}">
    <link rel="preload" as="fetch" crossorigin href="${find(/^edith-.*\.glb$/)}">
  </head>`
writeFileSync('dist/index.html', page.replace('</head>', () => early).replace(slot, () => `<div id="root">${html}</div>`))
