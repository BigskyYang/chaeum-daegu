import type { Dispatch } from 'react'
import { Booking } from './Booking'
import * as M from './model'
import { Month } from './Month'
import { Planner } from './Planner'
import { FORMS, useStore } from './store'
import type { Action, AppState } from './store'
import { Today } from './Today'
import { Icon, Toast } from './ui'

const TABS = [
  { name: '오늘 기록', icon: 'chat' },
  { name: '월간 보고', icon: 'doc' },
  { name: '빈 시간 활용', icon: 'calendar' },
  { name: '단체 예약', icon: 'door' },
]

const shortDate = (date: string) => (M.dateWord(date).length <= 2 ? M.dateWord(date) : `${Number(date.slice(5, 7))}/${Number(date.slice(8))}`)

interface Item {
  key: string
  label: string
  missing?: boolean
  pending?: boolean
  active?: boolean
  onPick?: () => void
}

/** 왼쪽 '최근': 답할 것을 먼저, 그다음 보고서와 지난 기록 */
function recent(state: AppState, dispatch: Dispatch<Action>): Item[] {
  const { demo, ui } = state
  const todo: Item[] = []
  const done: (Item & { date: string })[] = []
  for (let day = M.TODAY_INDEX; day >= 0; day--) {
    for (const s of M.sessionsOn(day)) {
      const st = M.sessionState(demo, s, ui.now)
      if (st === '아직') continue
      const label = `${s.program.name} · ${shortDate(s.date)}`
      if (st === '답 기다림') {
        const active = ui.check?.programId === s.program.id && ui.check.date === s.date
        todo.push({ key: s.date + s.program.id, label, missing: s.date < M.TODAY, active, onPick: () => (dispatch({ type: 'startCheck', programId: s.program.id, date: s.date }), dispatch({ type: 'tab', tab: 0 })) })
      }
    }
  }
  // 확인 대기: 이번 주 일정에 없는 날짜의 기록까지 일지에서 모은다
  for (const s of M.pendingSessions(demo)) {
    const active = ui.check?.programId === s.program.id && ui.check.date === s.date
    todo.push({ key: 'p' + s.date + s.program.id, label: `${s.program.name} · ${shortDate(s.date)}`, pending: true, active, onPick: () => (dispatch({ type: 'startCheck', programId: s.program.id, date: s.date }), dispatch({ type: 'tab', tab: 0 })) })
  }
  for (const r of demo.journal) if (r.date >= '2026-11-01' && r.date <= M.TODAY && r.status !== '확인 필요') done.push({ key: r.id, label: `${r.program} · ${shortDate(r.date)}`, date: r.date })
  done.sort((a, b) => b.date.localeCompare(a.date))
  const report: Item = { key: 'report', label: `${Number(M.REPORT_MONTH.slice(5))}월 보고서 초안`, active: ui.tab === 1, onPick: () => dispatch({ type: 'tab', tab: 1 }) }
  return [...todo, report, ...done].slice(0, 7)
}

export default function App() {
  const [state, dispatch] = useStore()
  const { demo, ui } = state
  // 메뉴 옆에 '지금 처리할 것'을 보여 준다
  const counts = [
    M.dueSessions(demo, ui.now).length + M.pendingSessions(demo).length,
    0,
    demo.requests.filter((r) => r.status === '담당자 확인 대기' || r.status === '조건 협의 중').length,
    demo.bookings.filter((b) => b.status === '승인 대기').length,
  ]
  const reportLeft = ui.report.finished.length < FORMS.length
  const startNew = () => {
    dispatch({ type: 'tab', tab: 0 })
    window.setTimeout(() => document.getElementById('say')?.focus(), 0)
  }
  return (
    <div className="app">
      <aside className="side">
        <div className="brand">
          <span className="logo" aria-hidden="true">
            채
          </span>
          <strong>채움</strong>
        </div>
        <button type="button" className="navbtn" onClick={startNew}>
          <Icon name="pen" size={20} />
          <span>새로 남기기</span>
        </button>
        <nav aria-label="업무 선택">
          {TABS.map((t, i) => (
            <button key={t.name} type="button" className="navbtn" aria-current={ui.tab === i ? 'page' : undefined} onClick={() => dispatch({ type: 'tab', tab: i })}>
              <Icon name={t.icon} size={20} />
              <span className="grow">{t.name}</span>
              {i === 1 ? reportLeft && <span className="dot" title="확인할 것 있음" /> : counts[i] > 0 && <span className="count">{counts[i]}</span>}
            </button>
          ))}
        </nav>
        <h2 className="recenthead">최근</h2>
        <ul className="recent">
          {recent(state, dispatch).map((x) => (
            <li key={x.key}>
              {x.onPick ? (
                <button type="button" className={x.active ? 'on' : undefined} onClick={x.onPick}>
                  <span className="grow">{x.label}</span>
                  {x.missing && <span className="miss">빠짐</span>}
                  {x.pending && <span className="miss">확인</span>}
                </button>
              ) : (
                <span className="past">{x.label}</span>
              )}
            </li>
          ))}
        </ul>
        <div className="who">
          <span className="avatar2" aria-hidden="true">
            평
          </span>
          <div className="grow">
            <strong>평리들마을 커뮤니티센터</strong>
            <span>시연용 · AI 연결 전</span>
          </div>
          <button type="button" className="round" aria-label="처음으로" title="처음으로" onClick={() => dispatch({ type: 'reset' })}>
            <Icon name="refresh" size={18} />
          </button>
        </div>
      </aside>
      <main className="main">
        {ui.tab === 0 && <Today state={state} dispatch={dispatch} />}
        {ui.tab === 1 && <Month state={state} dispatch={dispatch} />}
        {ui.tab === 2 && <Planner state={state} dispatch={dispatch} />}
        {ui.tab === 3 && <Booking state={state} dispatch={dispatch} />}
      </main>
      <Toast flash={ui.flash} />
    </div>
  )
}
