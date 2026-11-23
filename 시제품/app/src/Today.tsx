import { useState } from 'react'
import type { Dispatch, FormEvent } from 'react'
import { Bot, Chips, Composer, Me, Thread } from './chat'
import * as M from './model'
import { CLOCKS } from './store'
import type { Action, AppState } from './store'
import { Icon, Stepper } from './ui'

interface Props {
  state: AppState
  dispatch: Dispatch<Action>
}

/** 받침에 따라 을/를을 붙인다 */
const eul = (word: string) => {
  const code = word.charCodeAt(word.length - 1) - 0xac00
  return word + (code >= 0 && code <= 11171 && code % 28 !== 0 ? '을' : '를')
}

export const MIC_NOTE = '음성 입력은 아직 연결하지 않았어요.'

/** 일정 카드: 무엇을, 언제, 어느 단체가 */
export function SessionCard({ s }: { s: M.Session }) {
  return (
    <div className="session">
      <span className="sicon">
        <Icon name="cookie" size={24} weight={1.8} />
      </span>
      <div>
        <strong>{s.program.name}</strong>
        <span className="sub">
          {s.program.start}–{s.program.end} · {s.group ?? '주민 정기 모임'}
          {s.reserved ? ` · 예약 ${s.reserved}명` : ''}
        </span>
      </div>
    </div>
  )
}

/** 지금 질문에 답하는 단추와 칸 */
function Reply({ q, dispatch }: { q: M.Question; dispatch: Dispatch<Action> }) {
  const [direct, setDirect] = useState(q.input === 'number' && q.options.length === 0)
  const [num, setNum] = useState(String(parseInt(q.options[0] ?? '', 10) || 10))
  const [text, setText] = useState('')
  const send = (value: string) => dispatch({ type: 'answer', value })
  if (q.step === 'confirm') {
    return (
      <Chips
        items={[
          { label: <><Icon name="check" size={18} /> 저장</>, name: '저장', strong: true, onPick: () => dispatch({ type: 'saveCheck' }) },
          { label: '다시 답하기', onPick: () => dispatch({ type: 'restartCheck' }) },
        ]}
      />
    )
  }
  if (q.input === 'number') {
    return (
      <>
        <Chips
          label="인원 고르기"
          items={[...q.options.map((o, i) => ({ label: o, strong: i === 0, onPick: () => send(o) })), { label: M.DIRECT, onPick: () => setDirect(!direct) }]}
        />
        {direct && (
          <form
            className="inline"
            onSubmit={(e: FormEvent) => {
              e.preventDefault()
              send(num)
            }}
          >
            <Stepper label="다른 인원" value={num} onChange={setNum} />
            <button type="submit" className="chip strong">
              이 인원으로
            </button>
          </form>
        )}
      </>
    )
  }
  if (q.input === 'text') {
    return (
      <form
        className="inline"
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          send(text)
        }}
      >
        <input className="line" aria-label="짧게 적기" autoFocus value={text} onChange={(e) => setText(e.target.value)} maxLength={200} />
        <button type="submit" className="chip strong" disabled={!text.trim()}>
          남기기
        </button>
        <button type="button" className="chip quiet" onClick={() => send(M.SKIP)}>
          {M.SKIP}
        </button>
      </form>
    )
  }
  return <Chips items={q.options.map((o) => ({ label: o, quiet: o === M.SKIP || o === '없어요', onPick: () => send(o) }))} />
}

/** 한 일정에 대해 똑똑이 묻고 운영자가 답한 대화 */
export function CheckThread({ state, dispatch }: Props) {
  const { demo, ui } = state
  const c = ui.check
  if (!c) return null
  const s = M.sessionOf(demo, c)
  const q = M.question(demo, c)
  const lines = M.transcript(demo, c).slice(1)
  const rec = q.step === 'confirm' ? M.checkRecord(demo, c) : null
  const key = q.step + lines.length
  return (
    <>
      <p className="stamp">{c.date === M.TODAY ? M.clockLabel(M.askTime(s.program)) : M.dateLabel(c.date)}</p>
      <Bot>
        <p className="lead">{M.intro(demo, c)}</p>
        <SessionCard s={s} />
        <p>잘 끝났나요?</p>
        {q.step === 'held' && (
          <>
            <Reply key={key} q={q} dispatch={dispatch} />
            <span className="need">꼭 답할 질문 2개 중 1번째</span>
          </>
        )}
      </Bot>
      {lines.map((l, i) =>
        l.from === 'me' ? (
          <Me key={i}>{l.text}</Me>
        ) : (
          <Bot key={i}>
            <p>{l.text}</p>
          </Bot>
        ),
      )}
      {q.step !== 'held' && (
        <Bot>
          <p>{q.text}</p>
          {rec && (
            <p className="recline">
              <strong>{rec.program}</strong> {M.dateLabel(rec.date)} · {M.recordLine(rec)}
            </p>
          )}
          <Reply key={key} q={q} dispatch={dispatch} />
          {q.step === 'count' && <span className="need">꼭 답할 질문 2개 중 2번째</span>}
        </Bot>
      )}
    </>
  )
}

/** 글로 남긴 말을 읽은 기록 초안 */
function DraftTurns({ state, dispatch }: Props) {
  const d = state.ui.draft!
  const [count, setCount] = useState(String(d.count ?? ''))
  // 같은 날짜·프로그램의 기록이 이미 있으면 보여 준다(고쳐 저장해도 메모는 남는다)
  const existing = state.demo.journal.find((r) => r.date === d.date && r.program === d.program)
  return (
    <>
      <Me>{state.ui.said}</Me>
      <Bot>
        <p>이렇게 읽었어요.</p>
        <div className="reccard" aria-label="기록 초안">
          <strong>{d.program}</strong>
          <span className="sub">
            {M.dateLabel(d.date)}
            {d.group ? ` · ${d.group}` : ''} · {d.status}
          </span>
        </div>
        {existing && (
          <p className="sub">
            지금 기록: {M.recordLine(existing)}
          </p>
        )}
        {d.ask && <p className="warnline">{d.ask}</p>}
        {d.status === '확인 필요' ? (
          <Chips
            items={[
              { label: '쉬었어요', strong: true, onPick: () => dispatch({ type: 'resolveDraft', status: '휴강' }) },
              { label: '확인 대기로 저장', onPick: () => dispatch({ type: 'saveDraft' }) },
            ]}
          />
        ) : (
          <form
            className="inline"
            onSubmit={(e: FormEvent) => {
              e.preventDefault()
              dispatch({ type: 'saveDraft', count })
            }}
          >
            {d.status === '진행' && <Stepper label="읽은 인원" value={count} onChange={setCount} />}
            <button type="submit" className="chip strong">
              <Icon name="check" size={18} /> 저장
            </button>
            <button type="button" className="chip" onClick={() => dispatch({ type: 'cancelDraft' })}>
              취소
            </button>
          </form>
        )}
      </Bot>
    </>
  )
}

/** 저장한 기록 */
function SavedTurns({ state }: { state: AppState }) {
  return (
    <>
      {state.ui.saved.map((x, i) => (
        <Bot key={i}>
          <p className="okline">
            <Icon name="check" size={18} weight={2.6} /> 기록했어요
          </p>
          <p className="sub">
            {M.dateWord(x.date) === '오늘' ? '' : M.dateWord(x.date) + ' '}
            {x.program} · {x.line}
          </p>
        </Bot>
      ))}
    </>
  )
}

/** 오른쪽: 답한 내용이 어떻게 기록되는지 */
export function Preview({ state }: { state: AppState }) {
  const { demo, ui } = state
  const c = ui.check
  if (!c) return null
  const s = M.sessionOf(demo, c)
  const r = c.held ? M.checkRecord(demo, c) : null
  const wait = <span className="wait">답을 기다려요</span>
  return (
    <section className="preview" aria-label="이렇게 기록돼요">
      <header>
        <h2>이렇게 기록돼요</h2>
        <span className="tag">저장 전</span>
      </header>
      <dl>
        <dt>날짜</dt>
        <dd>{M.dateLabel(c.date)}</dd>
        <dt>{s.program.kind === '단체 체험' ? '체험' : '모임'}</dt>
        <dd>{s.program.name}</dd>
        {s.group && (
          <>
            <dt>단체</dt>
            <dd>{s.group}</dd>
          </>
        )}
        <dt>진행</dt>
        <dd>
          {!c.held ? (
            wait
          ) : c.held === '진행' ? (
            <span className="ok">
              <Icon name="check" size={16} weight={2.6} />
              진행함
            </span>
          ) : (
            '못 함'
          )}
        </dd>
        <dt>인원</dt>
        <dd>{c.held === '휴강' ? '—' : c.count !== undefined ? `${c.count}명` : wait}</dd>
        <dt>남길 일</dt>
        <dd>{r?.note || '—'}</dd>
      </dl>
    </section>
  )
}

/** 오른쪽: 오늘 아직 끝나지 않은 일정 */
function Upcoming({ state }: { state: AppState }) {
  const list = M.sessionsOn(M.TODAY_INDEX).filter((s) => M.sessionState(state.demo, s, state.ui.now) === '아직')
  if (list.length === 0) return null
  return (
    <section className="upcoming" aria-label="오늘 남은 일정">
      <h2>오늘 남은 일정</h2>
      <ul>
        {list.map((s) => (
          <li key={s.program.id}>
            <span className="time">{s.program.start}</span>
            <div>
              <strong>{s.program.name}</strong>
              <span className="sub">
                {s.group ?? '주민 정기 모임'} · {M.clockLabel(M.askTime(s.program))}에 물어봐요
              </span>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

export function Today({ state, dispatch }: Props) {
  const { demo, ui } = state
  const next = M.sessionsOn(M.TODAY_INDEX).find((s) => M.sessionState(demo, s, ui.now) === '아직')
  return (
    <>
      <header className="top">
        <h1>오늘 기록</h1>
        <label className="clock">
          <span>{M.dateLabel(M.TODAY)}</span>
          <select aria-label="지금 시각" value={ui.now} onChange={(e) => dispatch({ type: 'now', now: e.target.value })}>
            {CLOCKS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </label>
      </header>
      <div className="split">
        <section className="chatcol" aria-label="똑똑과의 대화">
          <Thread>
            <SavedTurns state={state} />
            {ui.check ? (
              <CheckThread state={state} dispatch={dispatch} />
            ) : (
              <Bot>
                <p className="lead">지금은 물어볼 것이 없어요.</p>
                {next && (
                  <p>
                    {M.clockLabel(M.askTime(next.program))}에 {eul(next.program.name)} 물어볼게요.
                  </p>
                )}
              </Bot>
            )}
            {ui.draft && <DraftTurns key={ui.draftSeq} state={state} dispatch={dispatch} />}
          </Thread>
          <Composer key={ui.sent} id="say" placeholder="말이나 글로 남겨도 돼요" onSend={(text) => dispatch({ type: 'say', text })} onMic={() => dispatch({ type: 'flash', text: MIC_NOTE })} />
        </section>
        <aside className="panel">
          <Preview state={state} />
          <Upcoming state={state} />
        </aside>
      </div>
    </>
  )
}
