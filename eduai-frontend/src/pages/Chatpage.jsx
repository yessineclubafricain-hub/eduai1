import { useState, useRef, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Send, Loader2, Bot, User, BookOpen } from 'lucide-react'
import toast from 'react-hot-toast'
import { coursesApi } from '../api/client'
import api from '../api/client'

function Message({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
        isUser ? 'bg-brand-600/20 border border-brand-600/30' : 'bg-purple-500/20 border border-purple-500/30'
      }`}>
        {isUser ? <User size={14} className="text-brand-400" /> : <Bot size={14} className="text-purple-400" />}
      </div>
      <div className={`max-w-[75%] px-4 py-3 rounded-2xl text-sm leading-relaxed ${
        isUser
          ? 'bg-brand-600 text-white rounded-tr-sm'
          : 'text-gray-300 rounded-tl-sm'
      }`} style={!isUser ? { background: 'var(--card)', border: '1px solid var(--border)' } : {}}>
        {msg.content}
      </div>
    </div>
  )
}

export default function ChatPage() {
  const { id }     = useParams()
  const navigate   = useNavigate()
  const [messages, setMessages] = useState([
    { role: 'assistant', content: "Hi! I'm your AI tutor for this course. Ask me anything about the content and I'll help you understand it. 📚" }
  ])
  const [input, setInput]     = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef             = useRef(null)

  const { data: course } = useQuery({
    queryKey: ['course', id],
    queryFn:  () => coursesApi.get(id).then(r => r.data),
  })

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (e) => {
    e.preventDefault()
    if (!input.trim() || loading) return

    const question = input.trim()
    setInput('')
    setMessages(m => [...m, { role: 'user', content: question }])
    setLoading(true)

    try {
      const history = messages.slice(-6).map(m => ({ role: m.role, content: m.content }))
      const res = await api.post(`/courses/${id}/chat`, { question, history })
      setMessages(m => [...m, { role: 'assistant', content: res.data.answer }])
    } catch {
      toast.error('Failed to get a response. Try again.')
      setMessages(m => m.slice(0, -1)) // remove the user message on error
    } finally {
      setLoading(false)
    }
  }

  const suggestions = [
    "Summarise the main topics",
    "What are the most important concepts?",
    "Give me an example of...",
    "Explain this in simple terms",
  ]

  return (
    <div className="flex flex-col h-screen" style={{ background: 'var(--bg)' }}>
      {/* Header */}
      <div className="border-b px-6 py-4 flex items-center gap-4 flex-shrink-0"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <button onClick={() => navigate(`/courses/${id}`)}
          className="p-2 rounded-lg text-gray-500 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <div className="w-8 h-8 rounded-lg bg-purple-500/20 border border-purple-500/30 flex items-center justify-center">
          <Bot size={16} className="text-purple-400" />
        </div>
        <div>
          <h1 className="font-bold text-white text-sm">AI Tutor</h1>
          <p className="text-xs text-gray-500 truncate max-w-xs">{course?.title}</p>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 space-y-5">
        {messages.map((msg, i) => <Message key={i} msg={msg} />)}

        {loading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-purple-500/20 border border-purple-500/30 flex items-center justify-center flex-shrink-0">
              <Bot size={14} className="text-purple-400" />
            </div>
            <div className="px-4 py-3 rounded-2xl rounded-tl-sm"
              style={{ background: 'var(--card)', border: '1px solid var(--border)' }}>
              <div className="flex gap-1.5 items-center h-5">
                {[0,1,2].map(i => (
                  <div key={i} className="w-2 h-2 rounded-full bg-purple-400 animate-bounce"
                    style={{ animationDelay: `${i * 0.15}s` }} />
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Quick suggestions when no messages yet */}
        {messages.length === 1 && (
          <div className="grid grid-cols-2 gap-2 mt-4">
            {suggestions.map(s => (
              <button key={s} onClick={() => setInput(s)}
                className="text-left text-xs text-gray-400 hover:text-white p-3 rounded-xl border border-dashed hover:border-purple-500 transition-all"
                style={{ borderColor: 'var(--border)', background: 'var(--card)' }}>
                {s}
              </button>
            ))}
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t px-6 py-4 flex-shrink-0"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}>
        <form onSubmit={send} className="flex gap-3">
          <input
            className="input flex-1"
            placeholder="Ask anything about this course..."
            value={input}
            onChange={e => setInput(e.target.value)}
            disabled={loading}
            autoFocus
          />
          <button type="submit" disabled={loading || !input.trim()}
            className="btn-primary px-4 flex items-center gap-2 flex-shrink-0">
            {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
          </button>
        </form>
      </div>
    </div>
  )
}