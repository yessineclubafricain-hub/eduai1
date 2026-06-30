import { useState } from 'react'
import { useSearchParams, useNavigate, Link } from 'react-router-dom'
import { Lock, BookOpen, Loader2, CheckCircle, XCircle, ArrowRight } from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api/client'

export default function ResetPasswordPage() {
  const [params]  = useSearchParams()
  const navigate  = useNavigate()
  const token     = params.get('token')

  const [password, setPassword]   = useState('')
  const [confirm, setConfirm]     = useState('')
  const [loading, setLoading]     = useState(false)
  const [done, setDone]           = useState(false)

  if (!token) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6" style={{ background: 'var(--bg)' }}>
        <div className="card p-8 max-w-md w-full text-center">
          <XCircle size={40} className="text-red-400 mx-auto mb-4" />
          <h2 className="text-lg font-bold text-white mb-2">Invalid link</h2>
          <p className="text-gray-500 text-sm mb-6">No reset token found. Please request a new password reset link.</p>
          <Link to="/forgot-password" className="btn-primary w-full inline-block">Request new link</Link>
        </div>
      </div>
    )
  }

  const submit = async (e) => {
    e.preventDefault()
    if (password !== confirm) {
      toast.error('Passwords do not match')
      return
    }
    setLoading(true)
    try {
      await api.post('/auth/reset-password', { token, new_password: password })
      setDone(true)
      setTimeout(() => navigate('/login'), 2500)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to reset password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: 'var(--bg)' }}>
      <div className="card p-8 max-w-md w-full">
        <div className="flex items-center justify-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <BookOpen size={16} className="text-white" />
          </div>
          <span className="font-bold text-white">EduAI</span>
        </div>

        {!done ? (
          <>
            <h2 className="text-xl font-bold text-white mb-1 text-center">Reset your password</h2>
            <p className="text-gray-500 text-sm mb-6 text-center">Choose a new password for your account</p>

            <form onSubmit={submit} className="space-y-4">
              <div className="relative">
                <Lock size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
                <input className="input pl-10" type="password" placeholder="New password"
                  value={password} onChange={e => setPassword(e.target.value)} minLength={6} required />
              </div>
              <div className="relative">
                <Lock size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
                <input className="input pl-10" type="password" placeholder="Confirm new password"
                  value={confirm} onChange={e => setConfirm(e.target.value)} minLength={6} required />
              </div>
              <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
                {loading ? <Loader2 size={16} className="animate-spin" /> : 'Reset password'}
              </button>
            </form>
          </>
        ) : (
          <div className="text-center">
            <div className="w-16 h-16 rounded-2xl bg-green-500/15 border border-green-500/25 flex items-center justify-center mx-auto mb-5">
              <CheckCircle size={28} className="text-green-400" />
            </div>
            <h2 className="text-lg font-bold text-white mb-2">Password reset!</h2>
            <p className="text-gray-400 text-sm mb-4">Redirecting you to login...</p>
            <Link to="/login" className="text-brand-400 text-sm font-medium flex items-center justify-center gap-1">
              Go now <ArrowRight size={14} />
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}