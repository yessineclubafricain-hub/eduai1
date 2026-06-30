import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import { ArrowLeft, User, Mail, Calendar, BookOpen, Award, Target, FileText, TrendingUp, AlertTriangle } from 'lucide-react'
import { authApi } from '../api/client'
import api from '../api/client'

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="card p-5">
      <div className={`w-9 h-9 rounded-lg flex items-center justify-center mb-3 ${color.bg}`}>
        <Icon size={16} className={color.text} />
      </div>
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-xs text-gray-500 mt-0.5">{label}</p>
    </div>
  )
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="card px-3 py-2 text-xs">
      <p className="text-gray-400">{new Date(label).toLocaleDateString()}</p>
      <p className="text-white font-semibold">{payload[0].value}/20</p>
    </div>
  )
}

export default function ProfilePage() {
  const navigate = useNavigate()

  const { data: me } = useQuery({
    queryKey: ['me'],
    queryFn:  () => authApi.me().then(r => r.data),
  })

  const { data: stats, isLoading } = useQuery({
    queryKey: ['stats'],
    queryFn:  () => api.get('/users/stats').then(r => r.data),
  })

  const chartData = stats?.recent_scores?.map(p => ({
    date: p.date,
    score: p.score,
  })) || []

  return (
    <div className="min-h-screen pb-16" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4 flex items-center gap-4" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate('/dashboard')} className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <h1 className="font-bold text-white">My Profile</h1>
      </div>

      <div className="max-w-3xl mx-auto px-6 py-8 space-y-6">

        {/* Profile card */}
        <div className="card p-6 flex items-center gap-5">
          <div className="w-16 h-16 rounded-2xl bg-brand-600/15 border border-brand-600/25 flex items-center justify-center text-2xl font-bold text-brand-400 flex-shrink-0">
            {me?.full_name?.[0]?.toUpperCase() || '?'}
          </div>
          <div className="min-w-0">
            <h2 className="text-lg font-bold text-white truncate">{me?.full_name}</h2>
            <div className="flex items-center gap-1.5 text-sm text-gray-500 mt-1">
              <Mail size={13} /> <span className="truncate">{me?.email}</span>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-gray-600 mt-1">
              <Calendar size={12} /> Member since {me?.created_at ? new Date(me.created_at).toLocaleDateString() : '—'}
            </div>
          </div>
        </div>

        {isLoading ? (
          <div className="text-center py-16 text-gray-500">Loading stats...</div>
        ) : (
          <>
            {/* Stats grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <StatCard icon={BookOpen} label="Courses" value={stats?.total_courses ?? 0}
                color={{ bg: 'bg-blue-500/10', text: 'text-blue-400' }} />
              <StatCard icon={FileText} label="Attempts" value={stats?.total_attempts ?? 0}
                color={{ bg: 'bg-purple-500/10', text: 'text-purple-400' }} />
              <StatCard icon={Target} label="Avg Score" value={`${stats?.average_score ?? 0}/20`}
                color={{ bg: 'bg-green-500/10', text: 'text-green-400' }} />
              <StatCard icon={Award} label="Best Score" value={`${stats?.best_score ?? 0}/20`}
                color={{ bg: 'bg-yellow-500/10', text: 'text-yellow-400' }} />
            </div>

            {/* Score chart */}
            <div className="card p-6">
              <div className="flex items-center gap-2 mb-5">
                <TrendingUp size={16} className="text-brand-400" />
                <h2 className="font-semibold text-white">Score Progress</h2>
              </div>
              {chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#232840" />
                    <XAxis dataKey="date" tickFormatter={d => new Date(d).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
                      stroke="#5B6280" fontSize={11} />
                    <YAxis domain={[0, 20]} stroke="#5B6280" fontSize={11} />
                    <Tooltip content={<CustomTooltip />} />
                    <Line type="monotone" dataKey="score" stroke="#3b72f6" strokeWidth={2.5}
                      dot={{ fill: '#3b72f6', r: 4 }} activeDot={{ r: 6 }} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="text-center py-10">
                  <p className="text-gray-500 text-sm">No exam attempts yet. Take a quiz to see your progress!</p>
                </div>
              )}
            </div>

            {/* Quiz vs Exam breakdown */}
            <div className="grid grid-cols-2 gap-4">
              <div className="card p-5">
                <p className="text-xs text-gray-500 mb-1">QCM Quizzes Taken</p>
                <p className="text-xl font-bold text-white">{stats?.total_quizzes ?? 0}</p>
              </div>
              <div className="card p-5">
                <p className="text-xs text-gray-500 mb-1">Full Exams Taken</p>
                <p className="text-xl font-bold text-white">{stats?.total_exams ?? 0}</p>
              </div>
            </div>

            {/* Weak topics */}
            {stats?.top_weak_topics?.length > 0 && (
              <div className="card p-6">
                <div className="flex items-center gap-2 mb-4">
                  <AlertTriangle size={16} className="text-yellow-400" />
                  <h2 className="font-semibold text-white">Most Common Weak Topics</h2>
                </div>
                <div className="flex flex-wrap gap-2">
                  {stats.top_weak_topics.map((topic, i) => (
                    <span key={i} className="badge bg-yellow-400/10 text-yellow-400 border border-yellow-400/20">
                      {topic}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}