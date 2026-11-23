import { useState } from 'react'
import type { Dispatch, FormEvent } from 'react'
import * as M from './model'
import { EVIDENCE } from './store'
import type { Action, AppState } from './store'
import { Timetable } from './Timetable'
import { Icon, Pill, Stepper } from './ui'

interface Props {
  state: AppState
  dispatch: Dispatch<Action>
}

export function CandidateCard({ c, onChoose }: { c: M.Candidate; onChoose: () => void }) {
  const rent = c.kind === '대관'
  return (
    <article className="candidate" title={c.why}>
      <Pill tone={rent ? 'ok' : 'wait'}>{rent ? '이번 주 가능' : '준비 2주'}</Pill>
      <h3>{c.name}</h3>
      <p className="sub">{c.short}</p>
      <button type="button" className="btn" onClick={onChoose}>
        {rent ? '대관 신청으로' : '협의 요청'} <Icon name="arrow" size={16} />
      </button>
    </article>
  )
}

function RequestForm({ slot, candidate, dispatch }: { slot: M.Slot; candidate: M.Candidate; dispatch: Dispatch<Action> }) {
  const [people, setPeople] = useState('12')
  const [note, setNote] = useState('')
  const date = M.isoDate(slot.day, candidate.lead)
  return (
    <section className="card" aria-label="협의 요청서">
      <button type="button" className="link" onClick={() => dispatch({ type: 'back' })}>
        <Icon name="back" size={16} /> 후보 다시 고르기
      </button>
      <h2>협의 요청</h2>
      <dl className="facts">
        <dt>프로그램</dt>
        <dd>{candidate.name}</dd>
        <dt>희망 일정</dt>
        <dd>
          {Number(date.slice(5, 7))}월 {Number(date.slice(8))}일 {M.TIMES[slot.time]}
        </dd>
        <dt>공간</dt>
        <dd>{slot.room}</dd>
        <dt>보낼 곳</dt>
        <dd>{candidate.source}</dd>
      </dl>
      <form
        className="form"
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          dispatch({ type: 'request', people, note })
        }}
      >
        <label>
          <span>희망 인원</span>
          <Stepper label="희망 인원" value={people} onChange={setPeople} min={1} max={20} />
        </label>
        <label>
          <span>덧붙일 말</span>
          <input className="line" value={note} onChange={(e) => setNote(e.target.value)} placeholder="선택" maxLength={200} />
        </label>
        <button type="submit" className="btn primary">
          요청 등록
        </button>
      </form>
    </section>
  )
}

const STEPS = ['요청', '회신', '조건', '모집', '개강']

export function RequestItem({ r, dispatch }: { r: M.ProgramRequest; dispatch: Dispatch<Action> }) {
  const done = M.CONDITIONS.filter((c) => r.checks[c]).length
  const now = r.status === '담당자 확인 대기' ? 1 : r.status === '조건 협의 중' ? 2 : r.status === '모집 준비 승인' ? 3 : -1
  return (
    <article className="request">
      <header>
        <h3>{r.candidate.name}</h3>
        <span className="sub">
          {Number(r.date.slice(5, 7))}/{Number(r.date.slice(8))} {M.TIMES[r.slot.time].split('–')[0]} · {r.slot.room} · {r.people}명
        </span>
      </header>
      {now < 0 ? (
        <Pill tone="mute">진행 어려움</Pill>
      ) : (
        <ol className="steps" aria-label="진행 단계">
          {STEPS.map((s, i) => (
            <li key={s} className={i < now ? 'done' : i === now ? 'now' : ''}>
              {i === 2 && now === 2 ? `조건 ${done}/${M.CONDITIONS.length}` : s}
            </li>
          ))}
        </ol>
      )}
      {r.status === '담당자 확인 대기' && (
        <div className="replies">
          <span className="sub">기관 회신</span>
          <button type="button" className="chip" onClick={() => dispatch({ type: 'reply', id: r.id, answer: 'yes' })}>
            협의 가능
          </button>
          <button type="button" className="chip quiet" onClick={() => dispatch({ type: 'reply', id: r.id, answer: 'decline' })}>
            어려움
          </button>
        </div>
      )}
      {r.status === '조건 협의 중' && (
        <>
          <div className="conds">
            {M.CONDITIONS.map((c) => (
              <label key={c} className={'cond' + (r.checks[c] ? ' on' : '')}>
                <input type="checkbox" checked={!!r.checks[c]} onChange={(e) => dispatch({ type: 'condition', id: r.id, condition: c, value: e.target.checked })} />
                {c}
              </label>
            ))}
          </div>
          <button type="button" className="btn primary" disabled={!M.canOpen(r)} onClick={() => dispatch({ type: 'approve', id: r.id })}>
            모집 준비 승인
          </button>
        </>
      )}
    </article>
  )
}

export function Planner({ state, dispatch }: Props) {
  const { demo, ui } = state
  const list = ui.selected ? M.candidates(ui.selected, EVIDENCE) : []
  const choice = ui.choice ? list.find((c) => c.id === ui.choice) : undefined
  return (
    <>
      <header className="top">
        <h1>빈 시간 활용</h1>
      </header>
      <div className="page cols">
        <div className="stack">
          <Timetable demo={demo} room={ui.room} now={ui.now} selected={ui.selected} mode="planner" onRoom={(room) => dispatch({ type: 'room', room })} onSelect={(slot) => dispatch({ type: 'slot', slot })} />
          {demo.requests.length > 0 && (
            <section className="card" aria-label="요청 진행 상황">
              <h2>요청 진행 상황</h2>
              {demo.requests.map((r) => (
                <RequestItem key={r.id} r={r} dispatch={dispatch} />
              ))}
            </section>
          )}
        </div>
        <div className="stack">
          {!ui.selected && (
            <section className="card hint" aria-label="안내">
              <Icon name="plus" size={22} />
              <p>시간표에서 빈칸을 골라 주세요</p>
            </section>
          )}
          {ui.selected && !choice && (
            <section className="card" aria-label="활용 후보">
              <p className="eyebrow">{M.slotLabel(ui.selected)}</p>
              <h2>이 시간에 열 후보</h2>
              {list.map((c) => (
                <CandidateCard key={c.id} c={c} onChoose={() => dispatch({ type: 'choose', id: c.id })} />
              ))}
            </section>
          )}
          {ui.selected && choice && <RequestForm key={M.slotKey(ui.selected) + choice.id} slot={ui.selected} candidate={choice} dispatch={dispatch} />}
        </div>
      </div>
    </>
  )
}
