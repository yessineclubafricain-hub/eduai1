import { useEffect, useState } from 'react'
import { useSearchParams, useNavigate, Link } from 'react-router-dom'
import { CheckCircle, XCircle, Loader2, BookOpen, ArrowRight } from 'lucide-react'
import api from '../api/client'

export default function VerifyEmailPage() {
  const [params] = useSearchParams()
  const navigate  = useNavigate()
  const token     = params.get('token')

  const [status, setStatus]   = useState('loading') // loading | success | error
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!token) {
      setStatus('error')
      setMessage('No verification token found in the link.')
      return
    }

    api.post('/auth/verify-email', { token })
      .then(res => {
        setStatus('success')
        setMessage(res.data.message)
      })
      .catch(err => {
        setStatus('error')
        setMessage(err.response?.data?.detail || 'Verification failed. The link may be expired or already used.')
      })
  }, [token])

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: 'var(--bg)' }}>
      <div className="card p-8 max-w-md w-full text-center">
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <BookOpen size={16} className="text-white" />
          </div>
          <span className="font-bold text-white">EduAI</span>
        </div>

        {status === 'loading' && (
          <>
            <Loader2 size={40} className="text-brand-400 mx-auto mb-4 animate-spin" />
            <h2 className="text-lg font-bold text-white mb-1">Verifying your email...</h2>
            <p className="text-gray-500 text-sm">This will only take a moment</p>
          </>
        )}

        {status === 'success' && (
          <>
            <div className="w-16 h-16 rounded-2xl bg-green-500/15 border border-green-500/25 flex items-center justify-center mx-auto mb-5">
              <CheckCircle size={28} className="text-green-400" />
            </div>
            <h2 className="text-xl font-bold text-white mb-2">Email Verified!</h2>
            <p className="text-gray-400 text-sm mb-6">{message}</p>
            <button onClick={() => navigate('/login')} className="btn-primary w-full flex items-center justify-center gap-2">
              Continue to login <ArrowRight size={16} />
            </button>
          </>
        )}

        {status === 'error' && (
          <>
            <div className="w-16 h-16 rounded-2xl bg-red-500/15 border border-red-500/25 flex items-center justify-center mx-auto mb-5">
              <XCircle size={28} className="text-red-400" />
            </div>
            <h2 className="text-xl font-bold text-white mb-2">Verification Failed</h2>
            <p className="text-gray-400 text-sm mb-6">{message}</p>
            <Link to="/login" className="btn-secondary w-full inline-block">Back to login</Link>
          </>
        )}
      </div>
    </div>
  )
}