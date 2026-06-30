import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { ArrowLeft, BookOpen, Sparkles, CheckSquare, FileText, Loader2, ChevronRight, List, MessageSquare, Layers, Zap } from 'lucide-react'
import toast from 'react-hot-toast'
import { coursesApi, quizApi } from '../api/client'
import api from '../api/client'

export default function CoursePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [tab, setTab] = useState('summary') // summary | qcm | exam
  const [qcmForm, setQcmForm]   = useState({ n_questions: 10, difficulty: 'medium' })
  const [examForm, setExamForm] = useState({ n_mcq: 10, n_open: 3, difficulty: 'medium', duration: 90 })

  const { data: course } = useQuery({
    queryKey: ['course', id],
    queryFn:  () => coursesApi.get(id).then(r => r.data),
  })

  const { data: summary, isLoading: summaryLoading, refetch: fetchSummary } = useQuery({
    queryKey: ['summary', id],
    queryFn:  () => coursesApi.summary(id).then(r => r.data),
    enabled:  tab === 'summary',
    retry: false,
  })

  const { data: difficultyData } = useQuery({
    queryKey: ['difficulty', id],
    queryFn:  () => api.get(`/courses/${id}/difficulty`).then(r => r.data),
    enabled:  tab === 'qcm' || tab === 'exam',
    retry: false,
  })

  const qcmMutation = useMutation({
    mutationFn: (data) => quizApi.generateQcm(id, data).then(r => r.data),
    onSuccess:  (quiz) => { toast.success('QCM generated!'); navigate(`/quiz/${quiz.id}`) },
    onError:    () => toast.error('Failed to generate QCM'),
  })

  const examMutation = useMutation({
    mutationFn: (data) => quizApi.generateExam(id, data).then(r => r.data),
    onSuccess:  (quiz) => { toast.success('Exam generated!'); navigate(`/quiz/${quiz.id}`) },
    onError:    () => toast.error('Failed to generate exam'),
  })

  const TABS = [
    { id: 'summary',    label: 'Summary',    icon: BookOpen },
    { id: 'qcm',        label: 'QCM',        icon: CheckSquare },
    { id: 'exam',       label: 'Exam',       icon: FileText },
    { id: 'chat',       label: 'Chat',       icon: MessageSquare },
    { id: 'flashcards', label: 'Flashcards', icon: Layers },
  ]

  return (
    <div className="min-h-screen" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4" style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <div className="max-w-4xl mx-auto flex items-center gap-4">
          <button onClick={() => navigate('/dashboard')} className="p-2 rounded-lg text-gray-500 hover:text-white hover:bg-white/5 transition-colors">
            <ArrowLeft size={18} />
          </button>
          <div>
            <h1 className="font-bold text-white">{course?.title || 'Course'}</h1>
            <p className="text-xs text-gray-500">{course?.chunk_count} chunks · {course?.file_type?.toUpperCase()}</p>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-6 py-8">
        {/* Tabs */}
        <div className="flex gap-1 p-1 rounded-xl mb-8 w-fit" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
          {TABS.map(t => {
            const Icon = t.icon
            return (
              <button key={t.id} onClick={() => setTab(t.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${tab === t.id ? 'bg-brand-600 text-white' : 'text-gray-400 hover:text-white'}`}>
                <Icon size={15} /> {t.label}
              </button>
            )
          })}
        </div>

        {/* Summary tab */}
        {tab === 'summary' && (
          <div>
            {summaryLoading ? (
              <div className="flex flex-col items-center py-20 gap-3">
                <Loader2 size={28} className="animate-spin text-brand-400" />
                <p className="text-gray-400 text-sm">Generating summary with AI...</p>
              </div>
            ) : summary ? (
              <div className="space-y-6">
                <div className="card p-6">
                  <div className="flex items-center gap-2 mb-4">
                    <Sparkles size={16} className="text-brand-400" />
                    <h2 className="font-semibold text-white">Course Summary</h2>
                  </div>
                  <p className="text-gray-300 leading-relaxed text-sm whitespace-pre-line">{summary.summary}</p>
                </div>

                <div className="card p-6">
                  <div className="flex items-center gap-2 mb-4">
                    <List size={16} className="text-brand-400" />
                    <h2 className="font-semibold text-white">Key Points</h2>
                    <span className="badge bg-brand-600/20 text-brand-400 ml-auto">{summary.key_points.length}</span>
                  </div>
                  <ul className="space-y-3">
                    {summary.key_points.map((pt, i) => (
                      <li key={i} className="flex gap-3 text-sm">
                        <span className="w-5 h-5 rounded-full bg-brand-600/20 text-brand-400 text-xs flex items-center justify-center flex-shrink-0 mt-0.5">{i+1}</span>
                        <span className="text-gray-300 leading-relaxed">{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="flex gap-3">
                  <button onClick={() => setTab('qcm')} className="btn-primary flex items-center gap-2">
                    <CheckSquare size={16} /> Practice with QCM <ChevronRight size={14} />
                  </button>
                  <button onClick={() => setTab('exam')} className="btn-secondary flex items-center gap-2">
                    <FileText size={16} /> Take a Full Exam
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center py-16">
                <BookOpen size={36} className="text-gray-600 mx-auto mb-4" />
                <p className="text-gray-400 mb-4">No summary generated yet</p>
                <button onClick={() => fetchSummary()} className="btn-primary flex items-center gap-2 mx-auto">
                  <Sparkles size={16} /> Generate Summary
                </button>
              </div>
            )}
          </div>
        )}

        {/* QCM tab */}
        {tab === 'qcm' && (
          <div className="card p-6 max-w-md">
            {difficultyData && (
              <div className="mb-5 p-3 rounded-xl flex items-start gap-3"
                style={{ background: 'rgba(79,142,247,0.08)', border: '1px solid rgba(79,142,247,0.2)' }}>
                <Zap size={14} className="text-brand-400 mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-semibold text-brand-400 mb-0.5">
                    AI Suggestion: <span className="capitalize">{difficultyData.suggested_difficulty}</span>
                  </p>
                  <p className="text-xs text-gray-500">{difficultyData.reason}</p>
                </div>
              </div>
            )}
            <div className="flex items-center gap-2 mb-6">
              <CheckSquare size={18} className="text-brand-400" />
              <h2 className="font-semibold text-white">Generate QCM</h2>
            </div>
            <div className="space-y-5">
              <div>
                <label className="text-sm text-gray-400 mb-2 block">Number of questions</label>
                <input type="number" min={3} max={30} className="input" value={qcmForm.n_questions}
                  onChange={e => setQcmForm(f => ({ ...f, n_questions: +e.target.value }))} />
              </div>
              <div>
                <label className="text-sm text-gray-400 mb-2 block">Difficulty</label>
                <div className="grid grid-cols-3 gap-2">
                  {['easy', 'medium', 'hard'].map(d => (
                    <button key={d} onClick={() => setQcmForm(f => ({ ...f, difficulty: d }))}
                      className={`py-2 rounded-lg text-sm font-medium capitalize transition-all ${qcmForm.difficulty === d ? 'bg-brand-600 text-white' : 'text-gray-400 hover:text-white'}`}
                      style={qcmForm.difficulty !== d ? { background: 'var(--card)', border: '1px solid var(--border)' } : {}}>
                      {d}
                    </button>
                  ))}
                </div>
              </div>
              <button onClick={() => qcmMutation.mutate(qcmForm)} disabled={qcmMutation.isPending}
                className="btn-primary w-full flex items-center justify-center gap-2">
                {qcmMutation.isPending ? <><Loader2 size={16} className="animate-spin" /> Generating...</> : <><Sparkles size={16} /> Generate QCM</>}
              </button>
            </div>
          </div>
        )}

        {/* Exam tab */}
        {tab === 'exam' && (
          <div className="card p-6 max-w-md">
            {difficultyData && (
              <div className="mb-5 p-3 rounded-xl flex items-start gap-3"
                style={{ background: 'rgba(79,142,247,0.08)', border: '1px solid rgba(79,142,247,0.2)' }}>
                <Zap size={14} className="text-brand-400 mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-semibold text-brand-400 mb-0.5">
                    AI Suggestion: <span className="capitalize">{difficultyData.suggested_difficulty}</span>
                  </p>
                  <p className="text-xs text-gray-500">{difficultyData.reason}</p>
                </div>
              </div>
            )}
            <div className="flex items-center gap-2 mb-6">
              <FileText size={18} className="text-brand-400" />
              <h2 className="font-semibold text-white">Generate Exam</h2>
            </div>
            <div className="space-y-5">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm text-gray-400 mb-2 block">MCQ questions</label>
                  <input type="number" min={3} max={20} className="input" value={examForm.n_mcq}
                    onChange={e => setExamForm(f => ({ ...f, n_mcq: +e.target.value }))} />
                </div>
                <div>
                  <label className="text-sm text-gray-400 mb-2 block">Open questions</label>
                  <input type="number" min={1} max={10} className="input" value={examForm.n_open}
                    onChange={e => setExamForm(f => ({ ...f, n_open: +e.target.value }))} />
                </div>
              </div>
              <div>
                <label className="text-sm text-gray-400 mb-2 block">Duration (minutes)</label>
                <input type="number" min={30} max={180} className="input" value={examForm.duration}
                  onChange={e => setExamForm(f => ({ ...f, duration: +e.target.value }))} />
              </div>
              <div>
                <label className="text-sm text-gray-400 mb-2 block">Difficulty</label>
                <div className="grid grid-cols-3 gap-2">
                  {['easy', 'medium', 'hard'].map(d => (
                    <button key={d} onClick={() => setExamForm(f => ({ ...f, difficulty: d }))}
                      className={`py-2 rounded-lg text-sm font-medium capitalize transition-all ${examForm.difficulty === d ? 'bg-brand-600 text-white' : 'text-gray-400 hover:text-white'}`}
                      style={examForm.difficulty !== d ? { background: 'var(--card)', border: '1px solid var(--border)' } : {}}>
                      {d}
                    </button>
                  ))}
                </div>
              </div>
              <button onClick={() => examMutation.mutate(examForm)} disabled={examMutation.isPending}
                className="btn-primary w-full flex items-center justify-center gap-2">
                {examMutation.isPending ? <><Loader2 size={16} className="animate-spin" /> Generating...</> : <><Sparkles size={16} /> Generate Exam</>}
              </button>
            </div>
          </div>
        )}
        {/* Chat tab */}
        {tab === 'chat' && (
          <div className="text-center py-12">
            <div className="w-16 h-16 rounded-2xl bg-purple-500/15 border border-purple-500/25 flex items-center justify-center mx-auto mb-4">
              <MessageSquare size={28} className="text-purple-400" />
            </div>
            <h2 className="text-lg font-bold text-white mb-2">Chat with your Course</h2>
            <p className="text-gray-400 text-sm mb-6 max-w-sm mx-auto">Ask the AI anything about your course content. Get instant, context-aware answers.</p>
            <button onClick={() => navigate(`/courses/${id}/chat`)} className="btn-primary flex items-center gap-2 mx-auto">
              <MessageSquare size={16} /> Start Chatting
            </button>
          </div>
        )}

        {/* Flashcards tab */}
        {tab === 'flashcards' && (
          <div className="text-center py-12">
            <div className="w-16 h-16 rounded-2xl bg-yellow-500/15 border border-yellow-500/25 flex items-center justify-center mx-auto mb-4">
              <Layers size={28} className="text-yellow-400" />
            </div>
            <h2 className="text-lg font-bold text-white mb-2">Study with Flashcards</h2>
            <p className="text-gray-400 text-sm mb-6 max-w-sm mx-auto">AI generates question & answer cards from your course. Flip, review, and track what you know.</p>
            <button onClick={() => navigate(`/courses/${id}/flashcards`)} className="btn-primary flex items-center gap-2 mx-auto">
              <Layers size={16} /> Generate Flashcards
            </button>
          </div>
        )}

      </div>
    </div>
  )
}