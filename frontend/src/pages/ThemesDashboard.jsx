import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { fetchThemes } from '../services/api'
import { TrendingUp, TrendingDown, Minus, Zap, Sparkles } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

export default function ThemesDashboard() {
  const [themes, setThemes] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all') // all, accelerating, emerging, dormant

  useEffect(() => {
    fetchThemes().then(setThemes).catch(() => {}).finally(() => setLoading(false))
  }, [])

  const filtered = themes.filter(t => {
    if (filter === 'all') return true
    return t.velocity_label === filter
  })

  const emerging = themes.filter(t => t.velocity_label === 'emerging')
  const accelerating = themes.filter(t => t.velocity_label === 'accelerating')

  if (loading) return <div className="p-6 text-mycroft-muted font-mono text-sm">Loading...</div>

  return (
    <div className="p-6 max-w-6xl">
      <h1 className="text-xl font-display font-semibold mb-6">Themes</h1>

      {/* Highlights */}
      {(emerging.length > 0 || accelerating.length > 0) && (
        <div className="grid grid-cols-2 gap-3 mb-6">
          {emerging.length > 0 && (
            <div className="card p-4 border-mycroft-warning/30">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles className="w-4 h-4 text-mycroft-warning" />
                <h3 className="text-xs font-mono text-mycroft-warning uppercase tracking-wide">Emerging</h3>
              </div>
              <div className="space-y-1">
                {emerging.map(t => (
                  <Link key={t.id} to={`/themes/${t.id}`} className="block text-sm hover:text-mycroft-accent transition-colors">
                    {t.label} <span className="text-mycroft-muted text-xs">({t.episode_count} eps)</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
          {accelerating.length > 0 && (
            <div className="card p-4 border-mycroft-success/30">
              <div className="flex items-center gap-2 mb-2">
                <Zap className="w-4 h-4 text-mycroft-success" />
                <h3 className="text-xs font-mono text-mycroft-success uppercase tracking-wide">Accelerating</h3>
              </div>
              <div className="space-y-1">
                {accelerating.map(t => (
                  <Link key={t.id} to={`/themes/${t.id}`} className="block text-sm hover:text-mycroft-accent transition-colors">
                    {t.label} <span className="text-mycroft-muted text-xs">({t.episode_count} eps)</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex gap-1 mb-4">
        {['all', 'accelerating', 'emerging', 'stable', 'dormant'].map(f => (
          <button
            key={f}
            className={`px-3 py-1.5 text-xs font-mono rounded-md transition-colors ${
              filter === f ? 'bg-mycroft-accent/10 text-mycroft-accent border border-mycroft-accent/20'
                : 'text-mycroft-muted hover:text-mycroft-text hover:bg-mycroft-surface-hover'
            }`}
            onClick={() => setFilter(f)}
          >
            {f} {f !== 'all' && `(${themes.filter(t => t.velocity_label === f).length})`}
            {f === 'all' && `(${themes.length})`}
          </button>
        ))}
      </div>

      {/* Theme Grid */}
      {filtered.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-mycroft-muted text-sm">No themes detected yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          {filtered.map(theme => (
            <Link key={theme.id} to={`/themes/${theme.id}`} className="card-hover p-4">
              <div className="flex items-start justify-between mb-2">
                <h3 className="text-sm font-medium">{theme.label}</h3>
                <VelocityBadge label={theme.velocity_label} />
              </div>
              {theme.description && (
                <p className="text-xs text-mycroft-muted mb-3 line-clamp-2">{theme.description}</p>
              )}
              <div className="flex items-center gap-4 text-[11px] font-mono text-mycroft-muted">
                <span>{theme.episode_count} episodes</span>
                <span>4w: {theme.velocity_4w.toFixed(1)}/wk</span>
                <span>12w: {theme.velocity_12w.toFixed(1)}/wk</span>
              </div>
              <div className="flex items-center gap-4 text-[10px] font-mono text-mycroft-muted/60 mt-1">
                {theme.first_seen && <span>First: {new Date(theme.first_seen).toLocaleDateString()}</span>}
                {theme.last_seen && <span>Last: {new Date(theme.last_seen).toLocaleDateString()}</span>}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}

function VelocityBadge({ label }) {
  const config = {
    accelerating: { icon: TrendingUp, color: 'text-mycroft-success bg-mycroft-success/10 border-mycroft-success/20' },
    emerging: { icon: Sparkles, color: 'text-mycroft-warning bg-mycroft-warning/10 border-mycroft-warning/20' },
    stable: { icon: Minus, color: 'text-mycroft-muted bg-mycroft-border border-mycroft-border' },
    dormant: { icon: TrendingDown, color: 'text-mycroft-muted/50 bg-mycroft-bg border-mycroft-border' },
  }
  const { icon: Icon, color } = config[label] || config.stable
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 text-[10px] font-mono rounded border ${color}`}>
      <Icon className="w-3 h-3" />
      {label}
    </span>
  )
}
