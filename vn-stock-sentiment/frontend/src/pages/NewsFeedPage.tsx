import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getNews } from '../api/client'
import { SentimentBadge } from '../components/SentimentBadge'
import { formatDistanceToNow } from 'date-fns'
import { ExternalLink, ChevronLeft, ChevronRight } from 'lucide-react'

const SOURCES = ['', 'cafef', 'vnexpress', 'vietstock', 'tinnhanhchungkhoan', 'ndh']

export default function NewsFeedPage() {
  const [page, setPage] = useState(1)
  const [source, setSource] = useState('')
  const [scoredOnly, setScoredOnly] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['news', page, source, scoredOnly],
    queryFn: () =>
      getNews({
        page,
        page_size: 25,
        source: source || undefined,
        scored_only: scoredOnly || undefined,
      }).then((r) => r.data),
  })

  const totalPages = data ? Math.ceil(data.total / 25) : 1

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">News Feed</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-4 mb-6 items-center">
        <select
          value={source}
          onChange={(e) => { setSource(e.target.value); setPage(1) }}
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200"
        >
          {SOURCES.map((s) => (
            <option key={s} value={s}>{s || 'All Sources'}</option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
          <input
            type="checkbox"
            checked={scoredOnly}
            onChange={(e) => { setScoredOnly(e.target.checked); setPage(1) }}
            className="rounded"
          />
          Scored only
        </label>
        {data && (
          <span className="text-sm text-gray-500">{data.total} articles</span>
        )}
      </div>

      {isLoading && <div className="text-gray-400 animate-pulse">Loading news...</div>}

      {data && (
        <>
          <div className="space-y-3">
            {data.items.map((a) => (
              <div
                key={a.id}
                className="bg-gray-900 border border-gray-800 rounded-xl p-4 hover:border-gray-700 transition-colors"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1.5 flex-wrap">
                      <span className="text-xs font-medium bg-gray-800 text-gray-400 px-2 py-0.5 rounded uppercase tracking-wide">
                        {a.source}
                      </span>
                      {!a.is_scored && (
                        <span className="text-xs bg-orange-900/40 text-orange-400 px-2 py-0.5 rounded border border-orange-800">
                          Unscored
                        </span>
                      )}
                      {a.published_at && (
                        <span className="text-xs text-gray-500">
                          {formatDistanceToNow(new Date(a.published_at), { addSuffix: true })}
                        </span>
                      )}
                    </div>
                    <Link
                      to={`/news/${a.id}`}
                      className="text-white font-medium hover:text-blue-300 transition-colors leading-snug line-clamp-2"
                    >
                      {a.title}
                    </Link>
                    {a.summary && (
                      <p className="mt-1 text-sm text-gray-400 line-clamp-1">{a.summary}</p>
                    )}
                  </div>
                  <a
                    href={a.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-gray-600 hover:text-gray-400 flex-shrink-0 mt-1"
                  >
                    <ExternalLink size={14} />
                  </a>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-4 mt-8">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="flex items-center gap-1 px-3 py-2 bg-gray-800 rounded-lg text-sm disabled:opacity-40"
              >
                <ChevronLeft size={14} /> Prev
              </button>
              <span className="text-sm text-gray-400">
                Page {page} / {totalPages}
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="flex items-center gap-1 px-3 py-2 bg-gray-800 rounded-lg text-sm disabled:opacity-40"
              >
                Next <ChevronRight size={14} />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
