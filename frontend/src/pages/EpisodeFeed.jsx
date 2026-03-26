import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { fetchEpisodes, fetchPodcasts } from '../services/api'
import { Clock, ChevronDown, Filter, Search } from 'lucide-react'

export default function EpisodeFeed() {
  const [episodes, setEpisodes] = useState([])
  const [podcasts, setPodcasts] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({
    podcast_id: '', category: '', topic: '', q: '', limit: 20, offset: 0,
  })
  const [showFilters, setShowFilters] = useState(false)

  useEffect(() => {
    fetchPodcasts().then(setPodcasts).catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    fetchEpisodes(filters)
      .then(data => {
        setEpisodes(data.items || [])
        setTotal(data.total || 0)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [filters])

  const updateFilter = (key, value) => {
    setFilters(f => ({ ...f, [key]: value, offset: 0 }))
  }

  const formatDuration = (sec) => {
    if (!sec) return ''
    const m = Math.floor(sec / 60)
    return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}m`
  }

  const formatDate = (d) => {
    if (!d) return ''
    return new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  }

  return (
    <div className="p-6 max-w-5xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-sans font-semibold">Episode Feed</h1>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <input
              className="input pl-9 w-64"
              placeholder="Search episodes..."
              value={filters.q}
              onChange={e => updateFilter('q', e.target.value)}
            />
          </div>
          <button
            className="btn-ghost flex items-center gap-1"
            onClick={() => setShowFilters(!showFilters)}
          >
            <Filter className="w-3.5 h-3.5" />
            Filters
            <ChevronDown className={`w-3 h-3 transition-transform ${showFilters ? 'rotate-180' : ''}`} />
          </button>
        </div>
      </div>

      {showFilters && (
        <div className="card p-4 mb-4 grid grid-cols-3 gap-3">
          <select
            className="input"
            value={filters.podcast_id}
            onChange={e => updateFilter('podcast_id', e.target.value)}
          >
            <option value="">All Podcasts</option>
            {podcasts.map(p => (
              <option key={p.id} value={p.id}>{p.title}</option>
            ))}
          </select>
          <input
            className="input"
            placeholder="Filter by topic..."
            value={filters.topic}
            onChange={e => updateFilter('topic', e.target.value)}
          />
          <input
            className="input"
            placeholder="Filter by category..."
            value={filters.category}
            onChange={e => updateFilter('category', e.target.value)}
          />
        </div>
      )}

      {loading ? (
        <div className="text-muted-foreground text-sm font-mono py-12 text-center">Loading...</div>
      ) : episodes.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-muted-foreground text-sm">No episodes found.</p>
          <p className="text-muted-foreground/60 text-xs mt-1">Subscribe to podcasts in the Feeds tab to get started.</p>
        </div>
      ) : (
        <>
          <div className="space-y-2">
            {episodes.map(ep => (
              <Link key={ep.id} to={`/episodes/${ep.id}`} className="card-hover block p-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[11px] font-mono text-brand uppercase tracking-wide">
                        {ep.podcast_title}
                      </span>
                      <span className="text-muted-foreground/30">|</span>
                      <span className="text-[11px] font-mono text-muted-foreground">
                        {formatDate(ep.published_at)}
                      </span>
                      {ep.duration_sec && (
                        <>
                          <span className="text-muted-foreground/30">|</span>
                          <span className="text-[11px] font-mono text-muted-foreground flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {formatDuration(ep.duration_sec)}
                          </span>
                        </>
                      )}
                    </div>
                    <h3 className="text-sm font-medium truncate">{ep.title}</h3>
                    {ep.excerpt && (
                      <p className="text-xs text-muted-foreground mt-1.5 line-clamp-2">{ep.excerpt}</p>
                    )}
                    {ep.topics?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {ep.topics.slice(0, 5).map(t => (
                          <span key={t} className="tag">{t}</span>
                        ))}
                        {ep.topics.length > 5 && (
                          <span className="tag-muted">+{ep.topics.length - 5}</span>
                        )}
                      </div>
                    )}
                  </div>
                  <div className="flex-shrink-0">
                    <StatusBadge status={ep.status} />
                  </div>
                </div>
              </Link>
            ))}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between mt-4 text-xs font-mono text-muted-foreground">
            <span>{total} episodes</span>
            <div className="flex gap-2">
              <button
                className="btn-ghost"
                disabled={filters.offset === 0}
                onClick={() => setFilters(f => ({ ...f, offset: Math.max(0, f.offset - f.limit) }))}
              >
                Prev
              </button>
              <button
                className="btn-ghost"
                disabled={filters.offset + filters.limit >= total}
                onClick={() => setFilters(f => ({ ...f, offset: f.offset + f.limit }))}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

function StatusBadge({ status }) {
  const styles = {
    complete: 'bg-success/10 text-success border-success/20',
    failed: 'bg-destructive/10 text-destructive border-destructive/20',
    analyzing: 'bg-warning/10 text-warning border-warning/20',
    transcribing: 'bg-warning/10 text-warning border-warning/20',
    downloading: 'bg-brand/10 text-brand border-brand/20',
    discovered: 'bg-muted text-muted-foreground border-border',
  }
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-[10px] font-mono rounded border ${styles[status] || styles.discovered}`}>
      {status}
    </span>
  )
}
