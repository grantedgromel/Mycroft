import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { fetchEpisode, reanalyzeEpisode } from '../services/api'
import { ArrowLeft, RefreshCw, Clock, ExternalLink } from 'lucide-react'

export default function EpisodeView() {
  const { id } = useParams()
  const [episode, setEpisode] = useState(null)
  const [loading, setLoading] = useState(true)
  const [showTranscript, setShowTranscript] = useState(false)
  const [reanalyzing, setReanalyzing] = useState(false)

  useEffect(() => {
    setLoading(true)
    fetchEpisode(id).then(setEpisode).catch(() => {}).finally(() => setLoading(false))
  }, [id])

  const handleReanalyze = async () => {
    setReanalyzing(true)
    try {
      await reanalyzeEpisode(id)
      // Refresh after short delay
      setTimeout(() => fetchEpisode(id).then(setEpisode), 2000)
    } catch (e) {
      console.error(e)
    } finally {
      setReanalyzing(false)
    }
  }

  if (loading) return <div className="p-6 text-mycroft-muted font-mono text-sm">Loading...</div>
  if (!episode) return <div className="p-6 text-mycroft-muted font-mono text-sm">Episode not found.</div>

  const formatDate = d => d ? new Date(d).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }) : ''
  const formatDuration = sec => {
    if (!sec) return ''
    const m = Math.floor(sec / 60)
    return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`
  }

  return (
    <div className="p-6 max-w-4xl">
      <Link to="/" className="inline-flex items-center gap-1 text-xs text-mycroft-muted hover:text-mycroft-text mb-4">
        <ArrowLeft className="w-3 h-3" /> Back to feed
      </Link>

      <div className="flex items-start justify-between gap-4 mb-6">
        <div>
          <p className="text-[11px] font-mono text-mycroft-accent uppercase tracking-wide mb-1">
            {episode.podcast_title}
          </p>
          <h1 className="text-xl font-display font-semibold">{episode.title}</h1>
          <div className="flex items-center gap-3 mt-2 text-xs font-mono text-mycroft-muted">
            <span>{formatDate(episode.published_at)}</span>
            {episode.duration_sec && (
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {formatDuration(episode.duration_sec)}
              </span>
            )}
            <span className={`px-2 py-0.5 rounded text-[10px] border ${
              episode.status === 'complete' ? 'bg-mycroft-success/10 text-mycroft-success border-mycroft-success/20' :
              episode.status === 'failed' ? 'bg-mycroft-danger/10 text-mycroft-danger border-mycroft-danger/20' :
              'bg-mycroft-border text-mycroft-muted border-mycroft-border'
            }`}>{episode.status}</span>
          </div>
          {episode.error_message && (
            <p className="mt-2 text-xs text-mycroft-danger font-mono">{episode.error_message}</p>
          )}
        </div>
        <button onClick={handleReanalyze} disabled={reanalyzing} className="btn-secondary flex items-center gap-1.5">
          <RefreshCw className={`w-3.5 h-3.5 ${reanalyzing ? 'animate-spin' : ''}`} />
          Re-analyze
        </button>
      </div>

      {/* Topics */}
      {episode.topics?.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-6">
          {episode.topics.map(t => <span key={t} className="tag">{t}</span>)}
        </div>
      )}

      {/* Summary */}
      {episode.summary_text && (
        <div className="card p-5 mb-4">
          <h2 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-3">Summary</h2>
          <div className="text-sm leading-relaxed whitespace-pre-wrap prose-headings:font-bold prose-headings:text-mycroft-text">
            {episode.summary_text}
          </div>
        </div>
      )}

      {/* Key Claims */}
      {episode.key_claims?.length > 0 && (
        <div className="card p-5 mb-4">
          <h2 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-3">Key Claims</h2>
          <div className="space-y-2">
            {episode.key_claims.map((claim, i) => (
              <div key={i} className="flex items-start gap-3 py-2 border-b border-mycroft-border last:border-0">
                <span className="text-[10px] font-mono text-mycroft-muted mt-0.5 w-6 flex-shrink-0">
                  {Math.round((claim.confidence || 0) * 100)}%
                </span>
                <div>
                  <p className="text-sm">{claim.claim}</p>
                  {claim.entities?.length > 0 && (
                    <div className="flex gap-1 mt-1">
                      {claim.entities.map(e => (
                        <span key={e} className="tag-muted">{e}</span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Speakers */}
      {episode.speakers?.length > 0 && (
        <div className="card p-5 mb-4">
          <h2 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-3">Speakers</h2>
          <div className="grid grid-cols-2 gap-2">
            {episode.speakers.map((s, i) => (
              <div key={i} className="flex items-center gap-2 text-sm">
                <span className="w-2 h-2 rounded-full bg-mycroft-accent" />
                <span className="font-medium">{s.name}</span>
                {s.role && <span className="text-mycroft-muted text-xs">— {s.role}</span>}
                {s.affiliation && <span className="text-mycroft-muted text-xs">({s.affiliation})</span>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Transcript */}
      {episode.transcript_text && (
        <div className="card p-5">
          <button
            className="flex items-center gap-2 text-xs font-mono text-mycroft-muted uppercase tracking-wide"
            onClick={() => setShowTranscript(!showTranscript)}
          >
            Full Transcript
            <ChevronIcon open={showTranscript} />
          </button>
          {showTranscript && (
            <div className="mt-3 text-xs font-mono text-mycroft-muted leading-relaxed max-h-96 overflow-y-auto whitespace-pre-wrap">
              {episode.transcript_text}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function ChevronIcon({ open }) {
  return (
    <svg className={`w-3 h-3 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
    </svg>
  )
}
