import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import EpisodeFeed from './pages/EpisodeFeed'
import FeedManager from './pages/FeedManager'
import ThemesDashboard from './pages/ThemesDashboard'
import ThemeDetail from './pages/ThemeDetail'
import Synthesis from './pages/Synthesis'
import CorpusQuery from './pages/CorpusQuery'
import PipelineMonitor from './pages/PipelineMonitor'
import EpisodeView from './pages/EpisodeView'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<EpisodeFeed />} />
        <Route path="/feeds" element={<FeedManager />} />
        <Route path="/themes" element={<ThemesDashboard />} />
        <Route path="/themes/:id" element={<ThemeDetail />} />
        <Route path="/synthesis" element={<Synthesis />} />
        <Route path="/query" element={<CorpusQuery />} />
        <Route path="/pipeline" element={<PipelineMonitor />} />
        <Route path="/episodes/:id" element={<EpisodeView />} />
      </Route>
    </Routes>
  )
}
