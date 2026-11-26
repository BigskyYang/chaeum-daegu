import { useState } from 'react'
import type { Dispatch, FormEvent, ReactNode } from 'react'
import { Bot, Chips, Composer, Me, Thread } from './chat'
import * as M from './model'
import * as R from './report'
import { FORMS, reportStatus } from './store'
import type { Action, AppState } from './store'
import { CheckThread, MIC_NOTE } from './Today'
import { Icon } from './ui'

interface Props {
  state: AppState
  dispatch: Dispatch<Action>
}

const MONTH_NAME = `${Number(M.REPORT_MONTH.slice(5))}월`

function download(text: string, form: string) {
  if (typeof URL.createObjectURL !== 'function') return
  const url = URL.createObjectURL(new Blob(['﻿' + text], { type: 'text/plain;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url
  a.download = `채움_${M.REPORT_MONTH}_${form.replace(/\s+/g, '')}_초안.txt`
  a.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function Stats({ s }: { s: M.Summary }) {
  const items: [string, number, string][] = [
    ['진행', s.sessions, '회'],
    ['참석 연인원', s.people, '명'],
    ['방문 단체', s.groups, '곳'],
    ['휴강', s.cancel, '회'],
  ]
  return (
    <div className="stats">
      {items.map(([k, v, u]) => (
        <div key={k} className="stat">
          <span>{k}</span>
          <strong>
            {v}
            <small>{u}</small>
          </strong>
        </div>
      ))}
    </div>
  )
}

export function ProgramTable({ s, compact }: { s: M.Summary; compact?: boolean }) {
  return (
    <div className="tablewrap">
      <table className="grid">
        <thead>
          <tr>
            <th>프로그램</th>
            {!compact && <th>구분</th>}
            <th className="num">진행</th>
            <th className="num">참석 연인원</th>
            <th className="num">휴강</th>
            <th className="num">확인 대기</th>
          </tr>
        </thead>
        <tbody>
          {s.byProgram.map((p) => (
            <tr key={p.name}>
              <td>{p.name}</td>
              {!compact && <td className="sub">{p.kind}</td>}
              <td className="num">{p.done}</td>
              <td className="num">{p.people}</td>
              <td className="num">{p.off}</td>
              <td className={'num' + (p.pending ? ' amber' : '')}>{p.pending}</td>
            </tr>
          ))}
          <tr className="total">
            <td>합계</td>
            {!compact && <td />}
            <td className="num">{s.sessions}</td>
            <td className="num">{s.people}</td>
            <td className="num">{s.cancel}</td>
            <td className="num">{s.pending}</td>
          </tr>
        </tbody>
      </table>
    </div>
  )
}

/** 사업별 합계. 보고서는 사업마다 따로 내므로, 일정에 붙여 둔 사업 구분으로 같은 기록을 다시 모은다 */
export function ProjectTable({ s, compact }: { s: M.Summary; compact?: boolean }) {
  return (
    <div className="tablewrap">
      <table className="grid">
        <thead>
          <tr>
            <th>사업</th>
            <th className="num">진행</th>
            <th className="num">참석 연인원</th>
            <th className="num">방문 단체</th>
            {!compact && <th className="num">휴강</th>}
            <th className="num">확인 대기</th>
          </tr>
        </thead>
        <tbody>
          {s.byProject.map((p) => (
            <tr key={p.name}>
              <td>{p.name}</td>
              <td className="num">{p.done}</td>
              <td className="num">{p.people}</td>
              <td className="num">{p.groups}</td>
              {!compact && <td className="num">{p.off}</td>}
              <td className={'num' + (p.pending ? ' amber' : '')}>{p.pending}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/** 채움이 한 달 기록을 모아 보여 주는 말 */
export function MonthTurn({ state, dispatch, compact }: Props & { compact?: boolean }) {
  const s = M.summary(state.demo, M.REPORT_MONTH)
  const pending = s.rows.filter((r) => r.status === '확인 필요')
  const first = pending[0]
  return (
    <Bot>
      <p className="lead">{MONTH_NAME} 기록을 모았어요.</p>
      <Stats s={s} />
      <p>프로그램별로 보면 이래요.</p>
      <ProgramTable s={s} compact={compact} />
      <p>사업별로 보면 이래요. 보고서는 사업마다 따로 내요.</p>
      <ProjectTable s={s} compact={compact} />
      {first ? (
        <>
          <p>보고서를 쓰기 전에 확인할 기록이 {pending.length}건 있어요.</p>
          {pending.map((r) => (
            <div key={r.id} className="callout">
              <strong>
                {M.dateLabel(r.date)} {r.program}
              </strong>
              {r.group ? ` · ${r.group}` : ''} — 인원이 비어 있어요
            </div>
          ))}
          <Chips
            items={[
              { label: '지금 답하기', strong: true, onPick: () => dispatch({ type: 'startCheck', programId: M.PROGRAMS.find((p) => p.name === first.program)!.id, date: first.date }) },
              { label: '빼고 보고서 쓰기', onPick: () => dispatch({ type: 'openReport', ask: `${Number(first.date.slice(8))}일 건은 빼고 보고서 초안 써 줘` }) },
            ]}
          />
        </>
      ) : (
        <Chips items={[{ label: '보고서 초안 써 줘', strong: true, onPick: () => dispatch({ type: 'openReport', ask: '보고서 초안 써 줘' }) }]} />
      )}
    </Bot>
  )
}

/** **굵게**를 살리고, '[확인 필요: …]'는 눈에 띄게 그린다 */
function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|\[확인 필요[^\]]*\])/).map((part, i) =>
    part.startsWith('**') && part.endsWith('**') ? (
      <strong key={i}>{part.slice(2, -2)}</strong>
    ) : part.startsWith('[확인 필요') ? (
      <span key={i} className="needmark">
        {part}
      </span>
    ) : (
      part
    ),
  )
}

function EditBox({ id, text, dispatch }: { id: string; text: string; dispatch: Dispatch<Action> }) {
  const [v, setV] = useState(R.plain(text))
  return (
    <form
      className="editbox"
      onSubmit={(e: FormEvent) => {
        e.preventDefault()
        dispatch({ type: 'saveEdit', id, text: v })
      }}
    >
      <textarea aria-label="고칠 글" value={v} onChange={(e) => setV(e.target.value)} rows={3} autoFocus />
      <div className="chips">
        <button type="submit" className="chip strong">
          고친 글 저장
        </button>
        <button type="button" className="chip" onClick={() => dispatch({ type: 'cancelEdit' })}>
          취소
        </button>
      </div>
    </form>
  )
}

/** 오른쪽 문서: 언어모델이 쓴 초안. 확인할 곳은 표시하고, 집계와 다른 숫자는 칸을 칠한다 */
function Paper({ state, dispatch, wrong, blocks, spots }: Props & { wrong: R.Mismatch[]; blocks: R.Block[]; spots: R.Spot[] }) {
  const rep = state.ui.report
  const num = new Map(spots.map((s, i) => [s.id, i + 1]))
  const bad = new Set(wrong.map((w) => w.row + ':' + w.col))
  const out: ReactNode[] = []
  let list: ReactNode[] = []
  const flush = () => {
    if (list.length) out.push(<ul key={'ul' + out.length}>{list}</ul>)
    list = []
  }
  for (const b of blocks) {
    if (b.type !== 'li') flush()
    const n = num.get(b.id)
    const d = rep.decisions[b.id]
    const edited = rep.edits[b.id]
    const text = edited ?? b.text
    const body =
      rep.editing === b.id ? (
        <EditBox id={b.id} text={text} dispatch={dispatch} />
      ) : (
        <>
          {n && !d ? <mark>{inline(text)}</mark> : <span className={d === '빼기' ? 'cut' : d === '고침' ? 'edited' : undefined}>{inline(text)}</span>}
          {n && <sup>{n}</sup>}
          {b.sub.length > 0 && (
            <ul className="subl">
              {b.sub.map((x, i) => (
                <li key={i}>{inline(x)}</li>
              ))}
            </ul>
          )}
        </>
      )
    if (b.type === 'h1') out.push(<h1 key={b.id}>{b.text}</h1>)
    else if (b.type === 'h2') out.push(<h2 key={b.id}>{b.text}</h2>)
    else if (b.type === 'quote') out.push(<p key={b.id} className="ainote">{b.text}</p>)
    else if (b.type === 'li') list.push(<li key={b.id}>{body}</li>)
    else if (b.type === 'hr') out.push(<hr key={b.id} />)
    else if (b.type === 'table') {
      const [head, ...rows] = b.rows
      // 수(○회, ○명 등)만 들어 있는 열은 오른쪽으로, 글이 들어간 열은 왼쪽으로 맞춘다
      const isNum = head.map((_, ci) => ci > 0 && rows.every((r) => /^(\d[\d,.]*\s*(회|명|곳|건|팀)?|-)$/.test(R.plain(r[ci] ?? '').trim())))
      out.push(
        <div key={b.id} className="tablewrap">
          <table className="grid">
            <thead>
              <tr>
                {head.map((h, i) => (
                  <th key={i} className={isNum[i] ? 'num' : undefined}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri} className={R.plain(r[0]) === '합계' ? 'total' : undefined}>
                  {r.map((c, ci) => (
                    <td key={ci} className={(isNum[ci] ? 'num' : ci ? 'txt' : '') + (bad.has(R.plain(r[0]) + ':' + ci) ? ' bad' : '')}>
                      {R.plain(c)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      )
    } else out.push(<p key={b.id}>{body}</p>)
  }
  flush()
  return <article className="paper">{out}</article>
}

const DONE_LABEL: Record<R.Decision, string> = { 확인: '확인함', 고침: '고침', 넣기: '넣음', 빼기: '뺌' }

/** 서식 고르기. 같은 한 달 기록으로 서식마다 다른 초안이 나온다 */
function FormPick({ state, dispatch }: Props) {
  const rep = state.ui.report
  return (
    <div className="formpick" role="tablist" aria-label="서식 고르기">
      {FORMS.map((f) => (
        <button key={f.id} type="button" role="tab" aria-selected={f.id === rep.form} className={'formtab' + (f.id === rep.form ? ' on' : '')} onClick={() => dispatch({ type: 'pickForm', id: f.id })}>
          <strong>{f.name}</strong>
          <span>
            {f.to}
            {rep.finished.includes(f.id) ? ' · 확인 완료' : ''}
          </span>
        </button>
      ))}
    </div>
  )
}

/** 왼쪽은 확인할 곳을 묻는 대화, 오른쪽은 보고서 초안 */
export function ReportCanvas({ state, dispatch, board }: Props & { board?: boolean }) {
  const rep = state.ui.report
  const st = reportStatus(state)
  const form = st.form
  const isForm = form.kind === 'form'
  const title = `${MONTH_NAME} ${form.name}`
  const ok = st.wrong.length === 0 && !st.stale
  // 기록이 바뀌어 숫자가 달라지면 '확인 완료'를 보이지 않는다
  const done = st.done && st.ready
  return (
    <div className="canvas">
      <section className="chatcol narrow" aria-label="확인할 곳">
        <div className="thread">
          <Me>{rep.ask}</Me>
          <Bot>
            <p className="lead">미리 써 둔 {title} 초안이에요.</p>
            <p className="sub">{isForm ? `${form.basis} · 대상 사업: ${form.project} · 받는 곳: ${form.to}` : '정해진 서식이 없는 보고예요. 날짜·횟수·인원 표를 기본 틀로 썼어요.'}</p>
            {ok ? (
              <p className="checkline ok">
                <Icon name="check" size={18} weight={2.6} /> {isForm ? `초안에 나온 횟수·인원 ${st.checked}개가 집계와 모두 같아요` : `표의 숫자 ${st.checked}개가 월간 집계와 모두 같아요`}
              </p>
            ) : (
              <p className="checkline bad">
                {st.wrong.length > 0 && `${isForm ? '초안' : '표'}의 숫자 ${st.wrong.length}개가 지금 집계와 달라요. `}초안을 쓴 뒤에 10월 기록이 바뀌어 이 초안으로는 확인을 끝낼 수 없어요.
              </p>
            )}
            {isForm ? (
              <p>{st.left.length ? `기록에 없어 '확인 필요'로 남긴 곳이 ${st.spots.length}곳 있어요.` : "'확인 필요'로 남긴 곳을 모두 봤어요."}</p>
            ) : (
              <p>{st.left.length ? `확인할 곳이 ${st.spots.length}곳 있어요.` : '확인할 곳을 모두 봤어요.'}</p>
            )}
            <ol className="spots">
              {st.spots.map((s, i) => {
                const d = rep.decisions[s.id]
                return (
                  <li key={s.id} className={d ? 'done' : undefined}>
                    <div className="spothead">
                      <span className="n">{i + 1}</span>
                      <div>
                        <strong>{s.title}</strong>
                        <span className="sub">{s.kind === 'memo' ? '구청에 내는 보고서에 넣을까요?' : s.detail}</span>
                      </div>
                    </div>
                    {d ? (
                      <span className="decided">
                        <Icon name="check" size={16} weight={2.6} /> {isForm && d === '확인' ? '제출 전에 채움' : isForm && d === '고침' ? '채움' : DONE_LABEL[d]}
                      </span>
                    ) : rep.editing === s.id ? (
                      <span className="decided">고치는 중</span>
                    ) : (
                      <Chips
                        items={
                          s.kind === 'memo'
                            ? [
                                { label: '넣기', name: `${i + 1}번 넣기`, onPick: () => dispatch({ type: 'decideSpot', id: s.id, decision: '넣기' }) },
                                { label: '빼기', name: `${i + 1}번 빼기`, onPick: () => dispatch({ type: 'decideSpot', id: s.id, decision: '빼기' }) },
                              ]
                            : isForm
                              ? [
                                  { label: '지금 채우기', name: `${i + 1}번 지금 채우기`, onPick: () => dispatch({ type: 'editSpot', id: s.id }) },
                                  { label: '제출 전에 채울게요', name: `${i + 1}번 제출 전에 채울게요`, onPick: () => dispatch({ type: 'decideSpot', id: s.id, decision: '확인' }) },
                                ]
                              : [
                                  { label: '이대로 둘게요', name: `${i + 1}번 이대로 둘게요`, onPick: () => dispatch({ type: 'decideSpot', id: s.id, decision: '확인' }) },
                                  { label: '고치기', name: `${i + 1}번 고치기`, onPick: () => dispatch({ type: 'editSpot', id: s.id }) },
                                ]
                        }
                      />
                    )}
                  </li>
                )
              })}
            </ol>
          </Bot>
        </div>
        {!board && (
          <Composer
            key={state.ui.sent}
            id="fix"
            placeholder="고칠 내용을 말해 주세요"
            onSend={() => dispatch({ type: 'flash', text: "문서의 '고치기'로 바로 고쳐 주세요." })}
            onMic={() => dispatch({ type: 'flash', text: MIC_NOTE })}
          />
        )}
      </section>
      <section className="doc" aria-label="보고서 초안">
        <FormPick state={state} dispatch={dispatch} />
        <div className="doctool">
          <strong>{title}</strong>
          <span className={'tag' + (done ? ' ok' : '')}>{done ? '확인 완료' : '초안 · 확인 전'}</span>
          <span className="grow" />
          <button type="button" className="btn" onClick={() => download(R.draftText(form.blocks, rep.edits, rep.decisions), form.name)}>
            <Icon name="down" size={18} /> 파일로 받기
          </button>
          <button type="button" className="btn primary" disabled={!st.ready || done} onClick={() => dispatch({ type: 'finishReport' })}>
            확인 완료
          </button>
          {!board && (
            <button type="button" className="round" aria-label="초안 닫기" onClick={() => dispatch({ type: 'closeReport' })}>
              <Icon name="x" size={20} />
            </button>
          )}
        </div>
        <Paper state={state} dispatch={dispatch} wrong={st.wrong} blocks={form.blocks} spots={st.spots} />
      </section>
    </div>
  )
}

export function Month({ state, dispatch }: Props) {
  const { ui } = state
  const answering = !!ui.check && ui.check.date.startsWith(M.REPORT_MONTH)
  const fixed = ui.saved.filter((x) => x.date.startsWith(M.REPORT_MONTH))
  return (
    <>
      <header className="top">
        <h1>월간 보고</h1>
      </header>
      {ui.report.open ? (
        <ReportCanvas state={state} dispatch={dispatch} />
      ) : (
        <section className="chatcol" aria-label="채움과의 대화">
          <Thread>
            <p className="stamp">11월 1일 (일) 오전 9:00</p>
            <MonthTurn state={state} dispatch={dispatch} />
            {answering && <CheckThread state={state} dispatch={dispatch} />}
            {fixed.map((x, i) => (
              <Bot key={i}>
                <p className="okline">
                  <Icon name="check" size={18} weight={2.6} /> 고쳐서 다시 모았어요
                </p>
                <p className="sub">
                  {M.dateLabel(x.date)} {x.program} · {x.line}
                </p>
              </Bot>
            ))}
          </Thread>
          <Composer
            key={ui.sent}
            id="ask"
            placeholder="궁금한 것을 물어보세요"
            onSend={(text) => {
              if (/(보고서|초안)/.test(text)) dispatch({ type: 'openReport', ask: text.trim() })
              else if (answering) dispatch({ type: 'say', text })
              else dispatch({ type: 'flash', text: '아직 이 질문에는 답하지 못해요.' })
            }}
            onMic={() => dispatch({ type: 'flash', text: MIC_NOTE })}
          />
        </section>
      )}
    </>
  )
}
