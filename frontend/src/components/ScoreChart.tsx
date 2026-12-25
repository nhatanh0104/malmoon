import { useState } from 'react'
import type { Stats } from '../api'

type Point = Stats['timeline'][number]

const W = 640
const H = 220
const PAD = { top: 12, right: 16, bottom: 28, left: 36 }

/** Daily average pronunciation score, fixed 0–100 axis, crosshair + tooltip on hover. */
export function ScoreChart({ data, kind }: { data: Point[]; kind: Stats['score_kind'] }) {
  const [hover, setHover] = useState<number | null>(null)
  const iw = W - PAD.left - PAD.right
  const ih = H - PAD.top - PAD.bottom
  const x = (i: number) => PAD.left + (data.length === 1 ? iw / 2 : (i / (data.length - 1)) * iw)
  const y = (v: number) => PAD.top + ih - (v / 100) * ih
  const path = data.map((d, i) => `${i ? 'L' : 'M'}${x(i)},${y(d.pron)}`).join(' ')
  const labelEvery = Math.max(1, Math.ceil(data.length / 6))

  function onMove(e: React.PointerEvent<SVGRectElement>) {
    const box = e.currentTarget.getBoundingClientRect()
    const px = ((e.clientX - box.left) / box.width) * iw
    const i = data.length === 1 ? 0 : Math.round((px / iw) * (data.length - 1))
    setHover(Math.max(0, Math.min(data.length - 1, i)))
  }

  const h = hover !== null ? data[hover] : null
  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={kind === 'azure' ? 'Average pronunciation score per day' : 'Average percent understood per day'}>
        {[0, 50, 100].map((t) => (
          <g key={t}>
            <line className="grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
            <text className="axis" x={PAD.left - 8} y={y(t)} textAnchor="end" dominantBaseline="middle">{t}</text>
          </g>
        ))}
        {data.map((d, i) =>
          i % labelEvery === 0 || i === data.length - 1 ? (
            <text key={d.day} className="axis" x={x(i)} y={H - 8} textAnchor="middle">{d.day.slice(5)}</text>
          ) : null,
        )}
        {h && hover !== null && <line className="crosshair" x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={PAD.top + ih} />}
        <path className="series" d={path} />
        {data.map((d, i) => (
          <circle key={d.day} className="marker" cx={x(i)} cy={y(d.pron)} r={hover === i ? 5.5 : 4} />
        ))}
        <rect
          x={PAD.left}
          y={PAD.top}
          width={iw}
          height={ih}
          fill="transparent"
          onPointerMove={onMove}
          onPointerLeave={() => setHover(null)}
        />
      </svg>
      {h && hover !== null && (
        <div className="tooltip" style={{ left: `${(x(hover) / W) * 100}%`, top: `${(y(h.pron) / H) * 100}%` }}>
          <strong>{h.day}</strong>
          <div>{kind === 'azure' ? `Overall ${h.pron}` : `${h.pron}% understood`}</div>
          {kind === 'azure' && <div className="muted">Accuracy {h.accuracy} · Fluency {h.fluency}</div>}
          <div className="muted">{h.attempts} attempt{h.attempts === 1 ? '' : 's'}</div>
        </div>
      )}
    </div>
  )
}
