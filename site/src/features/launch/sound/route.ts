/** The same files are served from two places. Some internet providers freeze single connections to one or the other, so when a file stops arriving, ask the other place. */
const OTHER = 'https://edith-site-phi.vercel.app'
let host = ''
export const via = (path: string) => host + path
const twoRoutes = () => location.hostname === 'edith.bhavyadhanwani.dev'
export const switchRoute = () => { if (twoRoutes()) host = host ? '' : OTHER }
/** Ask both places for the start of this file, and from now on use whichever delivers it first. */
export async function race(path: string) {
  if (!twoRoutes()) return
  const stop = new AbortController(); const late = setTimeout(() => stop.abort(), 6000)
  const run = async (from: string) => {
    const reader = (await fetch(from + path, { cache: 'no-store', signal: stop.signal })).body!.getReader()
    for (let got = 0; got < 2e5;) { const { done, value } = await reader.read(); if (done) break; got += value.length }
    return from
  }
  try { host = await Promise.any([run(''), run(OTHER)]) } catch { switchRoute() }
  clearTimeout(late); stop.abort()
}
