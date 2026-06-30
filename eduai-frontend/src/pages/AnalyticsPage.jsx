import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import {
  LineChart, Line, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid, Legend
} from 'recharts'
import { ArrowLeft, Flame, Trophy, BookOpen, TrendingUp, CheckCircle } from 'lucide-react'
import api from '../api/client'

// ── Activity heatmap (GitHub style) ───────────────────────────────────────────
function ActivityHeatmap({ grid }) {
  if (!grid?.length) return (
    <p className="text-gray-500 text-sm text-center py-6">No activity recorded yet. Upload a course to start!</p>
  )

  // Build a 365-day map
  const today    = new Date()
  const dayMap   = {}
  grid.forEach(g => { dayMap[g.date] = g.count })

  const days = []
  for (let i = 364; i >= 0; i--) {
    const d = new Date(today)
    d.setDate(d.getDate() - i)
    const key = d.toISOString().split('T')[0]
    days.push({ date: key, count: dayMap[key] || 0 })
  }

  const getColor = (count) => {
    if (count === 0) return '#1a1f2e'
    if (count === 1) return '#1e3a5f'
    if (count === 2) return '#1d4ed8'
    return '#3b72f6'
  }

  // Group into weeks
  const weeks = []
  for (let i = 0; i < days.length; i += 7) {
    weeks.push(days.slice(i, i + 7))
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <div style={{ display: 'flex', gap: '3px', minWidth: 'max-content' }}>
        {weeks.map((week, wi) => (
          <div key={wi} style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
            {week.map((day, di) => (
              <div key={di}
                title={`${day.date}: ${day.count} activities`}
                style={{
                  width: '10px', height: '10px',
                  borderRadius: '2px',
                  background: getColor(day.count),
                  cursor: 'default',
                }}
              />
            ))}
          </div>
        ))}
      </div>
      <div className="flex items-center gap-2 mt-3 justify-end">
        <span className="text-xs text-gray-600">Less</span>
        {[0, 1, 2, 3].map(n => (
          <div key={n} style={{ width: 10, height: 10, borderRadius: 2, background: getColor(n) }} />
        ))}
        <span className="text-xs text-gray-600">More</span>
      </div>
    </div>
  )
}

// ── Course progress bar ────────────────────────────────────────────────────────
function CourseProgress({ course }) {
  const steps = [
    { label: 'Summary',  done: course.steps_done >= 1 },
    { label: 'QCM',      done: course.steps_done >= 2 },
    { label: 'Exam',     done: course.steps_done >= 3 },
    { label: 'Attempted',done: course.steps_done >= 4 },
  ]

  const color = course.progress_pct === 100 ? 'bg-green-500' :
                course.progress_pct >= 50    ? 'bg-brand-500' : 'bg-yellow-500'

  return (
    <div className="card p-4">
      <div className="flex items-center justify-between mb-2">
        <p className="text-sm font-medium text-white truncate flex-1 mr-3">{course.title}</p>
        <div className="flex items-center gap-2 flex-shrink-0">
          {course.avg_score !== null && (
            <span className="text-xs font-mono text-brand-400">{course.avg_score}/20</span>
          )}
          <span className="text-xs text-gray-500">{course.progress_pct}%</span>
        </div>
      </div>
      <div className="h-1.5 rounded-full bg-gray-800 mb-3">
        <div className={`h-full rounded-full transition-all ${color}`}
          style={{ width: `${course.progress_pct}%` }} />
      </div>
      <div className="flex gap-2">
        {steps.map(s => (
          <div key={s.label} className={`flex items-center gap-1 text-xs ${s.done ? 'text-green-400' : 'text-gray-600'}`}>
            <CheckCircle size={11} /> {s.label}
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Custom chart tooltip ───────────────────────────────────────────────────────
function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="card px-3 py-2 text-xs">
      <p className="text-gray-400">{new Date(label).toLocaleDateString()}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }} className="font-semibold">{p.name}: {p.value}/20</p>
      ))}
    </div>
  )
}

// ── Main Analytics page ────────────────────────────────────────────────────────
export default function AnalyticsPage() {
  const navigate = useNavigate()

  const { data, isLoading } = useQuery({
    queryKey: ['analytics'],
    queryFn:  () => api.get('/users/analytics').then(r => r.data),
  })

  const streak = data?.streak || {}
  const courses = data?.courses || []
  const activityGrid = data?.activity_grid || []

  // Build combined score chart (all courses on one chart)
  const allScores = courses.flatMap(c =>
    c.scores.map(s => ({ ...s, course: c.title }))
  ).sort((a, b) => new Date(a.date) - new Date(b.date))

  return (
    <div className="min-h-screen pb-16" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4 flex items-center gap-4"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate('/dashboard')}
          className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <div>
          <h1 className="font-bold text-white">Analytics</h1>
          <p className="text-xs text-gray-500">Your learning progress over time</p>
        </div>
      </div>

      {isLoading ? (
        <div className="text-center py-20 text-gray-500">Loading analytics...</div>
      ) : (
        <div className="max-w-4xl mx-auto px-6 py-8 space-y-6">

          {/* Streak cards */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <div className="card p-5 text-center">
              <div className="text-3xl mb-1">🔥</div>
              <p className="text-2xl font-bold text-white">{streak.current_streak || 0}</p>
              <p className="text-xs text-gray-500 mt-0.5">Current Streak</p>
            </div>
            <div className="card p-5 text-center">
              <div className="text-3xl mb-1">🏆</div>
              <p className="text-2xl font-bold text-white">{streak.longest_streak || 0}</p>
              <p className="text-xs text-gray-500 mt-0.5">Longest Streak</p>
            </div>
            <div className="card p-5 text-center col-span-2 sm:col-span-1">
              <div className="text-3xl mb-1">📅</div>
              <p className="text-sm font-bold text-white">
                {streak.last_active
                  ? new Date(streak.last_active).toLocaleDateString()
                  : 'No activity yet'}
              </p>
              <p className="text-xs text-gray-500 mt-0.5">Last Active</p>
            </div>
          </div>

          {/* Activity heatmap */}
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <Flame size={16} className="text-orange-400" />
              <h2 className="font-semibold text-white">Activity — Last 365 Days</h2>
            </div>
            <ActivityHeatmap grid={activityGrid} />
          </div>

          {/* Score history chart */}
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <TrendingUp size={16} className="text-brand-400" />
              <h2 className="font-semibold text-white">Score History</h2>
            </div>
            {allScores.length > 0 ? (
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={allScores}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#232840" />
                  <XAxis dataKey="date"
                    tickFormatter={d => new Date(d).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
                    stroke="#5B6280" fontSize={11} />
                  <YAxis domain={[0, 20]} stroke="#5B6280" fontSize={11} />
                  <Tooltip content={<ChartTooltip />} />
                  <Line type="monotone" dataKey="score" stroke="#3b72f6"
                    strokeWidth={2.5} dot={{ fill: '#3b72f6', r: 4 }} name="Score" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-gray-500 text-sm text-center py-8">
                No scores yet — take a quiz to see your progress!
              </p>
            )}
          </div>

          {/* Course progress */}
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <BookOpen size={16} className="text-brand-400" />
              <h2 className="font-semibold text-white">Course Progress</h2>
              <span className="text-xs text-gray-500 ml-auto">4 steps: Summary → QCM → Exam → Attempt</span>
            </div>
            {courses.length > 0 ? (
              <div className="space-y-3">
                {courses.map(c => <CourseProgress key={c.id} course={c} />)}
              </div>
            ) : (
              <p className="text-gray-500 text-sm text-center py-6">
                No courses yet. Upload one from the dashboard!
              </p>
            )}
          </div>

        </div>
      )}
    </div>
  )
}