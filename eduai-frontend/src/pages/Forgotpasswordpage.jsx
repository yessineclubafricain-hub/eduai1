import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Mail, ArrowLeft, Loader2, BookOpen, CheckCircle } from 'lucide-react'
import api from '../api/client'

export default function ForgotPasswordPage() {
  const [email, setEmail]     = useState('')
  const [loading, setLoading] = useState(false)
  const [sent, setSent]       = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      await api.post('/auth/forgot-password', { email })
      setSent(true)
    } catch {
      setSent(true) // always show success — don't leak whether email exists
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

        {!sent ? (
          <>
            <h2 className="text-xl font-bold text-white mb-1 text-center">Forgot your password?</h2>
            <p className="text-gray-500 text-sm mb-6 text-center">Enter your email and we'll send you a reset link</p>

            <form onSubmit={submit} className="space-y-4">
              <div className="relative">
                <Mail size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
                <input className="input pl-10" type="email" placeholder="Email address"
                  value={email} onChange={e => setEmail(e.target.value)} required />
              </div>
              <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
                {loading ? <Loader2 size={16} className="animate-spin" /> : 'Send reset link'}
              </button>
            </form>
          </>
        ) : (
          <div className="text-center">
            <div className="w-16 h-16 rounded-2xl bg-green-500/15 border border-green-500/25 flex items-center justify-center mx-auto mb-5">
              <CheckCircle size={28} className="text-green-400" />
            </div>
            <h2 className="text-lg font-bold text-white mb-2">Check your inbox</h2>
            <p className="text-gray-400 text-sm">If an account exists with <strong className="text-white">{email}</strong>, you'll receive a password reset link shortly.</p>
          </div>
        )}

        <Link to="/login" className="flex items-center justify-center gap-1.5 text-sm text-gray-500 hover:text-white transition-colors mt-6">
          <ArrowLeft size={14} /> Back to login
        </Link>
      </div>
    </div>
  )
}