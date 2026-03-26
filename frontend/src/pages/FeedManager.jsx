import { useState, useEffect } from 'react'
import { fetchPodcasts, createPodcast, updatePodcast, deletePodcast, searchListenNotes } from '../services/api'
import { Plus, Search, X, Trash2, Pause, Play } from 'lucide-react'

export default function FeedManager() {
  const [podcasts, setPodcasts] = useState([])
  const [loading, setLoading] = useState(true)
  const [showAdd, setShowAdd] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [editTags, setEditTags] = useState({})

  const load = () => {
    setLoading(true)
    fetchPodcasts().then(setPodcasts).catch(() => {}).finally(() => setLoading(false))
  }

  useEffect(load, [])

  const handleSearch = async () => {
    if (!searchQuery.trim()) return
    setSearching(true)
    try {
      const data = await searchListenNotes(searchQuery)
      setSearchResults(data.results || [])
    } catch (e) { console.error(e) }
    finally { setSearching(false) }
  }

  const handleSubscribe = async (result) => {
    try {
      await createPodcast({
        title: result.title,
        publisher: result.publisher,
        rss_url: result.rss_url,
        listennotes_id: result.id,
        description: result.description,
        image_url: result.image_url,
        category: [],
      })
      load()
      setSearchResults(sr => sr.filter(r => r.id !== result.id))
    } catch (e) {
      alert(e.message)
    }
  }

  const handleToggle = async (podcast) => {
    await updatePodcast(podcast.id, { active: !podcast.active })
    load()
  }

  const handleDelete = async (podcast) => {
    if (!confirm(`Unsubscribe from "${podcast.title}"?`)) return
    await deletePodcast(podcast.id)
    load()
  }

  const handleTagSave = async (podcast) => {
    const tags = (editTags[podcast.id] || '').split(',').map(t => t.trim()).filter(Boolean)
    await updatePodcast(podcast.id, { category: tags })
    setEditTags(et => { const next = { ...et }; delete next[podcast.id]; return next })
    load()
  }

  return (
    <div className="p-6 max-w-5xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-sans font-semibold">Feed Manager</h1>
        <button className="btn-primary flex items-center gap-1.5" onClick={() => setShowAdd(!showAdd)}>
          {showAdd ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
          {showAdd ? 'Close' : 'Add Podcast'}
        </button>
      </div>

      {/* Add Podcast Search */}
      {showAdd && (
        <div className="card p-4 mb-6">
          <div className="flex gap-2 mb-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
              <input
                className="input pl-9"
                placeholder="Search podcasts on ListenNotes..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleSearch()}
              />
            </div>
            <button className="btn-primary" onClick={handleSearch} disabled={searching}>
              {searching ? 'Searching...' : 'Search'}
            </button>
          </div>
          {searchResults.length > 0 && (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {searchResults.map(r => (
                <div key={r.id} className="flex items-center gap-3 p-3 bg-background rounded-md">
                  {r.image_url && (
                    <img src={r.image_url} alt="" className="w-10 h-10 rounded object-cover flex-shrink-0" />
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{r.title}</p>
                    <p className="text-xs text-muted-foreground truncate">{r.publisher} · {r.total_episodes} episodes</p>
                  </div>
                  <button className="btn-primary text-xs" onClick={() => handleSubscribe(r)}>Subscribe</button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Podcast List */}
      {loading ? (
        <div className="text-muted-foreground text-sm font-mono py-12 text-center">Loading...</div>
      ) : podcasts.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-muted-foreground text-sm">No podcasts subscribed.</p>
          <p className="text-muted-foreground/60 text-xs mt-1">Click "Add Podcast" to search and subscribe.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {podcasts.map(p => (
            <div key={p.id} className="card p-4">
              <div className="flex items-center gap-4">
                {p.image_url && (
                  <img src={p.image_url} alt="" className="w-12 h-12 rounded object-cover flex-shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-medium truncate">{p.title}</h3>
                    {!p.active && <span className="tag-muted">paused</span>}
                  </div>
                  <p className="text-xs text-muted-foreground">{p.publisher} · {p.episode_count} episodes</p>

                  {/* Tags */}
                  <div className="flex items-center gap-1.5 mt-1.5">
                    {editTags[p.id] !== undefined ? (
                      <div className="flex items-center gap-1">
                        <input
                          className="input w-48 text-xs"
                          placeholder="tag1, tag2, ..."
                          value={editTags[p.id]}
                          onChange={e => setEditTags(et => ({ ...et, [p.id]: e.target.value }))}
                          onKeyDown={e => e.key === 'Enter' && handleTagSave(p)}
                        />
                        <button className="btn-ghost text-xs" onClick={() => handleTagSave(p)}>Save</button>
                      </div>
                    ) : (
                      <>
                        {p.category?.map(c => <span key={c} className="tag">{c}</span>)}
                        <button
                          className="text-[10px] text-muted-foreground hover:text-foreground"
                          onClick={() => setEditTags(et => ({ ...et, [p.id]: (p.category || []).join(', ') }))}
                        >
                          {p.category?.length ? 'edit tags' : '+ add tags'}
                        </button>
                      </>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-1">
                  <button className="btn-ghost" onClick={() => handleToggle(p)} title={p.active ? 'Pause' : 'Resume'}>
                    {p.active ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                  </button>
                  <button className="btn-ghost text-destructive hover:text-destructive" onClick={() => handleDelete(p)} title="Unsubscribe">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
