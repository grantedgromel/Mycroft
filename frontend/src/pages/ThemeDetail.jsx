import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { fetchTheme } from '../services/api'
import { ArrowLeft, Clock } from 'lucide-react'

export default function ThemeDetail() {
  const { id } = useParams()
  const [theme, setTheme] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchTheme(id).then(setTheme).catch(() => {}).finally(() => setLoading(false))
  }, [id])

  if (loading) return <div className="p-6 text-muted-foreground font-mono text-sm">Loading...</div>
  if (!theme) return <div className="p-6 text-muted-foreground font-mono text-sm">Theme not found.</div>

  const formatDate = d => d ? new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : ''

  return (
    <div className="p-6 max-w-5xl">
      <Link to="/themes" className="inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground mb-4">
        <ArrowLeft className="w-3 h-3" /> Back to themes
      </Link>

      <div className="mb-6">
        <h1 className="text-xl font-sans font-semibold">{theme.label}</h1>
        {theme.description && <p className="text-sm text-muted-foreground mt-1">{theme.description}</p>}
        <div className="flex items-center gap-4 mt-2 text-xs font-mono text-muted-foreground">
          <span>{theme.episode_count} episodes</span>
          <span>4w velocity: {theme.velocity_4w.toFixed(1)}/wk</span>
          <span>12w velocity: {theme.velocity_12w.toFixed(1)}/wk</span>
          <span className={`velocity-${theme.velocity_label}`}>{theme.velocity_label}</span>
        </div>
      </div>

      {/* Claims */}
      {theme.claims?.length > 0 && (
        <div className="card p-5 mb-4">
          <h2 className="text-xs font-mono text-muted-foreground uppercase tracking-wide mb-3">
            Constituent Claims ({theme.claims.length})
          </h2>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {theme.claims.map((claim, i) => (
              <div key={i} className="flex items-start gap-3 py-1.5 border-b border-border last:border-0">
                <span className="text-[10px] font-mono text-muted-foreground mt-0.5 w-6 flex-shrink-0">
                  {Math.round((claim.confidence || 0) * 100)}%
                </span>
                <p className="text-sm">{claim.claim}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Narrative */}
      {theme.narrative && (
        <div className="card p-5 mb-4">
          <h2 className="text-xs font-mono text-muted-foreground uppercase tracking-wide mb-3">Evolution Narrative</h2>
          <p className="text-sm leading-relaxed">{theme.narrative}</p>
        </div>
      )}

      {/* Related Episodes */}
      {theme.episodes?.length > 0 && (
        <div>
          <h2 className="text-xs font-mono text-muted-foreground uppercase tracking-wide mb-3">
            Related Episodes ({theme.episodes.length})
          </h2>
          <div className="space-y-2">
            {theme.episodes.map(ep => (
              <Link key={ep.id} to={`/episodes/${ep.id}`} className="card-hover block p-3">
                <div className="flex items-center gap-2 mb-0.5">
                  <span className="text-[11px] font-mono text-brand">{ep.podcast_title}</span>
                  <span className="text-muted-foreground/30">|</span>
                  <span className="text-[11px] font-mono text-muted-foreground">{formatDate(ep.published_at)}</span>
                </div>
                <p className="text-sm">{ep.title}</p>
                {ep.excerpt && <p className="text-xs text-muted-foreground mt-1 line-clamp-1">{ep.excerpt}</p>}
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
