import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { BookOpen, Mail, Lock, User, ArrowRight, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { authApi } from '../api/client'
import api from '../api/client'
import { useAuthStore } from '../store/auth'

export default function AuthPage() {
  const [mode, setMode]       = useState('login') // 'login' | 'register'
  const [loading, setLoading] = useState(false)
  const [form, setForm]       = useState({ full_name: '', email: '', password: '' })
  const [unverified, setUnverified] = useState(false)
  const navigate    = useNavigate()
  const { setToken } = useAuthStore()

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const submit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setUnverified(false)
    try {
      if (mode === 'register') {
        await authApi.register(form)
        toast.success('Account created! Check your email to verify it.')
        setMode('login')
      } else {
        const res = await authApi.login({ email: form.email, password: form.password })
        setToken(res.data.access_token)
        toast.success('Welcome back!')
        navigate('/dashboard')
      }
    } catch (err) {
      const status = err.response?.status
      const detail = err.response?.data?.detail || 'Something went wrong'
      if (status === 403) {
        setUnverified(true)
      }
      toast.error(detail)
    } finally {
      setLoading(false)
    }
  }

  const resendVerification = async () => {
    try {
      await api.post('/auth/resend-verification', { email: form.email })
      toast.success('Verification email sent! Check your inbox.')
    } catch {
      toast.error('Failed to resend. Try again later.')
    }
  }

  return (
    <div className="min-h-screen flex">
      {/* Left panel */}
      <div className="hidden lg:flex flex-col justify-between w-1/2 p-12" style={{ background: 'linear-gradient(135deg, #1a1f35 0%, #0B0D13 100%)' }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center">
            <BookOpen size={18} className="text-white" />
          </div>
          <span className="text-xl font-bold text-white">EduAI</span>
        </div>

        <div>
          <div className="inline-flex items-center gap-2 text-xs font-mono text-brand-400 bg-brand-950/50 border border-brand-800 px-3 py-1.5 rounded-full mb-6">
            AI-Powered Learning
          </div>
          <h1 className="text-4xl font-bold text-white leading-tight mb-4">
            Learn faster.<br/>
            <span className="text-brand-400">Score higher.</span>
          </h1>
          <p className="text-gray-400 text-lg leading-relaxed">
            Upload your course, get an instant summary, practise with AI-generated QCMs, and receive personalised feedback on every answer.
          </p>
        </div>

        <p className="text-xs text-gray-600">Built for Tunisian university students · 2025</p>
      </div>

      {/* Right panel — form */}
      <div className="flex-1 flex items-center justify-center p-8" style={{ background: 'var(--bg)' }}>
        <div className="w-full max-w-md">
          <div className="lg:hidden flex items-center gap-2 mb-8">
            <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
              <BookOpen size={16} className="text-white" />
            </div>
            <span className="text-lg font-bold">EduAI</span>
          </div>

          <h2 className="text-2xl font-bold text-white mb-1">
            {mode === 'login' ? 'Sign in to your account' : 'Create your account'}
          </h2>
          <p className="text-gray-500 mb-8 text-sm">
            {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
            <button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setUnverified(false) }} className="text-brand-400 hover:text-brand-300 font-medium transition-colors">
              {mode === 'login' ? 'Sign up' : 'Sign in'}
            </button>
          </p>

          {unverified && (
            <div className="mb-5 p-4 rounded-xl bg-yellow-400/10 border border-yellow-400/25">
              <p className="text-sm text-yellow-400 mb-2">Your email isn't verified yet.</p>
              <button onClick={resendVerification} className="text-xs font-semibold text-yellow-300 hover:text-yellow-200 underline">
                Resend verification email
              </button>
            </div>
          )}

          <form onSubmit={submit} className="space-y-4">
            {mode === 'register' && (
              <div className="relative">
                <User size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
                <input className="input pl-10" placeholder="Full name" value={form.full_name} onChange={e => set('full_name', e.target.value)} required />
              </div>
            )}
            <div className="relative">
              <Mail size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
              <input className="input pl-10" type="email" placeholder="Email address" value={form.email} onChange={e => set('email', e.target.value)} required />
            </div>
            <div className="relative">
              <Lock size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500" />
              <input className="input pl-10" type="password" placeholder="Password" value={form.password} onChange={e => set('password', e.target.value)} required />
            </div>

            {mode === 'login' && (
              <div className="text-right">
                <Link to="/forgot-password" className="text-xs text-gray-500 hover:text-brand-400 transition-colors">
                  Forgot password?
                </Link>
              </div>
            )}

            <button type="submit" disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2 mt-2">
              {loading ? <Loader2 size={16} className="animate-spin" /> : <ArrowRight size={16} />}
              {mode === 'login' ? 'Sign in' : 'Create account'}
            </button>
          </form>

          <div className="flex items-center gap-3 my-5">
            <div className="flex-1 h-px" style={{ background: 'var(--border)' }} />
            <span className="text-xs text-gray-600">or continue with</span>
            <div className="flex-1 h-px" style={{ background: 'var(--border)' }} />
          </div>

          <a href="http://localhost:8000/api/auth/google"
            className="flex items-center justify-center gap-3 w-full py-2.5 rounded-xl border text-sm font-medium text-gray-300 hover:text-white hover:border-gray-500 transition-all"
            style={{ background: 'var(--card)', borderColor: 'var(--border)' }}>
            <svg width="18" height="18" viewBox="0 0 48 48">
              <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
              <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
              <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
              <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
            </svg>
            Continue with Google
          </a>
        </div>
      </div>
    </div>
  )
}