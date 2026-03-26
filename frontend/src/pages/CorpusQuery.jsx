import { useState, useEffect } from 'react'
import { submitQuery, fetchQueryHistory } from '../services/api'
import { Send, Clock, MessageSquare } from 'lucide-react'

export default function CorpusQuery() {
  const [query, setQuery] = useState('')
  const [response, setResponse] = useState(null)
  const [loading, setLoading] = useState(false)
  const [history, setHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(true)

  useEffect(() => {
    fetchQueryHistory()
      .then(setHistory)
      .catch(() => {})
      .finally(() => setHistoryLoading(false))
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim() || loading) return
    setLoading(true)
    setResponse(null)
    try {
      const result = await submitQuery({ query })
      setResponse(result)
      setHistory(h => [result, ...h])
    } catch (err) {
      setResponse({ response_text: `Error: ${err.message}`, sources: [] })
    } finally {
      setLoading(false)
    }
  }

  const loadHistoryItem = (item) => {
    setQuery(item.query_text)
    setResponse(item)
  }

  return (
    <div className="p-6 flex gap-6 max-w-7xl">
      {/* Main Query Area */}
      <div className="flex-1">
        <h1 className="text-xl font-display font-semibold mb-6">Corpus Query</h1>

        <form onSubmit={handleSubmit} className="mb-6">
          <div className="relative">
            <textarea
              className="input min-h-[80px] pr-12 resize-none"
              placeholder="Ask a question about the podcast corpus... (e.g., 'What have podcasts said about AI infrastructure capex in the last 3 months?')"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit(e) } }}
            />
            <button
              type="submit"
              disabled={!query.trim() || loading}
              className="absolute right-3 bottom-3 p-1.5 rounded-md bg-mycroft-accent text-white disabled:opacity-30 hover:bg-mycroft-accent/90 transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </form>

        {loading && (
          <div className="card p-8 text-center">
            <div className="w-6 h-6 border-2 border-mycroft-accent/30 border-t-mycroft-accent rounded-full animate-spin mx-auto mb-3" />
            <p className="text-sm text-mycroft-muted font-mono">Searching corpus and generating response...</p>
          </div>
        )}

        {response && !loading && (
          <div className="card p-5">
            <div className="text-sm leading-relaxed whitespace-pre-wrap mb-4">
              {response.response_text}
            </div>
            {response.sources?.length > 0 && (
              <div className="border-t border-mycroft-border pt-3 mt-3">
                <h3 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-2">Sources</h3>
                <div className="space-y-1">
                  {response.sources.map((s, i) => (
                    <div key={i} className="text-xs font-mono text-mycroft-muted">
                      <span className="text-mycroft-accent">[{i + 1}]</span>{' '}
                      {s.episode_title}
                      {s.published_at && <span className="ml-2 text-mycroft-muted/60">{s.published_at}</span>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* History Sidebar */}
      <div className="w-72 flex-shrink-0">
        <h2 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-3 flex items-center gap-2">
          <Clock className="w-3.5 h-3.5" />
          Query History
        </h2>
        {historyLoading ? (
          <p className="text-xs text-mycroft-muted">Loading...</p>
        ) : history.length === 0 ? (
          <p className="text-xs text-mycroft-muted">No queries yet.</p>
        ) : (
          <div className="space-y-1.5">
            {history.map(item => (
              <button
                key={item.id}
                className="w-full text-left p-2.5 rounded-md bg-mycroft-surface border border-mycroft-border hover:border-mycroft-accent/30 hover:bg-mycroft-surface-hover transition-colors"
                onClick={() => loadHistoryItem(item)}
              >
                <div className="flex items-start gap-2">
                  <MessageSquare className="w-3 h-3 text-mycroft-muted mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="text-xs line-clamp-2">{item.query_text}</p>
                    <p className="text-[10px] text-mycroft-muted/60 font-mono mt-1">
                      {new Date(item.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
