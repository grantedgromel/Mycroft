import { NavLink, Outlet } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { fetchPipelineStatus } from '../services/api'
import {
  Radio, List, Layers, FileText, Search, Activity, Rss
} from 'lucide-react'

const NAV_ITEMS = [
  { to: '/', label: 'Episodes', icon: List },
  { to: '/feeds', label: 'Feeds', icon: Rss },
  { to: '/themes', label: 'Themes', icon: Layers },
  { to: '/synthesis', label: 'Synthesis', icon: FileText },
  { to: '/query', label: 'Query', icon: Search },
  { to: '/pipeline', label: 'Pipeline', icon: Activity },
]

export default function Layout() {
  const [pipelineStatus, setPipelineStatus] = useState(null)

  useEffect(() => {
    const load = () => fetchPipelineStatus().then(setPipelineStatus).catch(() => {})
    load()
    const interval = setInterval(load, 30000)
    return () => clearInterval(interval)
  }, [])

  const activeCount = pipelineStatus
    ? pipelineStatus.episodes_downloading + pipelineStatus.episodes_transcribing + pipelineStatus.episodes_analyzing
    : 0

  return (
    <div className="min-h-screen flex">
      {/* Sidebar */}
      <aside className="w-56 bg-mycroft-surface border-r border-mycroft-border flex flex-col fixed h-full">
        <div className="p-4 border-b border-mycroft-border">
          <div className="flex items-center gap-2">
            <Radio className="w-5 h-5 text-mycroft-accent" />
            <h1 className="font-display font-bold text-lg tracking-tight">MYCROFT</h1>
          </div>
          <p className="text-[10px] font-mono text-mycroft-muted mt-1 uppercase tracking-widest">
            Podcast Intelligence
          </p>
        </div>

        <nav className="flex-1 py-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'text-mycroft-accent bg-mycroft-accent/5 border-r-2 border-mycroft-accent'
                    : 'text-mycroft-muted hover:text-mycroft-text hover:bg-mycroft-surface-hover'
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Pipeline status bar */}
        <div className="p-3 border-t border-mycroft-border">
          <div className="flex items-center justify-between text-[11px] font-mono">
            <span className="text-mycroft-muted">Pipeline</span>
            {activeCount > 0 ? (
              <span className="text-mycroft-warning flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-mycroft-warning animate-pulse" />
                {activeCount} active
              </span>
            ) : (
              <span className="text-mycroft-success flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-mycroft-success" />
                Idle
              </span>
            )}
          </div>
          {pipelineStatus && (
            <div className="mt-1.5 text-[10px] font-mono text-mycroft-muted">
              {pipelineStatus.episodes_complete} processed
              {pipelineStatus.episodes_failed > 0 && (
                <span className="text-mycroft-danger ml-2">
                  {pipelineStatus.episodes_failed} failed
                </span>
              )}
            </div>
          )}
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 ml-56">
        <Outlet />
      </main>
    </div>
  )
}
