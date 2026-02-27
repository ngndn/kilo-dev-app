import { Routes, Route } from 'react-router-dom'
import { Layout } from './components/Layout'
import LeaderboardPage from './pages/LeaderboardPage'
import HeatmapPage from './pages/HeatmapPage'
import NewsFeedPage from './pages/NewsFeedPage'
import NewsDetailPage from './pages/NewsDetailPage'
import TickersListPage from './pages/TickersListPage'
import TickerDetailPage from './pages/TickerDetailPage'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<LeaderboardPage />} />
        <Route path="/heatmap" element={<HeatmapPage />} />
        <Route path="/news" element={<NewsFeedPage />} />
        <Route path="/news/:id" element={<NewsDetailPage />} />
        <Route path="/tickers" element={<TickersListPage />} />
        <Route path="/tickers/:symbol" element={<TickerDetailPage />} />
      </Routes>
    </Layout>
  )
}
