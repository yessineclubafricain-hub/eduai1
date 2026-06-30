import { useEffect } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuthStore } from '../store/auth'

/**
 * Google redirects to /oauth/callback?token=xxx after login.
 * This page reads the token, stores it, then navigates to /dashboard.
 */
export default function OAuthCallbackPage() {
  const [params] = useSearchParams()
  const navigate  = useNavigate()
  const { setToken } = useAuthStore()

  useEffect(() => {
    const token = params.get('token')
    const error = params.get('error')

    if (error) {
      const messages = {
        no_code:               'Google login was cancelled.',
        token_exchange_failed: 'Failed to connect with Google. Try again.',
        user_info_failed:      'Could not fetch your Google profile.',
        no_email:              'Your Google account has no email address.',
      }
      toast.error(messages[error] || 'Google login failed.')
      navigate('/login')
      return
    }

    if (token) {
      setToken(token)
      toast.success('Signed in with Google!')
      navigate('/dashboard')
    } else {
      toast.error('No token received.')
      navigate('/login')
    }
  }, [])

  return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: 'var(--bg)' }}>
      <div className="text-center">
        <Loader2 size={32} className="text-brand-400 animate-spin mx-auto mb-3" />
        <p className="text-gray-400 text-sm">Signing you in with Google...</p>
      </div>
    </div>
  )
}