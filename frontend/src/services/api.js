const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(error.detail || `HTTP ${res.status}`)
  }
  if (res.status === 204) return null
  return res.json()
}

// Podcasts
export const fetchPodcasts = () => request('/podcasts')
export const createPodcast = (data) => request('/podcasts', { method: 'POST', body: JSON.stringify(data) })
export const updatePodcast = (id, data) => request(`/podcasts/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
export const deletePodcast = (id) => request(`/podcasts/${id}`, { method: 'DELETE' })

// Episodes
export const fetchEpisodes = (params = {}) => {
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => { if (v != null && v !== '') qs.set(k, v) })
  return request(`/episodes?${qs}`)
}
export const fetchEpisode = (id) => request(`/episodes/${id}`)
export const reanalyzeEpisode = (id) => request(`/episodes/${id}/reanalyze`, { method: 'POST' })

// Search
export const semanticSearch = (data) => request('/search', { method: 'POST', body: JSON.stringify(data) })

// Themes
export const fetchThemes = () => request('/themes')
export const fetchTheme = (id) => request(`/themes/${id}`)

// Synthesis
export const fetchWeeklySynthesis = () => request('/synthesis/weekly')
export const generateWeeklySynthesis = () => request('/synthesis/weekly/generate', { method: 'POST' })
export const createCustomSynthesis = (data) => request('/synthesis/custom', { method: 'POST', body: JSON.stringify(data) })

// Query
export const submitQuery = (data) => request('/query', { method: 'POST', body: JSON.stringify(data) })
export const fetchQueryHistory = () => request('/query/history')

// Pipeline
export const fetchPipelineStatus = () => request('/pipeline/status')
export const triggerPipelineRun = () => request('/pipeline/run', { method: 'POST' })

// ListenNotes
export const searchListenNotes = (q, offset = 0) => request(`/listennotes/search?q=${encodeURIComponent(q)}&offset=${offset}`)
