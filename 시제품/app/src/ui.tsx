import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import type { Flash } from './store'

const PATHS: Record<string, string> = {
  chat: 'M4 5h16v11H9l-5 4z',
  doc: 'M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6',
  calendar: 'M4 5.5h16V20H4zM4 10h16M9 3v4M15 3v4',
  door: 'M6 21V4h10v17M4 21h16M13 12h.01',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  plus: 'M12 5v14M5 12h14',
  minus: 'M5 12h14',
  refresh: 'M20 12a8 8 0 1 1-2.6-5.9M20 4v5h-5',
  down: 'M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14',
  arrow: 'M5 12h14M13 6l6 6-6 6',
  back: 'M19 12H5M11 6l-6 6 6 6',
  pen: 'M4 20h4L19 9l-4-4L4 16z',
  mic: 'M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3',
  up: 'M12 19V5M5 12l7-7 7 7',
  x: 'M6 6l12 12M18 6L6 18',
  cookie: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM9 10h.01M14 9h.01M12 14h.01M15.5 13.5h.01',
}

export function Icon({ name, size = 18, weight = 2 }: { name: keyof typeof PATHS | string; size?: number; weight?: number }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={weight} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  )
}

export type Tone = 'ok' | 'wait' | 'mute' | 'info'

export function Pill({ tone = 'info', children }: { tone?: Tone; children: ReactNode }) {
  return <span className={'pill ' + tone}>{children}</span>
}

/** 누를 수 있는 선택지 묶음(둘 중 하나 고르기 등) */
export function Seg<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: readonly { value: T; label: string }[]; onChange: (v: T) => void }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => onChange(o.value)}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

/** 인원처럼 작은 수를 고르는 칸: − 수 + */
export function Stepper({ label, value, onChange, min = 0, max = 100 }: { label: string; value: string; onChange: (v: string) => void; min?: number; max?: number }) {
  const n = Number(value)
  const bump = (d: number) => onChange(String(Math.min(max, Math.max(min, (Number.isFinite(n) ? n : 0) + d))))
  return (
    <div className="stepper">
      <button type="button" aria-label={label + ' 줄이기'} onClick={() => bump(-1)}>
        <Icon name="minus" size={16} />
      </button>
      <input aria-label={label} type="number" inputMode="numeric" min={min} max={max} value={value} onChange={(e) => onChange(e.target.value)} />
      <button type="button" aria-label={label + ' 늘리기'} onClick={() => bump(1)}>
        <Icon name="plus" size={16} />
      </button>
    </div>
  )
}

/** 화면 아래에 잠깐 뜨는 알림 */
export function Toast({ flash }: { flash: Flash | null }) {
  const [shown, setShown] = useState<Flash | null>(null)
  useEffect(() => {
    if (!flash) return
    setShown(flash)
    const t = window.setTimeout(() => setShown(null), 3200)
    return () => window.clearTimeout(t)
  }, [flash])
  return (
    <div className="toast" role="status" aria-live="polite">
      {shown?.text}
    </div>
  )
}
