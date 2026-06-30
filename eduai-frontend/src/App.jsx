import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'react-hot-toast'
import { useAuthStore } from './store/auth'

import AuthPage           from './pages/AuthPage'
import Dashboard          from './pages/Dashboard'
import CoursePage         from './pages/CoursePage'
import QuizPage           from './pages/QuizPage'
import ResultsPage        from './pages/ResultsPage'
import VerifyEmailPage    from './pages/VerifyEmailPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import ResetPasswordPage  from './pages/ResetPasswordPage'
import ProfilePage        from './pages/ProfilePage'
import AnalyticsPage      from './pages/AnalyticsPage'
import OAuthCallbackPage  from './pages/OAuthCallbackPage'
import ChatPage           from './pages/ChatPage'
import FlashcardsPage     from './pages/FlashcardsPage'

const qc = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } }
})

function PrivateRoute({ children }) {
  const { token } = useAuthStore()
  return token ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Toaster
          position="top-right"
          toastOptions={{
            style: { background: '#181C28', color: '#E8ECF4', border: '1px solid #232840' },
            success: { iconTheme: { primary: '#34D399', secondary: '#181C28' } },
            error:   { iconTheme: { primary: '#F87171', secondary: '#181C28' } },
          }}
        />
        <Routes>
          <Route path="/login"           element={<AuthPage />} />
          <Route path="/verify-email"    element={<VerifyEmailPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password"  element={<ResetPasswordPage />} />
          <Route path="/dashboard"       element={<PrivateRoute><Dashboard /></PrivateRoute>} />
          <Route path="/courses/:id"     element={<PrivateRoute><CoursePage /></PrivateRoute>} />
          <Route path="/quiz/:id"        element={<PrivateRoute><QuizPage /></PrivateRoute>} />
          <Route path="/results"         element={<PrivateRoute><ResultsPage /></PrivateRoute>} />
          <Route path="/profile"         element={<PrivateRoute><ProfilePage /></PrivateRoute>} />
          <Route path="/analytics"       element={<PrivateRoute><AnalyticsPage /></PrivateRoute>} />
          <Route path="/oauth/callback"   element={<OAuthCallbackPage />} />
          <Route path="/courses/:id/chat"       element={<PrivateRoute><ChatPage /></PrivateRoute>} />
          <Route path="/courses/:id/flashcards" element={<PrivateRoute><FlashcardsPage /></PrivateRoute>} />
          <Route path="*"                element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}