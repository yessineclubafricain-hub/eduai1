import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Send, Loader2, CheckSquare } from 'lucide-react'
import toast from 'react-hot-toast'
import { quizApi, resultsApi } from '../api/client'

export default function QuizPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [attemptId, setAttemptId] = useState(null)
  const [answers, setAnswers]     = useState({}) // { questionId: answer }
  const [current, setCurrent]     = useState(0)

  const { data: quiz, isLoading } = useQuery({
    queryKey: ['quiz', id],
    queryFn:  () => quizApi.get(id).then(r => r.data),
  })

  const startMutation = useMutation({
    mutationFn: () => quizApi.start(id).then(r => r.data),
    onSuccess:  (data) => setAttemptId(data.attempt_id),
    onError:    () => toast.error('Failed to start quiz'),
  })

  const submitMutation = useMutation({
    mutationFn: (payload) => resultsApi.submit(attemptId, payload).then(r => r.data),
    onSuccess:  (result) => {
      toast.success(`Score: ${result.score}/20`)
      navigate('/results', { state: { result } })
    },
    onError: () => toast.error('Failed to submit'),
  })

  if (isLoading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: 'var(--bg)' }}>
      <Loader2 size={28} className="animate-spin text-brand-400" />
    </div>
  )

  const questions = quiz?.questions || []
  const q = questions[current]
  const isLast = current === questions.length - 1

  const setAnswer = (qId, val) => setAnswers(a => ({ ...a, [qId]: val }))

  const submit = () => {
    const missing = questions.filter(q => !answers[q.id])
    if (missing.length) {
      toast.error(`${missing.length} question(s) unanswered`)
      return
    }
    const payload = {
      answers: Object.entries(answers).map(([question_id, answer]) => ({ question_id, answer }))
    }
    submitMutation.mutate(payload)
  }

  // Start screen
  if (!attemptId) return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: 'var(--bg)' }}>
      <div className="card p-8 max-w-md w-full text-center">
        <div className="w-14 h-14 rounded-2xl bg-brand-600/15 border border-brand-600/25 flex items-center justify-center mx-auto mb-5">
          <CheckSquare size={26} className="text-brand-400" />
        </div>
        <h2 className="text-xl font-bold text-white mb-2">{quiz?.type === 'exam' ? 'Full Exam' : 'QCM Practice'}</h2>
        <p className="text-gray-400 text-sm mb-6">
          {questions.length} questions · {quiz?.total_points} points · {quiz?.difficulty} difficulty
        </p>
        <div className="grid grid-cols-2 gap-3 mb-6 text-sm">
          <div className="p-3 rounded-xl" style={{ background: 'var(--card)', border: '1px solid var(--border)' }}>
            <p className="text-gray-500 text-xs mb-1">Questions</p>
            <p className="text-white font-bold text-lg">{questions.length}</p>
          </div>
          <div className="p-3 rounded-xl" style={{ background: 'var(--card)', border: '1px solid var(--border)' }}>
            <p className="text-gray-500 text-xs mb-1">Total points</p>
            <p className="text-white font-bold text-lg">{quiz?.total_points}</p>
          </div>
        </div>
        <div className="flex gap-3">
          <button onClick={() => navigate(-1)} className="btn-secondary flex-1">Back</button>
          <button onClick={() => startMutation.mutate()} disabled={startMutation.isPending} className="btn-primary flex-1">
            {startMutation.isPending ? <Loader2 size={16} className="animate-spin mx-auto" /> : 'Start'}
          </button>
        </div>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen" style={{ background: 'var(--bg)' }}>
      {/* Progress bar */}
      <div className="h-1 bg-gray-800">
        <div className="h-full bg-brand-500 transition-all duration-300"
          style={{ width: `${((current + 1) / questions.length) * 100}%` }} />
      </div>

      {/* Header */}
      <div className="border-b px-6 py-3 flex items-center justify-between" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate(-1)} className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <span className="text-sm text-gray-400 font-mono">
          {current + 1} / {questions.length}
        </span>
        <span className="text-sm font-medium text-gray-300 capitalize">{quiz?.difficulty}</span>
      </div>

      {/* Question */}
      <div className="max-w-2xl mx-auto px-6 py-10">
        {/* Question dots */}
        <div className="flex gap-1.5 mb-8 flex-wrap">
          {questions.map((qq, i) => (
            <button key={qq.id} onClick={() => setCurrent(i)}
              className={`w-7 h-7 rounded-md text-xs font-mono font-bold transition-all ${
                i === current          ? 'bg-brand-600 text-white' :
                answers[qq.id]        ? 'bg-green-500/20 text-green-400 border border-green-500/40' :
                                        'text-gray-600 border border-gray-700 hover:border-gray-500'
              }`}>
              {i + 1}
            </button>
          ))}
        </div>

        {/* Question card */}
        {q && (
          <div>
            <div className="mb-2">
              <span className="badge bg-brand-600/15 text-brand-400 text-xs font-mono mb-3 inline-block">
                Q{current + 1} · {q.points} pts · {q.type.toUpperCase()}
              </span>
            </div>
            <h2 className="text-xl font-semibold text-white leading-relaxed mb-8">{q.question_text}</h2>

            {/* MCQ options */}
            {q.type === 'mcq' && q.options && (
              <div className="space-y-3">
                {Object.entries(q.options).map(([key, val]) => (
                  <button key={key} onClick={() => setAnswer(q.id, key)}
                    className={`w-full text-left p-4 rounded-xl border transition-all flex items-start gap-3 ${
                      answers[q.id] === key
                        ? 'bg-brand-600/15 border-brand-500 text-white'
                        : 'text-gray-300 hover:text-white hover:border-gray-500'
                    }`}
                    style={answers[q.id] !== key ? { background: 'var(--card)', borderColor: 'var(--border)' } : {}}>
                    <span className={`w-7 h-7 rounded-lg border flex items-center justify-center text-sm font-bold flex-shrink-0 ${
                      answers[q.id] === key ? 'bg-brand-600 border-brand-500 text-white' : 'border-gray-600 text-gray-500'
                    }`}>{key}</span>
                    <span className="text-sm leading-relaxed mt-0.5">{val}</span>
                  </button>
                ))}
              </div>
            )}

            {/* Open question */}
            {q.type === 'open' && (
              <textarea className="input min-h-36 resize-none" placeholder="Write your answer here..."
                value={answers[q.id] || ''}
                onChange={e => setAnswer(q.id, e.target.value)} />
            )}
          </div>
        )}

        {/* Navigation */}
        <div className="flex items-center justify-between mt-10">
          <button onClick={() => setCurrent(c => Math.max(0, c-1))} disabled={current === 0}
            className="btn-secondary flex items-center gap-2 disabled:opacity-30">
            <ArrowLeft size={16} /> Previous
          </button>

          {isLast ? (
            <button onClick={submit} disabled={submitMutation.isPending}
              className="btn-primary flex items-center gap-2">
              {submitMutation.isPending ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
              Submit answers
            </button>
          ) : (
            <button onClick={() => setCurrent(c => c + 1)} className="btn-primary flex items-center gap-2">
              Next <ArrowRight size={16} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}