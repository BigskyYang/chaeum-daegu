import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Icon } from './ui'

/** 대화 칸. 새 말이 생기면 맨 아래(가장 최근 질문)로 내려간다 */
export function Thread({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current
    if (el && typeof el.scrollTo === 'function') el.scrollTo({ top: el.scrollHeight })
  })
  return (
    <div className="thread" ref={ref}>
      {children}
    </div>
  )
}

/** 똑똑의 말(말풍선 없이 글로) */
export function Bot({ children }: { children: ReactNode }) {
  return (
    <div className="turn bot">
      <span className="avatar" aria-hidden="true">
        똑
      </span>
      <div className="body">{children}</div>
    </div>
  )
}

/** 운영자의 말(오른쪽 회색 말풍선) */
export function Me({ children }: { children: ReactNode }) {
  return (
    <div className="turn me">
      <p className="bubble">{children}</p>
    </div>
  )
}

export interface Choice {
  label: ReactNode
  /** 누를 때 할 일 */
  onPick: () => void
  /** 먼저 고를 만한 답(굵은 테두리) */
  strong?: boolean
  /** 건너뛰기처럼 옅게 보일 답 */
  quiet?: boolean
  name?: string
}

/** 둥근 선택 단추 묶음 */
export function Chips({ items, label }: { items: Choice[]; label?: string }) {
  return (
    <div className="chips" role="group" aria-label={label}>
      {items.map((c, i) => (
        <button key={i} type="button" aria-label={c.name} className={'chip' + (c.strong ? ' strong' : '') + (c.quiet ? ' quiet' : '')} onClick={c.onPick}>
          {c.label}
        </button>
      ))}
    </div>
  )
}

/** 아래쪽 둥근 입력칸. 보낸 뒤 비우려면 바깥에서 key를 바꾼다. */
export function Composer({ id, placeholder, onSend, onMic }: { id: string; placeholder: string; onSend: (text: string) => void; onMic: () => void }) {
  const [text, setText] = useState('')
  return (
    <form
      className="composer"
      onSubmit={(e: FormEvent) => {
        e.preventDefault()
        if (text.trim()) onSend(text)
      }}
    >
      <label htmlFor={id} className="sr">
        똑똑에게 남기기
      </label>
      <input id={id} value={text} onChange={(e) => setText(e.target.value)} placeholder={placeholder} maxLength={200} autoComplete="off" />
      <button type="button" className="round" aria-label="말로 남기기" onClick={onMic}>
        <Icon name="mic" size={22} />
      </button>
      <button type="submit" className="round send" aria-label="보내기" disabled={!text.trim()}>
        <Icon name="up" size={20} weight={2.4} />
      </button>
    </form>
  )
}
