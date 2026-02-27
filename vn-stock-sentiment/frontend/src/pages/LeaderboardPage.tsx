import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getRankings } from '../api/client'
import { SentimentBadge, ScoreBar } from '../components/SentimentBadge'
import { ArrowUpRight, ArrowDownRight } from 'lucide-react'

const WINDOWS = ['1d', '7d', '30d'] as const
const TYPES = ['ticker', 'sector'] as const

export default function LeaderboardPage() {
  const [window, setWindow] = useState<'1d' | '7d' | '30d'>('1d')
  const [entityType, setEntityType] = useState<'ticker' | 'sector'>('ticker')
  const [order, setOrder] = useState<'bullish' | 'bearish'>('bullish')

  const { data, isLoading, error } = useQuery({
    queryKey: ['rankings', window, entityType, order],
    queryFn: () =>
      getRankings({ window, entity_type: entityType, top: 30, order }).then((r) => r.data),
  })

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Sentiment Leaderboard</h1>

      {/* Controls */}
      <div className="flex flex-wrap gap-4 mb-6">
        <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => setWindow(w)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                window === w ? 'bg-blue-600 text-white' : 'text-gray-400 hover:text-white'
              }`}
            >
              {w}
            </button>
          ))}
        </div>
        <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
          {TYPES.map((t) => (
            <button
              key={t}
              onClick={() => setEntityType(t)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors capitalize ${
                entityType === t ? 'bg-blue-600 text-white' : 'text-gray-400 hover:text-white'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
          <button
            onClick={() => setOrder('bullish')}
            className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              order === 'bullish' ? 'bg-green-700 text-white' : 'text-gray-400 hover:text-white'
            }`}
          >
            Top Bullish
          </button>
          <button
            onClick={() => setOrder('bearish')}
            className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              order === 'bearish' ? 'bg-red-700 text-white' : 'text-gray-400 hover:text-white'
            }`}
          >
            Top Bearish
          </button>
        </div>
      </div>

      {isLoading && <div className="text-gray-400 animate-pulse">Loading rankings...</div>}
      {error && <div className="text-red-400">Failed to load rankings.</div>}

      {data && data.length === 0 && (
        <div className="text-gray-500 text-center py-12">
          No ranking data yet. Use the CLI or click "Refresh Data" to fetch and score news.
        </div>
      )}

      {data && data.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-800 text-left">
                <th className="pb-3 pr-4 w-10">#</th>
                <th className="pb-3 pr-4">Symbol / Name</th>
                <th className="pb-3 pr-4">Signal</th>
                <th className="pb-3 pr-4 min-w-[180px]">Score</th>
                <th className="pb-3 pr-4 text-right">Articles</th>
                <th className="pb-3 pr-4 text-right text-green-400">Bull</th>
                <th className="pb-3 pr-4 text-right text-red-400">Bear</th>
                <th className="pb-3 text-right">Momentum</th>
              </tr>
            </thead>
            <tbody>
              {data.map((r, i) => (
                <tr
                  key={r.id}
                  className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors"
                >
                  <td className="py-3 pr-4 text-gray-500">{i + 1}</td>
                  <td className="py-3 pr-4 font-bold">
                    {entityType === 'ticker' ? (
                      <Link
                        to={`/tickers/${r.entity_label}`}
                        className="text-blue-400 hover:text-blue-300 flex items-center gap-1"
                      >
                        {r.entity_label}
                        <ArrowUpRight size={12} />
                      </Link>
                    ) : (
                      r.entity_label
                    )}
                  </td>
                  <td className="py-3 pr-4">
                    <SentimentBadge score={r.avg_score} size="sm" />
                  </td>
                  <td className="py-3 pr-4">
                    <ScoreBar score={r.avg_score} />
                  </td>
                  <td className="py-3 pr-4 text-right text-gray-300">{r.article_count}</td>
                  <td className="py-3 pr-4 text-right text-green-400">{r.bullish_count}</td>
                  <td className="py-3 pr-4 text-right text-red-400">{r.bearish_count}</td>
                  <td className="py-3 text-right">
                    {r.momentum != null ? (
                      <span
                        className={`flex items-center justify-end gap-0.5 font-mono text-xs ${
                          r.momentum > 0 ? 'text-green-400' : 'text-red-400'
                        }`}
                      >
                        {r.momentum > 0 ? <ArrowUpRight size={12} /> : <ArrowDownRight size={12} />}
                        {r.momentum >= 0 ? '+' : ''}{r.momentum.toFixed(3)}
                      </span>
                    ) : (
                      <span className="text-gray-600">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
