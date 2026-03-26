import { useState, useEffect } from 'react'
import { fetchWeeklySynthesis, generateWeeklySynthesis, fetchEpisodes, createCustomSynthesis } from '../services/api'
import { FileText, RefreshCw, Check } from 'lucide-react'

export default function Synthesis() {
  const [weekly, setWeekly] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  // Custom synthesis
  const [showCustom, setShowCustom] = useState(false)
  const [episodes, setEpisodes] = useState([])
  const [selectedIds, setSelectedIds] = useState(new Set())
  const [customResult, setCustomResult] = useState(null)
  const [customGenerating, setCustomGenerating] = useState(false)

  useEffect(() => {
    fetchWeeklySynthesis()
      .then(setWeekly)
      .catch(() => setError('No weekly synthesis available yet.'))
      .finally(() => setLoading(false))
  }, [])

  const handleGenerate = async () => {
    setGenerating(true)
    setError(null)
    try {
      const result = await generateWeeklySynthesis()
      setWeekly(result)
    } catch (e) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const loadEpisodes = () => {
    fetchEpisodes({ limit: 50, status: 'complete' })
      .then(data => setEpisodes(data.items || []))
      .catch(() => {})
  }

  const toggleEpisode = (id) => {
    setSelectedIds(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const handleCustomSynthesis = async () => {
    if (selectedIds.size === 0) return
    setCustomGenerating(true)
    try {
      const result = await createCustomSynthesis({ episode_ids: Array.from(selectedIds) })
      setCustomResult(result)
    } catch (e) {
      setError(e.message)
    } finally {
      setCustomGenerating(false)
    }
  }

  const formatDate = d => d ? new Date(d).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }) : ''

  return (
    <div className="p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-display font-semibold">Weekly Synthesis</h1>
        <div className="flex gap-2">
          <button
            className="btn-secondary text-sm"
            onClick={() => { setShowCustom(!showCustom); if (!showCustom) loadEpisodes() }}
          >
            {showCustom ? 'Back to Weekly' : 'Custom Synthesis'}
          </button>
          {!showCustom && (
            <button className="btn-primary flex items-center gap-1.5" onClick={handleGenerate} disabled={generating}>
              <RefreshCw className={`w-3.5 h-3.5 ${generating ? 'animate-spin' : ''}`} />
              Generate
            </button>
          )}
        </div>
      </div>

      {error && !weekly && !showCustom && (
        <div className="card p-8 text-center">
          <FileText className="w-8 h-8 text-mycroft-muted mx-auto mb-3" />
          <p className="text-sm text-mycroft-muted">{error}</p>
          <p className="text-xs text-mycroft-muted/60 mt-1">Click Generate to create this week's briefing.</p>
        </div>
      )}

      {/* Weekly Briefing */}
      {!showCustom && weekly && (
        <div className="card p-6">
          <div className="flex items-center gap-3 mb-4 pb-3 border-b border-mycroft-border">
            <div>
              <h2 className="text-sm font-medium">Weekly Intelligence Briefing</h2>
              <p className="text-xs font-mono text-mycroft-muted mt-0.5">
                {formatDate(weekly.week_start)} · {weekly.episode_count} episodes analyzed
              </p>
            </div>
          </div>
          <div className="text-sm leading-relaxed whitespace-pre-wrap">
            {weekly.briefing_text}
          </div>
        </div>
      )}

      {/* Custom Synthesis */}
      {showCustom && (
        <div>
          <div className="card p-4 mb-4">
            <div className="flex items-center justify-between mb-3">
              <p className="text-xs font-mono text-mycroft-muted uppercase tracking-wide">
                Select episodes ({selectedIds.size} selected)
              </p>
              <button
                className="btn-primary text-sm"
                disabled={selectedIds.size === 0 || customGenerating}
                onClick={handleCustomSynthesis}
              >
                {customGenerating ? 'Generating...' : 'Synthesize Selected'}
              </button>
            </div>
            <div className="space-y-1 max-h-64 overflow-y-auto">
              {episodes.map(ep => (
                <label key={ep.id} className="flex items-center gap-3 p-2 rounded hover:bg-mycroft-surface-hover cursor-pointer">
                  <div className={`w-4 h-4 rounded border flex items-center justify-center ${
                    selectedIds.has(ep.id) ? 'bg-mycroft-accent border-mycroft-accent' : 'border-mycroft-border'
                  }`}>
                    {selectedIds.has(ep.id) && <Check className="w-3 h-3 text-white" />}
                  </div>
                  <input type="checkbox" className="hidden" checked={selectedIds.has(ep.id)} onChange={() => toggleEpisode(ep.id)} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate">{ep.title}</p>
                    <p className="text-[11px] text-mycroft-muted font-mono">{ep.podcast_title}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {customResult && (
            <div className="card p-6">
              <h2 className="text-sm font-medium mb-3">Custom Synthesis ({customResult.episode_count} episodes)</h2>
              <div className="text-sm leading-relaxed whitespace-pre-wrap">{customResult.briefing_text}</div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
