import { Link, useLocation } from 'react-router-dom'
import { BarChart3, Newspaper, TrendingUp, Grid, RefreshCw } from 'lucide-react'
import clsx from 'clsx'
import { triggerFetch, triggerScore, triggerAggregate } from '../api/client'
import { useState } from 'react'

const NAV = [
  { to: '/', label: 'Leaderboard', icon: BarChart3 },
  { to: '/heatmap', label: 'Sector Heatmap', icon: Grid },
  { to: '/news', label: 'News Feed', icon: Newspaper },
  { to: '/tickers', label: 'Tickers', icon: TrendingUp },
]

export function Layout({ children }: { children: React.ReactNode }) {
  const loc = useLocation()
  const [loading, setLoading] = useState(false)

  const handleRefresh = async () => {
    setLoading(true)
    try {
      await triggerFetch()
      await triggerScore()
      await triggerAggregate()
      alert('Tasks dispatched! Results will appear after processing.')
    } catch {
      alert('Error dispatching tasks. Check if Celery worker is running.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-gray-900 border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <TrendingUp className="text-green-400" size={24} />
          <span className="text-xl font-bold tracking-tight">VN Stock Sentiment</span>
          <span className="text-xs text-gray-500 ml-1">Vietnam Stock Market AI Sentiment Agent</span>
        </div>
        <button
          onClick={handleRefresh}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-blue-700 hover:bg-blue-600 disabled:opacity-50 rounded-lg text-sm font-medium transition-colors"
        >
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
          {loading ? 'Dispatching...' : 'Refresh Data'}
        </button>
      </header>

      <div className="flex flex-1">
        {/* Sidebar */}
        <nav className="w-56 bg-gray-900 border-r border-gray-800 pt-6 flex flex-col gap-1 px-3">
          {NAV.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className={clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                loc.pathname === to
                  ? 'bg-blue-700 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800',
              )}
            >
              <Icon size={16} />
              {label}
            </Link>
          ))}
        </nav>

        {/* Main content */}
        <main className="flex-1 p-6 overflow-auto">{children}</main>
      </div>
    </div>
  )
}
