import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getTickers } from '../api/client'
import { Search, ArrowUpRight } from 'lucide-react'

export default function TickersListPage() {
  const [search, setSearch] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['tickers'],
    queryFn: () => getTickers().then((r) => r.data),
  })

  const filtered = data?.filter(
    (t) =>
      t.symbol.toLowerCase().includes(search.toLowerCase()) ||
      t.company_name.toLowerCase().includes(search.toLowerCase()),
  )

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Stock Tickers</h1>

      <div className="relative mb-6 max-w-sm">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search symbol or company..."
          className="w-full bg-gray-800 border border-gray-700 rounded-lg pl-9 pr-4 py-2 text-sm text-gray-200 placeholder:text-gray-500 focus:outline-none focus:border-blue-500"
        />
      </div>

      {isLoading && <div className="text-gray-400 animate-pulse">Loading tickers...</div>}

      {filtered && (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-3">
          {filtered.map((t) => (
            <Link
              key={t.id}
              to={`/tickers/${t.symbol}`}
              className="bg-gray-900 border border-gray-800 hover:border-blue-600 rounded-xl p-4 transition-colors group"
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-lg font-bold text-blue-400 group-hover:text-blue-300">
                  {t.symbol}
                </span>
                <ArrowUpRight size={14} className="text-gray-600 group-hover:text-blue-400" />
              </div>
              <div className="text-sm text-gray-400 truncate">{t.company_name}</div>
              <div className="text-xs text-gray-600 mt-1">{t.exchange}</div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
