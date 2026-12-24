import '@fontsource-variable/hanken-grotesk/index.css'
import '@fontsource-variable/archivo/wdth.css'
import { StrictMode } from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import App from './App'
import './index.css'

// The build writes the page's words into the HTML (prerender.mjs), so they are there before this code runs.
const root = document.getElementById('root')!
const app = <StrictMode><App /></StrictMode>
if (root.childElementCount) hydrateRoot(root, app)
else createRoot(root).render(app)
