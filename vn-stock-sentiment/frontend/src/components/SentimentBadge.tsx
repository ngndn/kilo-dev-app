import clsx from 'clsx'

interface Props {
  score: number
  label?: string
  size?: 'sm' | 'md'
}

export function SentimentBadge({ score, label, size = 'md' }: Props) {
  const derived = label ?? (score > 0.1 ? 'bullish' : score < -0.1 ? 'bearish' : 'neutral')
  const cls = clsx(
    'inline-flex items-center font-semibold rounded-full',
    size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm',
    derived === 'bullish' && 'bg-green-900/60 text-green-400 border border-green-700',
    derived === 'bearish' && 'bg-red-900/60 text-red-400 border border-red-700',
    derived === 'neutral' && 'bg-yellow-900/60 text-yellow-400 border border-yellow-700',
  )
  return <span className={cls}>{derived.toUpperCase()}</span>
}

export function ScoreBar({ score }: { score: number }) {
  const clamped = Math.max(-1, Math.min(1, score))
  const pct = ((clamped + 1) / 2) * 100
  const color = clamped > 0.1 ? 'bg-green-500' : clamped < -0.1 ? 'bg-red-500' : 'bg-yellow-500'

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden">
        <div
          className={clsx('h-full rounded-full transition-all', color)}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs font-mono w-14 text-right text-gray-400">
        {clamped >= 0 ? '+' : ''}{clamped.toFixed(3)}
      </span>
    </div>
  )
}
