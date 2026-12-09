import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import Layout from './components/Layout'
import './index.css'
import Audit from './pages/Audit'
import Deviations from './pages/Deviations'
import NewDeviation from './pages/NewDeviation'
import Results from './pages/Results'
import Review from './pages/Review'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Navigate to="/deviations" replace />} />
          <Route path="deviations" element={<Deviations />} />
          <Route path="deviations/:id" element={<Review />} />
          <Route path="new" element={<NewDeviation />} />
          <Route path="audit" element={<Audit />} />
          <Route path="results" element={<Results />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
