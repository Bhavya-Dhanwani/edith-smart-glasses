// Puts the page's words into dist/index.html, for search engines and link previews that don't run JavaScript.
import assert from 'node:assert'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { html } from './node_modules/.prerender/prerender.js'

const slot = '<div id="root"></div>'
const page = readFileSync('dist/index.html', 'utf8')
assert(page.includes(slot), 'index.html has no empty root')
assert(html.includes('<h1'), 'the page came out without a heading')
for (const [, file] of html.matchAll(/(?:src|poster)="(\/[^"]+)"/g)) assert(existsSync('dist' + file), `${file} is missing from the build`)
writeFileSync('dist/index.html', page.replace(slot, () => `<div id="root">${html}</div>`))
