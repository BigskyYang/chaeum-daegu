import { useState } from 'react'
import type { Dispatch, FormEvent } from 'react'
import * as M from './model'
import type { Action, AppState } from './store'
import { Timetable } from './Timetable'
import { Icon, Pill, Stepper } from './ui'

function BookingForm({ slot, dispatch }: { slot: M.Slot; dispatch: Dispatch<Action> }) {
  const [purpose, setPurpose] = useState('○○지역아동센터 체험')
  const [people, setPeople] = useState('12')
  return (
    <form
      className="form"
      onSubmit={(e: FormEvent) => {
        e.preventDefault()
        dispatch({ type: 'book', people, purpose })
      }}
    >
      <p className="eyebrow">{M.slotLabel(slot)}</p>
      <label>
        <span>신청한 곳</span>
        <input className="line" required maxLength={100} value={purpose} onChange={(e) => setPurpose(e.target.value)} />
      </label>
      <label>
        <span>인원</span>
        <Stepper label="인원" value={people} onChange={setPeople} min={1} max={20} />
      </label>
      <button type="submit" className="btn primary">
        신청
      </button>
    </form>
  )
}

export function Booking({ state, dispatch }: { state: AppState; dispatch: Dispatch<Action> }) {
  const { demo, ui } = state
  const free = ui.selected && M.availability(demo, ui.selected, ui.now) === '신청 가능' ? ui.selected : null
  return (
    <>
      <header className="top">
        <h1>단체 예약</h1>
      </header>
      <div className="page cols">
        <div className="stack">
          <Timetable demo={demo} room={ui.room} now={ui.now} selected={ui.selected} mode="booking" onRoom={(room) => dispatch({ type: 'room', room })} onSelect={(slot) => dispatch({ type: 'slot', slot })} />
          {demo.bookings.length > 0 && (
            <section className="card" aria-label="운영자 확인">
              <h2>운영자 확인</h2>
              {demo.bookings.map((b) => (
                <article className="request" key={b.id}>
                  <header>
                    <h3>
                      {b.purpose} · {b.people}명
                    </h3>
                    <span className="sub">{M.slotLabel(b.slot)}</span>
                  </header>
                  {b.status === '승인 대기' ? (
                    <div className="replies">
                      <button type="button" className="btn primary" disabled={M.slotPassed(b.slot, ui.now)} onClick={() => dispatch({ type: 'decide', id: b.id, approved: true })}>
                        <Icon name="check" size={16} /> 승인
                      </button>
                      <button type="button" className="btn" onClick={() => dispatch({ type: 'decide', id: b.id, approved: false })}>
                        반려
                      </button>
                    </div>
                  ) : (
                    <Pill tone={b.status === '예약 확정' ? 'ok' : 'mute'}>{b.status}</Pill>
                  )}
                </article>
              ))}
            </section>
          )}
        </div>
        <div className="stack">
          <section className="card" aria-label="예약 신청">
            <h2>예약 신청</h2>
            {free ? (
              <BookingForm key={M.slotKey(free)} slot={free} dispatch={dispatch} />
            ) : (
              <div className="hint">
                <Icon name="plus" size={22} />
                <p>시간표에서 신청할 시간을 골라 주세요</p>
              </div>
            )}
          </section>
        </div>
      </div>
    </>
  )
}
