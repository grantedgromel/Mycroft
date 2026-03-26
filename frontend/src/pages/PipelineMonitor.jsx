import { useState, useEffect } from 'react'
import { fetchPipelineStatus, triggerPipelineRun, reanalyzeEpisode } from '../services/api'
import { Activity, Play, RefreshCw, AlertTriangle, CheckCircle, Clock } from 'lucide-react'

export default function PipelineMonitor() {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [triggering, setTriggering] = useState(false)

  const load = () => {
    fetchPipelineStatus().then(setStatus).catch(() => {}).finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 10000)
    return () => clearInterval(interval)
  }, [])

  const handleTrigger = async () => {
    setTriggering(true)
    try {
      await triggerPipelineRun()
      setTimeout(load, 2000)
    } catch (e) {
      console.error(e)
    } finally {
      setTriggering(false)
    }
  }

  const handleRetry = async (episodeId) => {
    await reanalyzeEpisode(episodeId)
    setTimeout(load, 2000)
  }

  if (loading) return <div className="p-6 text-mycroft-muted font-mono text-sm">Loading...</div>
  if (!status) return <div className="p-6 text-mycroft-muted font-mono text-sm">Unable to fetch pipeline status.</div>

  const stages = [
    { label: 'Discovered', count: status.episodes_discovered, color: 'text-mycroft-muted', icon: Clock },
    { label: 'Downloading', count: status.episodes_downloading, color: 'text-mycroft-accent', icon: Activity },
    { label: 'Transcribing', count: status.episodes_transcribing, color: 'text-mycroft-warning', icon: Activity },
    { label: 'Analyzing', count: status.episodes_analyzing, color: 'text-mycroft-warning', icon: Activity },
    { label: 'Complete', count: status.episodes_complete, color: 'text-mycroft-success', icon: CheckCircle },
    { label: 'Failed', count: status.episodes_failed, color: 'text-mycroft-danger', icon: AlertTriangle },
  ]

  return (
    <div className="p-6 max-w-5xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-display font-semibold">Pipeline Monitor</h1>
        <button className="btn-primary flex items-center gap-1.5" onClick={handleTrigger} disabled={triggering}>
          <Play className={`w-3.5 h-3.5 ${triggering ? 'animate-pulse' : ''}`} />
          {triggering ? 'Triggering...' : 'Run Pipeline'}
        </button>
      </div>

      {/* Status Grid */}
      <div className="grid grid-cols-6 gap-3 mb-6">
        {stages.map(({ label, count, color, icon: Icon }) => (
          <div key={label} className="card p-4 text-center">
            <Icon className={`w-5 h-5 mx-auto mb-2 ${color}`} />
            <div className={`text-2xl font-mono font-bold ${color}`}>{count}</div>
            <div className="text-[10px] font-mono text-mycroft-muted uppercase tracking-wide mt-1">{label}</div>
          </div>
        ))}
      </div>

      {/* Last Successful Run */}
      {status.last_successful_run && (
        <div className="card p-3 mb-4 flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-mycroft-success" />
          <span className="text-xs font-mono text-mycroft-muted">
            Last successful run:{' '}
            <span className="text-mycroft-text">
              {new Date(status.last_successful_run).toLocaleString()}
            </span>
          </span>
        </div>
      )}

      {/* Failures */}
      {status.failures?.length > 0 && (
        <div>
          <h2 className="text-xs font-mono text-mycroft-muted uppercase tracking-wide mb-3 flex items-center gap-2">
            <AlertTriangle className="w-3.5 h-3.5 text-mycroft-danger" />
            Recent Failures ({status.failures.length})
          </h2>
          <div className="space-y-2">
            {status.failures.map((f, i) => (
              <div key={i} className="card p-3 border-mycroft-danger/20">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium">{f.title}</p>
                    {f.error && (
                      <p className="text-xs text-mycroft-danger font-mono mt-1 line-clamp-2">{f.error}</p>
                    )}
                  </div>
                  <button
                    className="btn-ghost flex items-center gap-1 text-xs"
                    onClick={() => handleRetry(f.episode_id)}
                  >
                    <RefreshCw className="w-3 h-3" />
                    Retry
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
