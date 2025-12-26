import { Routes, Route } from 'react-router-dom'
import LandingPage from './pages/LandingPage'
import InboxPage from './pages/InboxPage'
import AuthCallbackPage from './pages/AuthCallbackPage'

function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/inbox" element={<InboxPage />} />
      <Route path="/auth/callback" element={<AuthCallbackPage />} />
    </Routes>
  )
}

export default App
