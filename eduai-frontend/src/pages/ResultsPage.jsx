import { useLocation, useNavigate } from 'react-router-dom'
import { CheckCircle, XCircle, AlertTriangle, BookOpen, ArrowLeft, TrendingUp, Award } from 'lucide-react'

const PRIORITY_CONFIG = {
  high:   { color: 'text-red-400',    bg: 'bg-red-400/10',    border: 'border-red-400/30' },
  medium: { color: 'text-yellow-400', bg: 'bg-yellow-400/10', border: 'border-yellow-400/30' },
  low:    { color: 'text-green-400',  bg: 'bg-green-400/10',  border: 'border-green-400/30' },
}

function ScoreRing({ score }) {
  const pct    = (score / 20) * 100
  const radius = 54
  const circ   = 2 * Math.PI * radius
  const dash   = (pct / 100) * circ
  const color  = score >= 14 ? '#34D399' : score >= 10 ? '#FBBF24' : '#F87171'

  return (
    <div className="relative w-36 h-36 mx-auto">
      <svg width="144" height="144" viewBox="0 0 144 144" className="-rotate-90">
        <circle cx="72" cy="72" r={radius} fill="none" stroke="#1e2235" strokeWidth="12" />
        <circle cx="72" cy="72" r={radius} fill="none" stroke={color} strokeWidth="12"
          strokeDasharray={`${dash} ${circ}`} strokeLinecap="round"
          style={{ transition: 'stroke-dasharray 0.8s ease' }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold text-white">{score}</span>
        <span className="text-xs text-gray-500 font-mono">/20</span>
      </div>
    </div>
  )
}

export default function ResultsPage() {
  const { state }  = useLocation()
  const navigate   = useNavigate()
  const result     = state?.result

  if (!result) {
    navigate('/dashboard')
    return null
  }

  const correct = result.per_question?.filter(q => q.correct).length || 0
  const total   = result.per_question?.length || 0

  return (
    <div className="min-h-screen pb-16" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4 flex items-center gap-4" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate('/dashboard')} className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <div>
          <h1 className="font-bold text-white">Exam Results</h1>
          <p className="text-xs text-gray-500">AI correction complete</p>
        </div>
      </div>

      <div className="max-w-3xl mx-auto px-6 py-8 space-y-6">

        {/* Score card */}
        <div className="card p-8 text-center">
          <ScoreRing score={result.score} />
          <div className="mt-5 mb-3">
            <h2 className="text-xl font-bold text-white mb-1">
              {result.score >= 16 ? '🎉 Excellent!' : result.score >= 14 ? '👍 Good job!' : result.score >= 10 ? '📚 Keep studying' : '💪 Don\'t give up!'}
            </h2>
            <p className="text-gray-400 text-sm">{correct}/{total} correct answers · {result.raw_score}/{result.total_points} points</p>
          </div>
          {result.encouragement && (
            <p className="text-gray-400 text-sm italic max-w-md mx-auto leading-relaxed">"{result.encouragement}"</p>
          )}
          <div className="grid grid-cols-3 gap-3 mt-6">
            <div className="p-3 rounded-xl" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
              <Award size={16} className="text-brand-400 mx-auto mb-1" />
              <p className="text-lg font-bold text-white">{result.score}/20</p>
              <p className="text-xs text-gray-500">Score</p>
            </div>
            <div className="p-3 rounded-xl" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
              <CheckCircle size={16} className="text-green-400 mx-auto mb-1" />
              <p className="text-lg font-bold text-white">{correct}</p>
              <p className="text-xs text-gray-500">Correct</p>
            </div>
            <div className="p-3 rounded-xl" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
              <XCircle size={16} className="text-red-400 mx-auto mb-1" />
              <p className="text-lg font-bold text-white">{total - correct}</p>
              <p className="text-xs text-gray-500">Wrong</p>
            </div>
          </div>
        </div>

        {/* Weak points */}
        {result.weak_points?.length > 0 && (
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-5">
              <TrendingUp size={16} className="text-yellow-400" />
              <h2 className="font-semibold text-white">Topics to Review</h2>
              <span className="badge bg-yellow-400/10 text-yellow-400 ml-auto">{result.weak_points.length}</span>
            </div>
            <div className="space-y-3">
              {result.weak_points.map((wp, i) => {
                const cfg = PRIORITY_CONFIG[wp.priority] || PRIORITY_CONFIG.medium
                return (
                  <div key={i} className={`p-4 rounded-xl border ${cfg.bg} ${cfg.border}`}>
                    <div className="flex items-center gap-2 mb-1.5">
                      <AlertTriangle size={13} className={cfg.color} />
                      <span className={`text-sm font-semibold ${cfg.color}`}>{wp.topic}</span>
                      <span className={`badge ${cfg.bg} ${cfg.color} ml-auto capitalize`}>{wp.priority}</span>
                    </div>
                    <p className="text-sm text-gray-400 leading-relaxed mb-1.5">{wp.description}</p>
                    <p className="text-xs text-gray-500">💡 {wp.study_advice}</p>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Per-question review */}
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-5">
            <BookOpen size={16} className="text-brand-400" />
            <h2 className="font-semibold text-white">Question Review</h2>
          </div>
          <div className="space-y-4">
            {result.per_question?.map((pq, i) => (
              <div key={i} className={`p-4 rounded-xl border ${pq.correct ? 'border-green-500/20 bg-green-500/5' : 'border-red-500/20 bg-red-500/5'}`}>
                <div className="flex items-start gap-3">
                  {pq.correct
                    ? <CheckCircle size={16} className="text-green-400 flex-shrink-0 mt-0.5" />
                    : <XCircle    size={16} className="text-red-400 flex-shrink-0 mt-0.5" />}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-mono text-gray-500">Q{i+1}</span>
                      <span className={`text-xs font-semibold ${pq.correct ? 'text-green-400' : 'text-red-400'}`}>
                        {pq.score_given}/{pq.max_score} pts
                      </span>
                    </div>
                    {pq.explanation && (
                      <p className="text-sm text-gray-400 leading-relaxed">{pq.explanation}</p>
                    )}
                    {pq.topic_to_review && (
                      <p className="text-xs text-yellow-500 mt-1.5">📌 Review: {pq.topic_to_review}</p>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="flex gap-3">
          <button onClick={() => navigate('/dashboard')} className="btn-primary flex-1">
            Back to Dashboard
          </button>
        </div>
      </div>
    </div>
  )
}