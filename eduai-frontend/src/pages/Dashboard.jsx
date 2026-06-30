import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { BookOpen, Upload, Trash2, FileText, CheckCircle, Clock, AlertCircle, Plus, LogOut, ChevronRight, BarChart2, User, Flame, TrendingUp, Target } from 'lucide-react'
import toast from 'react-hot-toast'
import { coursesApi, authApi } from '../api/client'
import api from '../api/client'
import { useAuthStore } from '../store/auth'

const STATUS_CONFIG = {
  ready:      { icon: CheckCircle, color: 'text-green-400',  bg: 'bg-green-400/10',  label: 'Ready' },
  processing: { icon: Clock,       color: 'text-yellow-400', bg: 'bg-yellow-400/10', label: 'Processing' },
  failed:     { icon: AlertCircle, color: 'text-red-400',    bg: 'bg-red-400/10',    label: 'Failed' },
}

export default function Dashboard() {
  const [uploading, setUploading] = useState(false)
  const [showUpload, setShowUpload] = useState(false)
  const [form, setForm]   = useState({ title: '', file: null })
  const navigate          = useNavigate()
  const qc                = useQueryClient()
  const { logout }        = useAuthStore()

  const { data: me }      = useQuery({ queryKey: ['me'], queryFn: () => authApi.me().then(r => r.data) })
  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn:  () => api.get('/users/stats').then(r => r.data),
  })

  const { data: courses = [], isLoading } = useQuery({
    queryKey: ['courses'],
    queryFn:  () => coursesApi.list().then(r => r.data),
  })

  const deleteMutation = useMutation({
    mutationFn: (id) => coursesApi.delete(id),
    onSuccess:  () => { qc.invalidateQueries(['courses']); toast.success('Course deleted') },
    onError:    () => toast.error('Failed to delete'),
  })

  const upload = async (e) => {
    e.preventDefault()
    if (!form.file || !form.title) return toast.error('Please fill all fields')
    setUploading(true)
    const fd = new FormData()
    fd.append('title', form.title)
    fd.append('file', form.file)
    try {
      await coursesApi.upload(fd)
      toast.success('Course uploaded and processing!')
      setShowUpload(false)
      setForm({ title: '', file: null })
      qc.invalidateQueries(['courses'])
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="min-h-screen" style={{ background: 'var(--bg)' }}>
      {/* Navbar */}
      <nav className="border-b px-6 py-4 flex items-center justify-between" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <BookOpen size={16} className="text-white" />
          </div>
          <span className="font-bold text-white">EduAI</span>
        </div>
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/profile')} className="flex items-center gap-2 text-sm text-gray-400 hover:text-white transition-colors">
            {me?.avatar_url
              ? <img src={me.avatar_url} alt="avatar" className="w-7 h-7 rounded-full object-cover" />
              : <div className="w-7 h-7 rounded-full bg-brand-600/15 border border-brand-600/25 flex items-center justify-center text-xs font-bold text-brand-400">
                  {me?.full_name?.[0]?.toUpperCase() || <User size={12} />}
                </div>
            }
            <span className="hidden sm:block">{me?.full_name}</span>
          </button>
          <button onClick={logout} className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-white transition-colors">
            <LogOut size={15} /> Sign out
          </button>
        </div>
      </nav>

      <div className="max-w-5xl mx-auto px-6 py-10">
        {/* Header */}
        {/* Summary stats bar */}
        {stats && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
            {[
              { icon: Flame,      label: 'Day Streak',   value: `${stats.current_streak} 🔥`, color: 'text-orange-400', bg: 'bg-orange-400/10' },
              { icon: TrendingUp, label: 'Avg Score',    value: `${stats.average_score}/20`,   color: 'text-green-400',  bg: 'bg-green-400/10'  },
              { icon: Target,     label: 'Best Score',   value: `${stats.best_score}/20`,      color: 'text-brand-400',  bg: 'bg-brand-400/10'  },
              { icon: BookOpen,   label: 'Attempts',     value: stats.total_attempts,           color: 'text-purple-400', bg: 'bg-purple-400/10' },
            ].map(s => (
              <div key={s.label} className="card p-4 flex items-center gap-3">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${s.bg}`}>
                  <s.icon size={15} className={s.color} />
                </div>
                <div>
                  <p className="text-sm font-bold text-white">{s.value}</p>
                  <p className="text-xs text-gray-500">{s.label}</p>
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-white mb-1">My Courses</h1>
            <p className="text-gray-500 text-sm">{courses.length} course{courses.length !== 1 ? 's' : ''} uploaded</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => navigate('/analytics')} className="btn-secondary flex items-center gap-2">
              <BarChart2 size={16} /> Analytics
            </button>
            <button onClick={() => setShowUpload(true)} className="btn-primary flex items-center gap-2">
              <Plus size={16} /> Upload Course
            </button>
          </div>
        </div>

        {/* Upload modal */}
        {showUpload && (
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="card w-full max-w-md p-6">
              <h3 className="text-lg font-bold text-white mb-5">Upload a Course</h3>
              <form onSubmit={upload} className="space-y-4">
                <div>
                  <label className="text-sm text-gray-400 mb-1.5 block">Course title</label>
                  <input className="input" placeholder="e.g. Introduction to Databases" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} required />
                </div>
                <div>
                  <label className="text-sm text-gray-400 mb-1.5 block">File (PDF or TXT)</label>
                  <div className="border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors hover:border-brand-500"
                    style={{ borderColor: form.file ? '#3b72f6' : 'var(--border)' }}
                    onClick={() => document.getElementById('file-input').click()}>
                    <input id="file-input" type="file" accept=".pdf,.txt" className="hidden"
                      onChange={e => setForm(f => ({ ...f, file: e.target.files[0] }))} />
                    {form.file ? (
                      <div>
                        <FileText size={24} className="text-brand-400 mx-auto mb-2" />
                        <p className="text-sm text-white font-medium">{form.file.name}</p>
                        <p className="text-xs text-gray-500 mt-1">{(form.file.size / 1024 / 1024).toFixed(2)} MB</p>
                      </div>
                    ) : (
                      <div>
                        <Upload size={24} className="text-gray-500 mx-auto mb-2" />
                        <p className="text-sm text-gray-400">Click to select a PDF or TXT file</p>
                        <p className="text-xs text-gray-600 mt-1">Max 20 MB</p>
                      </div>
                    )}
                  </div>
                </div>
                <div className="flex gap-3 pt-2">
                  <button type="button" onClick={() => setShowUpload(false)} className="btn-secondary flex-1">Cancel</button>
                  <button type="submit" disabled={uploading} className="btn-primary flex-1 flex items-center justify-center gap-2">
                    {uploading ? <><span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> Uploading...</> : 'Upload'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Course list */}
        {isLoading ? (
          <div className="text-center py-20 text-gray-500">Loading courses...</div>
        ) : courses.length === 0 ? (
          <div className="text-center py-20">
            <BookOpen size={40} className="text-gray-600 mx-auto mb-4" />
            <p className="text-gray-400 font-medium mb-1">No courses yet</p>
            <p className="text-gray-600 text-sm">Upload your first course to get started</p>
          </div>
        ) : (
          <div className="grid gap-4">
            {courses.map(course => {
              const cfg = STATUS_CONFIG[course.status] || STATUS_CONFIG.processing
              const Icon = cfg.icon
              return (
                <div key={course.id} className="card p-5 flex items-center gap-4 hover:border-brand-800 transition-colors group">
                  <div className="w-11 h-11 rounded-xl bg-brand-600/10 border border-brand-600/20 flex items-center justify-center flex-shrink-0">
                    <FileText size={20} className="text-brand-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-0.5">
                      <h3 className="font-semibold text-white truncate">{course.title}</h3>
                      <span className={`badge ${cfg.bg} ${cfg.color} flex-shrink-0`}>
                        <Icon size={11} /> {cfg.label}
                      </span>
                    </div>
                    <p className="text-xs text-gray-500">
                      {course.file_type.toUpperCase()} · {course.chunk_count} chunks ·{' '}
                      {new Date(course.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                    {course.status === 'ready' && (
                      <button onClick={() => navigate(`/courses/${course.id}`)}
                        className="flex items-center gap-1.5 text-sm text-brand-400 hover:text-brand-300 font-medium px-3 py-1.5 rounded-lg hover:bg-brand-400/10 transition-colors">
                        Open <ChevronRight size={14} />
                      </button>
                    )}
                    <button onClick={() => deleteMutation.mutate(course.id)}
                      className="p-1.5 rounded-lg text-gray-600 hover:text-red-400 hover:bg-red-400/10 transition-colors">
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}