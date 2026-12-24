/** The same files are served from two places. Some internet providers freeze single connections to one or the other, so when a file stops arriving, ask the other place. */
const OTHER = 'https://edith-site-phi.vercel.app'
let host = ''
export const via = (path: string) => host + path
export const switchRoute = () => { if (location.hostname === 'edith.bhavyadhanwani.dev') host = host ? '' : OTHER }
