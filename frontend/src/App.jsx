import { Routes, Route, useLocation } from 'react-router-dom'
import { useEffect } from 'react'
import Layout from './components/Layout.jsx'
import Home from './pages/Home.jsx'
import Ask from './pages/Ask.jsx'
import Laws from './pages/Laws.jsx'
import Documents from './pages/Documents.jsx'
import Predictor from './pages/Predictor.jsx'
import About from './pages/About.jsx'

function ScrollTop() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return null
}

export default function App() {
  return (
    <Layout>
      <ScrollTop />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/ask" element={<Ask />} />
        <Route path="/laws" element={<Laws />} />
        <Route path="/documents" element={<Documents />} />
        <Route path="/insight" element={<Predictor />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<Home />} />
      </Routes>
    </Layout>
  )
}
