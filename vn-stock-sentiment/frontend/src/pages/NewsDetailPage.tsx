import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getArticleDetail } from '../api/client'
import { SentimentBadge, ScoreBar } from '../components/SentimentBadge'
import { formatDistanceToNow } from 'date-fns'
import { ArrowLeft, ExternalLink } from 'lucide-react'

export default function NewsDetailPage() {
  const { id } = useParams<{ id: string }>()
  const articleId = Number(id)

  const { data, isLoading, error } = useQuery({
    queryKey: ['article', articleId],
    queryFn: () => getArticleDetail(articleId).then((r) => r.data),
  })

  if (isLoading) return <div className="text-gray-400 animate-pulse p-8">Loading article...</div>
  if (error || !data) return <div className="text-red-400 p-8">Article not found.</div>

  return (
    <div className="max-w-4xl">
      <Link to="/news" className="flex items-center gap-1 text-gray-400 hover:text-white text-sm mb-6">
        <ArrowLeft size={14} /> Back to News Feed
      </Link>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-6">
        <div className="flex items-center gap-2 mb-3 flex-wrap">
          <span className="text-xs font-medium bg-gray-800 text-gray-400 px-2 py-0.5 rounded uppercase">
            {data.source}
          </span>
          {data.published_at && (
            <span className="text-xs text-gray-500">
              {formatDistanceToNow(new Date(data.published_at), { addSuffix: true })}
            </span>
          )}
        </div>

        <h1 className="text-xl font-bold mb-3 leading-snug">{data.title}</h1>
        {data.author && <div className="text-sm text-gray-400 mb-3">By {data.author}</div>}
        {data.summary && (
          <p className="text-gray-300 mb-4 border-l-2 border-blue-600 pl-4 italic">{data.summary}</p>
        )}
        {data.content && (
          <div className="text-gray-400 text-sm leading-relaxed max-h-64 overflow-y-auto whitespace-pre-line">
            {data.content.slice(0, 2000)}{data.content.length > 2000 ? '…' : ''}
          </div>
        )}

        <a
          href={data.url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-4 inline-flex items-center gap-1.5 text-blue-400 hover:text-blue-300 text-sm"
        >
          Read full article <ExternalLink size={12} />
        </a>
      </div>

      {/* Sentiment Scores */}
      <h2 className="text-lg font-bold mb-4">Sentiment Analysis</h2>

      {data.sentiment_scores.length === 0 ? (
        <div className="text-gray-500">This article has not been scored yet.</div>
      ) : (
        <div className="space-y-3">
          {data.sentiment_scores.map((s) => (
            <div key={s.id} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <div className="flex items-center gap-3 mb-3 flex-wrap">
                <SentimentBadge score={s.score} label={s.label} />
                {s.ticker_id && (
                  <span className="text-xs bg-blue-900/40 text-blue-300 px-2 py-0.5 rounded border border-blue-800">
                    Ticker #{s.ticker_id}
                  </span>
                )}
                {s.sector_id && (
                  <span className="text-xs bg-purple-900/40 text-purple-300 px-2 py-0.5 rounded border border-purple-800">
                    Sector #{s.sector_id}
                  </span>
                )}
                <span className="text-xs text-gray-500 ml-auto">
                  {s.llm_provider}/{s.llm_model}
                </span>
              </div>
              <ScoreBar score={s.score} />
              <div className="mt-3 text-xs text-gray-500">
                Confidence: {(s.confidence * 100).toFixed(0)}%
              </div>
              {s.reasoning && (
                <p className="mt-2 text-sm text-gray-300 bg-gray-800/50 rounded-lg p-3">
                  {s.reasoning}
                </p>
              )}
              {s.tickers_mentioned && s.tickers_mentioned.length > 0 && (
                <div className="mt-2 flex gap-1.5 flex-wrap">
                  {s.tickers_mentioned.map((t) => (
                    <Link
                      key={t}
                      to={`/tickers/${t}`}
                      className="text-xs bg-yellow-900/30 text-yellow-400 px-2 py-0.5 rounded hover:bg-yellow-900/60"
                    >
                      {t}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
