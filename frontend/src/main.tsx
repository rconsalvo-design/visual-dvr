import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { polyfill } from 'mobile-drag-drop'
import 'mobile-drag-drop/default.css'
import './index.css'
import App from './App.tsx'

// Enable drag & drop on touch devices (iPad/Tablet)
polyfill({
  holdToDrag: 500, // Hold 500ms to start drag on touch
  dragImageTranslateOverride: (el, { offsetX, offsetY }) => {
    // Keep drag image centered under finger
    el.style.transform = `translate(${offsetX}px, ${offsetY}px)`
  }
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
