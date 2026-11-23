import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.tsx'
import { Board } from './Board.tsx'
import './index.css'

// ?shot=board 는 제안서에 넣는 그림용 화면이다. 그 밖에는 눌러 보는 시제품을 띄운다.
const query = new URLSearchParams(window.location.search)
const board = query.get('shot') === 'board'

createRoot(document.getElementById('root')!).render(<StrictMode>{board ? <Board rows={query.get('rows')} /> : <App />}</StrictMode>)
