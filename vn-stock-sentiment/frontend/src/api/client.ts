import axios from 'axios'

export const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// ---- Types ----

export interface Ranking {
  id: number
  entity_type: 'ticker' | 'sector'
  entity_id: number
  entity_label: string
  window: string
  avg_score: number
  article_count: number
  bullish_count: number
  bearish_count: number
  neutral_count: number
  momentum: number | null
  computed_at: string
}

export interface NewsArticle {
  id: number
  url: string
  title: string
  summary: string | null
  source: string
  author: string | null
  published_at: string | null
  fetched_at: string
  is_scored: boolean
}

export interface SentimentScore {
  id: number
  article_id: number
  ticker_id: number | null
  sector_id: number | null
  score: number
  confidence: number
  label: 'bullish' | 'bearish' | 'neutral'
  reasoning: string | null
  tickers_mentioned: string[] | null
  sectors_mentioned: string[] | null
  llm_provider: string
  llm_model: string
  scored_at: string
}

export interface NewsArticleDetail extends NewsArticle {
  content: string | null
  sentiment_scores: SentimentScore[]
}

export interface Ticker {
  id: number
  symbol: string
  company_name: string
  exchange: string
  sector_id: number | null
  created_at: string
}

export interface Sector {
  id: number
  name: string
  name_vi: string
}

export interface TrendPoint {
  date: string
  avg_score: number
  article_count: number
}

export interface PaginatedResponse<T> {
  total: number
  page: number
  page_size: number
  items: T[]
}

// ---- API calls ----

export const getRankings = (params: {
  window?: string
  entity_type?: string
  top?: number
  order?: 'bullish' | 'bearish'
}) => apiClient.get<Ranking[]>('/rankings/leaderboard', { params })

export const getSectorHeatmap = (window = '7d') =>
  apiClient.get<Ranking[]>('/rankings/heatmap', { params: { window } })

export const getNews = (params: {
  page?: number
  page_size?: number
  source?: string
  scored_only?: boolean
}) => apiClient.get<PaginatedResponse<NewsArticle>>('/news', { params })

export const getArticleDetail = (id: number) =>
  apiClient.get<NewsArticleDetail>(`/news/${id}`)

export const getTickers = () => apiClient.get<Ticker[]>('/tickers')

export const getTickerDetail = (symbol: string) =>
  apiClient.get<Ticker>(`/tickers/${symbol}`)

export const getTickerNews = (symbol: string, limit = 20) =>
  apiClient.get<NewsArticle[]>(`/tickers/${symbol}/news`, { params: { limit } })

export const getTickerTrend = (symbol: string, window = '7d') =>
  apiClient.get<TrendPoint[]>(`/tickers/${symbol}/trend`, { params: { window } })

export const getTickerScores = (symbol: string, limit = 20) =>
  apiClient.get<SentimentScore[]>(`/tickers/${symbol}/scores`, { params: { limit } })

export const getSectors = () => apiClient.get<Sector[]>('/sectors')

export const getSectorTrend = (sectorId: number, window = '7d') =>
  apiClient.get<TrendPoint[]>(`/sectors/${sectorId}/trend`, { params: { window } })

export const triggerFetch = (source = 'all') =>
  apiClient.post('/tasks/fetch', null, { params: { source } })

export const triggerScore = () => apiClient.post('/tasks/score')

export const triggerAggregate = () => apiClient.post('/tasks/aggregate')
