import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getSectorHeatmap } from '../api/client'
import clsx from 'clsx'

function scoreToColor(score: number): string {
  if (score >= 0.5) return 'bg-green-700'
  if (score >= 0.2) return 'bg-green-800'
  if (score >= 0.1) return 'bg-green-900'
  if (score > -0.1) return 'bg-gray-700'
  if (score > -0.2) return 'bg-red-900'
  if (score > -0.5) return 'bg-red-800'
  return 'bg-red-700'
}

function scoreToText(score: number): string {
  if (score > 0.1) return 'text-green-300'
  if (score < -0.1) return 'text-red-300'
  return 'text-yellow-300'
}

const WINDOWS = ['1d', '7d', '30d'] as const

export default function HeatmapPage() {
  const [window, setWindow] = useState<'1d' | '7d' | '30d'>('7d')

  const { data, isLoading } = useQuery({
    queryKey: ['heatmap', window],
    queryFn: () => getSectorHeatmap(window).then((r) => r.data),
  })

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Sector Sentiment Heatmap</h1>

      <div className="flex gap-1 bg-gray-800 rounded-lg p-1 w-fit mb-8">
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

      {isLoading && <div className="text-gray-400 animate-pulse">Loading heatmap...</div>}

      {data && data.length === 0 && (
        <div className="text-gray-500 text-center py-12">
          No sector data yet. Run aggregation first.
        </div>
      )}

      {data && data.length > 0 && (
        <>
          {/* Legend */}
          <div className="flex items-center gap-4 mb-6 text-xs text-gray-400">
            <span>Sentiment:</span>
            {[
              { label: 'Very Bullish', cls: 'bg-green-700' },
              { label: 'Bullish', cls: 'bg-green-800' },
              { label: 'Neutral', cls: 'bg-gray-700' },
              { label: 'Bearish', cls: 'bg-red-800' },
              { label: 'Very Bearish', cls: 'bg-red-700' },
            ].map(({ label, cls }) => (
              <div key={label} className="flex items-center gap-1.5">
                <div className={clsx('w-4 h-4 rounded', cls)} />
                <span>{label}</span>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
            {data.map((r) => (
              <div
                key={r.id}
                className={clsx(
                  'rounded-xl p-4 flex flex-col gap-2 border border-white/5',
                  scoreToColor(r.avg_score),
                )}
              >
                <div className="font-bold text-base truncate">{r.entity_label}</div>
                <div className={clsx('text-2xl font-mono font-bold', scoreToText(r.avg_score))}>
                  {r.avg_score >= 0 ? '+' : ''}{r.avg_score.toFixed(3)}
                </div>
                <div className="text-xs text-gray-300 flex justify-between">
                  <span>{r.article_count} articles</span>
                  {r.momentum != null && (
                    <span className={r.momentum > 0 ? 'text-green-300' : 'text-red-300'}>
                      {r.momentum >= 0 ? '▲' : '▼'} {Math.abs(r.momentum).toFixed(2)}
                    </span>
                  )}
                </div>
                <div className="flex gap-2 text-xs">
                  <span className="text-green-400">{r.bullish_count}↑</span>
                  <span className="text-yellow-400">{r.neutral_count}→</span>
                  <span className="text-red-400">{r.bearish_count}↓</span>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
