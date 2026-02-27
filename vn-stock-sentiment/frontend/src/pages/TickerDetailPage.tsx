import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { getTickerDetail, getTickerNews, getTickerTrend, getTickerScores } from '../api/client'
import { SentimentBadge, ScoreBar } from '../components/SentimentBadge'
import { ArrowLeft, ExternalLink } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

const TREND_WINDOWS = ['7d', '30d'] as const

export default function TickerDetailPage() {
  const { symbol } = useParams<{ symbol: string }>()
  const sym = symbol?.toUpperCase() ?? ''
  const [trendWindow, setTrendWindow] = useState<'7d' | '30d'>('7d')

  const { data: ticker } = useQuery({
    queryKey: ['ticker', sym],
    queryFn: () => getTickerDetail(sym).then((r) => r.data),
  })

  const { data: news } = useQuery({
    queryKey: ['ticker-news', sym],
    queryFn: () => getTickerNews(sym, 15).then((r) => r.data),
  })

  const { data: trend } = useQuery({
    queryKey: ['ticker-trend', sym, trendWindow],
    queryFn: () => getTickerTrend(sym, trendWindow).then((r) => r.data),
  })

  const { data: scores } = useQuery({
    queryKey: ['ticker-scores', sym],
    queryFn: () => getTickerScores(sym, 10).then((r) => r.data),
  })

  const latestScore = scores?.[0]

  return (
    <div className="max-w-5xl">
      <Link to="/tickers" className="flex items-center gap-1 text-gray-400 hover:text-white text-sm mb-6">
        <ArrowLeft size={14} /> All Tickers
      </Link>

      {/* Header */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <h1 className="text-4xl font-bold text-blue-400">{sym}</h1>
          {ticker && (
            <div className="text-gray-400 mt-1">
              {ticker.company_name}
              <span className="ml-2 text-xs text-gray-600 bg-gray-800 px-2 py-0.5 rounded">
                {ticker.exchange}
              </span>
            </div>
          )}
        </div>
        {latestScore && (
          <div className="text-right">
            <SentimentBadge score={latestScore.score} label={latestScore.label} />
            <div className="text-2xl font-mono font-bold mt-1 text-gray-200">
              {latestScore.score >= 0 ? '+' : ''}{latestScore.score.toFixed(3)}
            </div>
            <div className="text-xs text-gray-500 mt-1">Latest signal</div>
          </div>
        )}
      </div>

      {/* Trend Chart */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 mb-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-gray-200">Sentiment Trend</h2>
          <div className="flex gap-1 bg-gray-800 rounded-lg p-1">
            {TREND_WINDOWS.map((w) => (
              <button
                key={w}
                onClick={() => setTrendWindow(w)}
                className={`px-3 py-1 rounded-md text-xs font-medium transition-colors ${
                  trendWindow === w ? 'bg-blue-600 text-white' : 'text-gray-400 hover:text-white'
                }`}
              >
                {w}
              </button>
            ))}
          </div>
        </div>

        {!trend || trend.length === 0 ? (
          <div className="h-40 flex items-center justify-center text-gray-500 text-sm">
            No trend data available yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={trend} margin={{ top: 5, right: 10, bottom: 5, left: -20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <YAxis domain={[-1, 1]} tick={{ fill: '#9CA3AF', fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: 8 }}
                labelStyle={{ color: '#E5E7EB' }}
                itemStyle={{ color: '#60A5FA' }}
                formatter={(v: number) => [v.toFixed(3), 'Avg Score']}
              />
              <ReferenceLine y={0} stroke="#6B7280" strokeDasharray="4 4" />
              <Line
                type="monotone"
                dataKey="avg_score"
                stroke="#3B82F6"
                strokeWidth={2}
                dot={{ fill: '#3B82F6', r: 4 }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent News */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h2 className="font-semibold text-gray-200 mb-4">Recent News</h2>
          {!news || news.length === 0 ? (
            <div className="text-gray-500 text-sm">No news found for {sym}.</div>
          ) : (
            <div className="space-y-3">
              {news.map((a) => (
                <div key={a.id} className="border-b border-gray-800 pb-3 last:border-0 last:pb-0">
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      to={`/news/${a.id}`}
                      className="text-sm text-gray-300 hover:text-blue-300 leading-snug line-clamp-2"
                    >
                      {a.title}
                    </Link>
                    <a
                      href={a.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-600 hover:text-gray-400 flex-shrink-0"
                    >
                      <ExternalLink size={12} />
                    </a>
                  </div>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-xs text-gray-600">{a.source}</span>
                    {a.published_at && (
                      <span className="text-xs text-gray-600">
                        {formatDistanceToNow(new Date(a.published_at), { addSuffix: true })}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Scores */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h2 className="font-semibold text-gray-200 mb-4">Recent Sentiment Scores</h2>
          {!scores || scores.length === 0 ? (
            <div className="text-gray-500 text-sm">No scores yet.</div>
          ) : (
            <div className="space-y-3">
              {scores.map((s) => (
                <div key={s.id} className="border-b border-gray-800 pb-3 last:border-0 last:pb-0">
                  <div className="flex items-center gap-2 mb-1.5">
                    <SentimentBadge score={s.score} label={s.label} size="sm" />
                    <span className="text-xs text-gray-500">
                      {formatDistanceToNow(new Date(s.scored_at), { addSuffix: true })}
                    </span>
                  </div>
                  <ScoreBar score={s.score} />
                  {s.reasoning && (
                    <p className="mt-1.5 text-xs text-gray-500 line-clamp-2">{s.reasoning}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
