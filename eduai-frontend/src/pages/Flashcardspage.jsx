import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Check, X, RotateCcw, Loader2, Layers } from 'lucide-react'
import toast from 'react-hot-toast'
import { coursesApi } from '../api/client'
import api from '../api/client'

function FlashCard({ card, flipped, onFlip }) {
  return (
    <div className="cursor-pointer" style={{ perspective: '1000px' }} onClick={onFlip}>
      <div style={{
        position: 'relative', width: '100%', paddingBottom: '60%',
        transformStyle: 'preserve-3d',
        transition: 'transform 0.5s ease',
        transform: flipped ? 'rotateY(180deg)' : 'rotateY(0deg)',
      }}>
        {/* Front */}
        <div style={{
          position: 'absolute', inset: 0, backfaceVisibility: 'hidden',
          background: 'var(--card)', border: '1px solid var(--border)',
          borderRadius: '16px', display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center', padding: '32px',
        }}>
          <p className="text-xs font-mono text-gray-600 mb-4 uppercase tracking-widest">Question</p>
          <p className="text-white text-center text-lg font-semibold leading-relaxed">{card.front}</p>
          <p className="text-xs text-gray-600 mt-6">Click to reveal answer</p>
        </div>

        {/* Back */}
        <div style={{
          position: 'absolute', inset: 0, backfaceVisibility: 'hidden',
          transform: 'rotateY(180deg)',
          background: 'linear-gradient(135deg, #1a1f35, #0f1220)',
          border: '1px solid rgba(79,142,247,0.3)',
          borderRadius: '16px', display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center', padding: '32px',
        }}>
          <p className="text-xs font-mono text-brand-400 mb-4 uppercase tracking-widest">Answer</p>
          <p className="text-white text-center leading-relaxed">{card.back}</p>
          {card.topic && (
            <span className="mt-5 text-xs px-3 py-1 rounded-full"
              style={{ background: 'rgba(79,142,247,0.1)', color: 'var(--blue)', border: '1px solid rgba(79,142,247,0.2)' }}>
              {card.topic}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

export default function FlashcardsPage() {
  const { id }   = useParams()
  const navigate = useNavigate()

  const [cards, setCards]       = useState([])
  const [current, setCurrent]   = useState(0)
  const [flipped, setFlipped]   = useState(false)
  const [known, setKnown]       = useState(new Set())
  const [unknown, setUnknown]   = useState(new Set())
  const [done, setDone]         = useState(false)
  const [nCards, setNCards]     = useState(15)

  const { data: course } = useQuery({
    queryKey: ['course', id],
    queryFn:  () => coursesApi.get(id).then(r => r.data),
  })

  const genMutation = useMutation({
    mutationFn: () => api.post(`/courses/${id}/flashcards`, { n_cards: nCards }).then(r => r.data),
    onSuccess: (data) => {
      setCards(data.cards)
      setCurrent(0)
      setFlipped(false)
      setKnown(new Set())
      setUnknown(new Set())
      setDone(false)
      toast.success(`${data.total} flashcards generated!`)
    },
    onError: () => toast.error('Failed to generate flashcards'),
  })

  const markKnown = () => {
    setKnown(k => new Set([...k, current]))
    next()
  }

  const markUnknown = () => {
    setUnknown(u => new Set([...u, current]))
    next()
  }

  const next = () => {
    if (current >= cards.length - 1) {
      setDone(true)
    } else {
      setCurrent(c => c + 1)
      setFlipped(false)
    }
  }

  const restart = () => {
    setCurrent(0)
    setFlipped(false)
    setKnown(new Set())
    setUnknown(new Set())
    setDone(false)
  }

  const card = cards[current]
  const progress = cards.length > 0 ? ((current) / cards.length) * 100 : 0

  return (
    <div className="min-h-screen pb-16" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4 flex items-center gap-4"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate(`/courses/${id}`)}
          className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <div className="w-8 h-8 rounded-lg bg-yellow-500/20 border border-yellow-500/30 flex items-center justify-center">
          <Layers size={16} className="text-yellow-400" />
        </div>
        <div>
          <h1 className="font-bold text-white text-sm">Flashcards</h1>
          <p className="text-xs text-gray-500 truncate max-w-xs">{course?.title}</p>
        </div>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-8">

        {/* Generate screen */}
        {cards.length === 0 && !genMutation.isPending && (
          <div className="card p-8 text-center">
            <div className="text-5xl mb-5">🃏</div>
            <h2 className="text-xl font-bold text-white mb-2">Study with Flashcards</h2>
            <p className="text-gray-400 text-sm mb-6">AI will generate question & answer cards from your course content</p>
            <div className="mb-6">
              <label className="text-sm text-gray-400 mb-2 block">Number of cards</label>
              <div className="flex gap-2 justify-center">
                {[10, 15, 20, 30].map(n => (
                  <button key={n} onClick={() => setNCards(n)}
                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${nCards === n ? 'bg-brand-600 text-white' : 'text-gray-400'}`}
                    style={nCards !== n ? { background: 'var(--card)', border: '1px solid var(--border)' } : {}}>
                    {n}
                  </button>
                ))}
              </div>
            </div>
            <button onClick={() => genMutation.mutate()} className="btn-primary flex items-center gap-2 mx-auto">
              Generate {nCards} Flashcards
            </button>
          </div>
        )}

        {/* Loading */}
        {genMutation.isPending && (
          <div className="text-center py-20">
            <Loader2 size={32} className="text-brand-400 animate-spin mx-auto mb-4" />
            <p className="text-gray-400">Generating flashcards from your course...</p>
          </div>
        )}

        {/* Done screen */}
        {done && (
          <div className="card p-8 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h2 className="text-xl font-bold text-white mb-4">Session Complete!</h2>
            <div className="grid grid-cols-2 gap-4 mb-6 max-w-xs mx-auto">
              <div className="p-4 rounded-xl bg-green-500/10 border border-green-500/20 text-center">
                <p className="text-2xl font-bold text-green-400">{known.size}</p>
                <p className="text-xs text-gray-500">Known ✓</p>
              </div>
              <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-center">
                <p className="text-2xl font-bold text-red-400">{unknown.size}</p>
                <p className="text-xs text-gray-500">To review ✗</p>
              </div>
            </div>
            <div className="flex gap-3 justify-center">
              <button onClick={restart} className="btn-secondary flex items-center gap-2">
                <RotateCcw size={15} /> Restart
              </button>
              <button onClick={() => genMutation.mutate()} className="btn-primary flex items-center gap-2">
                New Cards
              </button>
            </div>
          </div>
        )}

        {/* Active card */}
        {cards.length > 0 && !done && card && (
          <div>
            {/* Progress */}
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-mono text-gray-500">{current + 1} / {cards.length}</span>
              <div className="flex gap-3 text-xs">
                <span className="text-green-400">✓ {known.size}</span>
                <span className="text-red-400">✗ {unknown.size}</span>
              </div>
            </div>
            <div className="h-1 rounded-full bg-gray-800 mb-6">
              <div className="h-full rounded-full bg-brand-500 transition-all" style={{ width: `${progress}%` }} />
            </div>

            {/* Card */}
            <FlashCard card={card} flipped={flipped} onFlip={() => setFlipped(f => !f)} />

            {/* Actions */}
            {flipped ? (
              <div className="flex gap-4 mt-6 justify-center">
                <button onClick={markUnknown}
                  className="flex items-center gap-2 px-6 py-3 rounded-xl font-semibold text-red-400 hover:text-red-300 transition-all"
                  style={{ background: 'rgba(248,113,113,0.1)', border: '1px solid rgba(248,113,113,0.25)' }}>
                  <X size={18} /> Still learning
                </button>
                <button onClick={markKnown}
                  className="flex items-center gap-2 px-6 py-3 rounded-xl font-semibold text-green-400 hover:text-green-300 transition-all"
                  style={{ background: 'rgba(52,211,153,0.1)', border: '1px solid rgba(52,211,153,0.25)' }}>
                  <Check size={18} /> Got it!
                </button>
              </div>
            ) : (
              <div className="text-center mt-6">
                <p className="text-xs text-gray-600">Click the card to reveal the answer</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}