import { useEffect, useReducer } from 'react'
import data from './data.json'
import * as M from './model'
import * as R from './report'

/** 조사 자료에서 온 추천 근거, 팀이 정한 한 달 예시 기록, 언어모델이 미리 쓴 10월 보고서 초안 */
export const EVIDENCE = data.evidence as M.Evidence
export const SEED = data.records as M.SeedRecord[]

/** 초안 하나. 같은 한 달 기록으로 서식마다 다른 초안이 나온다 */
export interface FormDraft {
  id: string
  name: string
  /** 받는 곳 */
  to: string
  /** 대상 사업 */
  project: string
  /** 근거 서식 */
  basis: string
  /** 'form'은 실제 서식의 활동 칸을 채운 초안, 'free'는 정해진 서식이 없는 월간 운영 실적 보고 */
  kind: 'form' | 'free'
  blocks: R.Block[]
}

/**
 * 고를 수 있는 초안. 앞의 셋은 언어모델이 실제 서식의 활동 칸을 채운 것(시제품/서식별초안), 마지막은 서식이 없는 월간 운영 실적 보고다.
 * 문단 id는 서식마다 다르게 붙여, 확인한 곳과 고친 글이 서식끼리 섞이지 않게 한다.
 */
export const FORMS: FormDraft[] = [
  ...data.report.forms.map((f): FormDraft => ({ id: f.id, name: f.name, to: f.to, project: f.project, basis: f.basis, kind: 'form', blocks: R.parseDraft(f.draft, f.id + '-') })),
  { id: 'monthly', name: '운영 실적 보고', to: '구청', project: R.ALL_PROJECTS, basis: '정해진 서식 없음', kind: 'free', blocks: R.parseDraft(data.report.draft) },
]
export const formOf = (id: string): FormDraft => FORMS.find((f) => f.id === id) ?? FORMS[0]
/** 서식이 없는 월간 운영 실적 보고의 초안 */
export const DRAFT = formOf('monthly').blocks

const STORAGE_KEY = 'chaeum-demo-v5'

/** 시연에서 고를 수 있는 '지금 시각'. 프로그램이 끝난 뒤에 채움이 묻는 것을 보여 준다. */
export const CLOCKS = [
  { value: '11:10', label: '오전 11:10' },
  { value: '17:10', label: '오후 5:10' },
] as const

export interface Flash {
  text: string
  /** 같은 문구가 다시 떠도 알림이 새로 뜨도록 세는 번호 */
  n: number
}

/** 오늘 대화에서 저장한 기록 한 줄 */
export interface Saved {
  date: string
  program: string
  line: string
}

export interface ReportUi {
  open: boolean
  /** 초안을 열 때 운영자가 한 말 */
  ask: string
  /** 지금 보고 있는 초안(서식)의 id */
  form: string
  decisions: Record<string, R.Decision>
  edits: Record<string, string>
  editing: string | null
  /** 확인을 마친 초안의 id */
  finished: string[]
}

export interface UiState {
  tab: number
  now: string
  /** 지금 답하고 있는 일정 */
  check: M.Check | null
  room: M.Room
  selected: M.Slot | null
  choice: M.Candidate['id'] | null
  /** 글로 남긴 말에서 읽은 기록 초안과 그 말 */
  draft: M.Draft | null
  said: string
  /** 초안을 새로 읽을 때마다 늘린다 */
  draftSeq: number
  /** 글을 보낼 때마다 늘린다(입력칸을 비운다) */
  sent: number
  saved: Saved[]
  report: ReportUi
  flash: Flash | null
}

export interface AppState {
  demo: M.DemoState
  ui: UiState
}

export type Action =
  | { type: 'tab'; tab: number }
  | { type: 'now'; now: string }
  | { type: 'startCheck'; programId: string; date: string }
  | { type: 'answer'; value: string }
  | { type: 'say'; text: string }
  | { type: 'restartCheck' }
  | { type: 'saveCheck' }
  | { type: 'room'; room: M.Room }
  | { type: 'slot'; slot: M.Slot }
  | { type: 'choose'; id: M.Candidate['id'] }
  | { type: 'back' }
  | { type: 'request'; people: string; note: string }
  | { type: 'reply'; id: string; answer: 'yes' | 'decline' }
  | { type: 'condition'; id: string; condition: string; value: boolean }
  | { type: 'approve'; id: string }
  | { type: 'book'; people: string; purpose: string }
  | { type: 'decide'; id: string; approved: boolean }
  | { type: 'resolveDraft'; status: M.RecordStatus }
  | { type: 'saveDraft'; count?: string }
  | { type: 'cancelDraft' }
  | { type: 'openReport'; ask: string }
  | { type: 'closeReport' }
  | { type: 'pickForm'; id: string }
  | { type: 'decideSpot'; id: string; decision: R.Decision }
  | { type: 'editSpot'; id: string }
  | { type: 'saveEdit'; id: string; text: string }
  | { type: 'cancelEdit' }
  | { type: 'finishReport' }
  | { type: 'flash'; text: string }
  | { type: 'reset' }

const freshReport = (): ReportUi => ({ open: false, ask: '', form: FORMS[0].id, decisions: {}, edits: {}, editing: null, finished: [] })

const freshUi = (): UiState => ({
  tab: 0,
  now: CLOCKS[0].value,
  check: null,
  room: '문화강좌실',
  selected: null,
  choice: null,
  draft: null,
  said: '',
  draftSeq: 0,
  sent: 0,
  saved: [],
  report: freshReport(),
  flash: null,
})

/** 답하고 있는 일정이 없으면, 지금 물어야 하는 일정 가운데 첫째를 연다(채움이 먼저 묻는다). */
function withCheck(state: AppState): AppState {
  if (state.ui.check) return state
  const due = M.dueSessions(state.demo, state.ui.now)[0]
  return due ? { ...state, ui: { ...state.ui, check: { programId: due.program.id, date: due.date } } } : state
}

export const freshState = (): AppState => withCheck({ demo: M.createState(SEED), ui: freshUi() })

function say(state: AppState, text: string): AppState {
  return { ...state, ui: { ...state.ui, flash: { text, n: (state.ui.flash?.n ?? 0) + 1 } } }
}

/** 보고서 초안 확인 상태: 숫자 대조와 확인할 곳. 지금 고른 서식의 초안을 본다 */
export function reportStatus(state: AppState, formId = state.ui.report.form) {
  const form = formOf(formId)
  const s = M.summary(state.demo, M.REPORT_MONTH)
  // 서식이 없는 월간 보고는 표를 칸마다 맞추고, 서식별 초안은 글과 표에 나온 횟수·인원을 그 자리의 사업·프로그램·날짜 값과 견준다
  const cmp = form.kind === 'free' ? R.compareDraft(form.blocks, s) : R.checkNumbers(form.blocks, s, form.project)
  const spots = form.kind === 'free' ? R.reviewSpots(form.blocks) : R.formSpots(form.blocks)
  const left = spots.filter((x) => !state.ui.report.decisions[x.id])
  // 초안은 처음 10월 기록으로 쓴 것이다. 기록이 조금이라도 바뀌면(사유·메모 포함) 이 초안으로는 확인을 끝낼 수 없다
  const stale = reportBasis(state.demo) !== DRAFT_BASIS
  const done = state.ui.report.finished.includes(form.id)
  return { form, summary: s, ...cmp, spots, left, stale, done, ready: !stale && cmp.wrong.length === 0 && left.length === 0 }
}

function saveLine(state: AppState, input: M.RecordInput): AppState {
  const demo = M.saveRecord(state.demo, input, state.ui.now)
  const saved = [...state.ui.saved, { date: input.date, program: input.program, line: M.recordLine(input) }]
  return { demo, ui: { ...state.ui, saved } }
}

function step(state: AppState, a: Action): AppState {
  const { demo, ui } = state
  const rep = ui.report
  switch (a.type) {
    case 'tab':
      return { demo, ui: { ...ui, tab: a.tab, selected: null, choice: null } }
    case 'now': {
      // 시각을 되돌려 아직 물을 때가 아닌 오늘 일정의 질문은 내려놓는다(다음 줄의 withCheck가 지금 물을 것을 다시 고른다)
      const c = ui.check
      const early = c && c.date === M.TODAY && M.minutes(a.now) < M.minutes(M.askTime(M.sessionOf(demo, c).program))
      return { demo, ui: { ...ui, now: a.now, check: early ? null : c } }
    }
    case 'startCheck':
      return { demo, ui: { ...ui, check: { programId: a.programId, date: a.date } } }
    case 'answer':
      return ui.check ? { demo, ui: { ...ui, check: M.answer(demo, ui.check, a.value) } } : state
    case 'say': {
      const t = a.text.trim()
      if (!t) return state
      const sent = ui.sent + 1
      // 프로그램 이름이 없는 말은 지금 묻고 있는 질문의 답으로 읽는다
      // 이유·남길 일처럼 자유롭게 적는 질문에는 프로그램 이름이 들어 있어도 지금 질문의 답으로 받는다
      if (ui.check && (['low', 'reason', 'extra', 'memo'].includes(M.checkStep(demo, ui.check)) || !M.mentionsProgram(t))) {
        if (M.checkStep(demo, ui.check) === 'confirm') {
          // 확인 단계의 글은 정해 둔 짧은 답만 받는다('저장하지 마세요'를 저장으로 읽지 않는다)
          const short = t.replace(/[.!~\s]+$/, '')
          if (/^(저장|저장해|저장해요|저장해 줘|저장해 주세요|네|예|네 저장|좋아요|맞아요)$/.test(short)) return step({ demo, ui: { ...ui, sent } }, { type: 'saveCheck' })
          if (/^(다시|다시 답하기|다시 답할게요)$/.test(short)) return { demo, ui: { ...ui, sent, check: { programId: ui.check.programId, date: ui.check.date } } }
          throw new M.DemoError("'저장'이나 '다시 답하기'를 눌러 주세요.")
        }
        return { demo, ui: { ...ui, sent, check: M.answerText(demo, ui.check, t) } }
      }
      return { demo, ui: { ...ui, sent, draft: M.parseUtterance(t, ui.now), said: t, draftSeq: ui.draftSeq + 1 } }
    }
    case 'restartCheck':
      return ui.check ? { demo, ui: { ...ui, check: { programId: ui.check.programId, date: ui.check.date } } } : state
    case 'saveCheck': {
      if (!ui.check) return state
      if (M.checkStep(demo, ui.check) !== 'confirm') throw new M.DemoError('아직 답하지 않은 질문이 있습니다.')
      // 남길 말이 없으면 이미 있는 기록의 메모·사유를 지우지 않는다(확인 필요였던 기록의 메모는 확인으로 풀렸으니 바꾼다)
      const input = M.checkRecord(demo, ui.check)
      const ex = demo.journal.find((r) => r.date === input.date && r.program === input.program)
      const next = saveLine(state, !input.note && ex && ex.status !== '확인 필요' ? { ...input, note: undefined } : input)
      return { demo: next.demo, ui: { ...next.ui, check: null } }
    }
    case 'room':
      return { demo, ui: { ...ui, room: a.room, selected: null, choice: null } }
    case 'slot':
      return { demo, ui: { ...ui, selected: a.slot, choice: null } }
    case 'choose': {
      if (!ui.selected) return state
      const c = M.candidates(ui.selected, EVIDENCE).find((x) => x.id === a.id)
      if (!c) return state
      // 대관은 강좌 협의가 아니라 예약으로 이어진다(고른 칸은 그대로 둔다)
      if (c.kind === '대관') return { demo, ui: { ...ui, tab: 3, choice: null } }
      return { demo, ui: { ...ui, choice: c.id } }
    }
    case 'back':
      return { demo, ui: { ...ui, choice: null } }
    case 'request': {
      if (!ui.selected || !ui.choice) return state
      const c = M.candidates(ui.selected, EVIDENCE).find((x) => x.id === ui.choice)
      if (!c) return state
      // '요청 등록'을 누르는 것이 내용 확인이다
      const next = M.addRequest(demo, ui.selected, c, { people: a.people, note: a.note, reviewed: true }, ui.now)
      return say({ demo: next, ui: { ...ui, selected: null, choice: null } }, '협의 요청을 등록했어요.')
    }
    case 'reply':
      return { demo: M.replyRequest(demo, a.id, a.answer), ui }
    case 'condition':
      return { demo: M.setCondition(demo, a.id, a.condition, a.value), ui }
    case 'approve':
      return say({ demo: M.approveRequest(demo, a.id), ui }, '모집 준비를 승인했어요.')
    case 'book': {
      if (!ui.selected) return state
      return say({ demo: M.addBooking(demo, ui.selected, a.people, a.purpose, ui.now), ui: { ...ui, selected: null } }, '신청을 접수했어요. 승인을 기다립니다.')
    }
    case 'decide':
      return say({ demo: M.decideBooking(demo, a.id, a.approved, ui.now), ui }, a.approved ? '예약을 확정했어요.' : '반려했어요. 그 시간은 다시 열립니다.')
    case 'resolveDraft':
      return ui.draft ? { demo, ui: { ...ui, draft: { ...ui.draft, status: a.status, count: null, note: '', ask: undefined }, draftSeq: ui.draftSeq + 1 } } : state
    case 'saveDraft': {
      if (!ui.draft) return state
      const d = ui.draft
      // 글에 메모가 없으면 이미 있는 기록의 메모·사유를 지우지 않는다
      const next = saveLine(state, { date: d.date, program: d.program, status: d.status, count: d.status === '진행' ? (a.count ?? d.count) : null, note: d.note || undefined, group: d.group, reserved: d.reserved ?? null })
      const pid = M.PROGRAMS.find((p) => p.name === d.program)?.id
      const check = ui.check && ui.check.programId === pid && ui.check.date === d.date ? null : ui.check
      return { demo: next.demo, ui: { ...next.ui, draft: null, said: '', check } }
    }
    case 'cancelDraft':
      return { demo, ui: { ...ui, draft: null, said: '' } }
    case 'openReport':
      return { demo, ui: { ...ui, tab: 1, report: { ...rep, open: true, ask: a.ask } } }
    case 'closeReport':
      return { demo, ui: { ...ui, report: { ...rep, open: false, editing: null } } }
    case 'pickForm':
      return { demo, ui: { ...ui, report: { ...rep, form: formOf(a.id).id, editing: null } } }
    case 'decideSpot':
      return { demo, ui: { ...ui, report: { ...rep, decisions: { ...rep.decisions, [a.id]: a.decision }, editing: null } } }
    case 'editSpot':
      return { demo, ui: { ...ui, report: { ...rep, editing: a.id } } }
    case 'saveEdit': {
      const text = a.text.trim()
      if (!text) throw new M.DemoError('고친 글이 비어 있어요.')
      return { demo, ui: { ...ui, report: { ...rep, edits: { ...rep.edits, [a.id]: text }, decisions: { ...rep.decisions, [a.id]: '고침' }, editing: null } } }
    }
    case 'cancelEdit':
      return { demo, ui: { ...ui, report: { ...rep, editing: null } } }
    case 'finishReport': {
      const st = reportStatus(state)
      if (st.stale) throw new M.DemoError('초안을 쓴 뒤에 10월 기록이 바뀌어 이 초안으로는 확인을 끝낼 수 없어요.')
      if (st.wrong.length) throw new M.DemoError(st.form.kind === 'free' ? '표의 숫자가 지금 집계와 달라요.' : '초안의 숫자가 지금 집계와 달라요.')
      if (st.left.length) throw new M.DemoError(`확인할 곳이 ${st.left.length}곳 남았어요.`)
      return say({ demo, ui: { ...ui, report: { ...rep, finished: [...rep.finished.filter((x) => x !== st.form.id), st.form.id], editing: null } } }, '확인을 마쳤어요.')
    }
    case 'flash':
      return say(state, a.text)
    case 'reset':
      return say(freshState(), '처음 상태로 돌아왔어요.')
  }
}

/** 보고서 확인의 바탕이 된 10월 집계. 이것이 바뀌면 '확인 완료'를 무른다 */
export const reportBasis = (demo: M.DemoState) => {
  const s = M.summary(demo, M.REPORT_MONTH)
  // 숫자뿐 아니라 보고서가 쓰는 날짜·상태·사유·메모·단체까지 본다
  return JSON.stringify(s.rows.map((r) => [r.date, r.program, r.status, r.count, r.note, r.group ?? '', r.reserved ?? null]))
}

/** 미리 써 둔 초안의 바탕이 된 10월 기록(처음 예시 기록) */
export const DRAFT_BASIS = reportBasis(M.createState(SEED))

export function reducer(state: AppState, a: Action): AppState {
  try {
    const next = withCheck(step(state, a))
    // 10월 기록이 바뀌면 그 전에 한 보고서 확인(완료, 확인할 곳의 선택, 고친 글)을 모두 무른다
    if (next.demo !== state.demo && reportBasis(next.demo) !== reportBasis(state.demo)) {
      const r = next.ui.report
      const had = r.finished.length > 0 || Object.keys(r.decisions).length > 0
      const cleared = { ...next, ui: { ...next.ui, report: { ...r, finished: [], decisions: {}, edits: {}, editing: null } } }
      return had ? say(cleared, '기록이 바뀌어 보고서 확인을 다시 해야 해요.') : cleared
    }
    return next
  } catch (e) {
    if (e instanceof M.DemoError) return say(state, e.message)
    throw e
  }
}

/** 그림을 찍을 때 쓰는 미리 정한 화면 상태 (?shot=ask 등). 저장된 상태는 읽지도 쓰지도 않는다. */
export function shotState(name: string): AppState | null {
  let s = freshState()
  const run = (...as: Action[]) => {
    for (const a of as) s = reducer(s, a)
    s = { ...s, ui: { ...s.ui, flash: null } }
  }
  const today = M.sessionsOn(M.TODAY_INDEX)[0]
  const open: Action = { type: 'startCheck', programId: today.program.id, date: today.date }
  if (name === 'ask') run(open, { type: 'answer', value: '네, 끝났어요' })
  else if (name === 'confirm') run(open, { type: 'answer', value: '네, 끝났어요' }, { type: 'answer', value: '14명' }, { type: 'answer', value: '재료가 모자랐어요' }, { type: 'answer', value: '모나카 껍질' })
  else if (name === 'month') run({ type: 'tab', tab: 1 })
  else if (name === 'report') run({ type: 'openReport', ask: '27일 건은 빼고 보고서 초안 써 줘' })
  else if (name.startsWith('report-') && FORMS.some((f) => f.id === name.slice(7))) run({ type: 'openReport', ask: '27일 건은 빼고 보고서 초안 써 줘' }, { type: 'pickForm', id: name.slice(7) })
  else if (name === 'planner') run({ type: 'tab', tab: 2 }, { type: 'slot', slot: { room: '문화강좌실', day: 5, time: 1 } })
  else if (name === 'request') {
    run({ type: 'tab', tab: 2 }, { type: 'slot', slot: { room: '문화강좌실', day: 5, time: 1 } }, { type: 'choose', id: 'child' }, { type: 'request', people: '10', note: '' })
    run({ type: 'reply', id: 'REQ-1', answer: 'yes' }, { type: 'condition', id: 'REQ-1', condition: M.CONDITIONS[0], value: true }, { type: 'condition', id: 'REQ-1', condition: M.CONDITIONS[1], value: true })
  } else if (name === 'booking') run({ type: 'tab', tab: 3 }, { type: 'room', room: '생활체육실' }, { type: 'slot', slot: { room: '생활체육실', day: 4, time: 2 } })
  else return null
  return s
}

interface Saved4 {
  demo?: M.DemoState
  tab?: number
  now?: string
  room?: M.Room
  report?: ReportUi
}

function load(): AppState {
  const shot = new URLSearchParams(window.location.search).get('shot')
  if (shot) return shotState(shot) ?? freshState()
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const saved = JSON.parse(raw) as Saved4
      if (saved.demo && Array.isArray(saved.demo.journal) && Array.isArray(saved.demo.bookings) && Array.isArray(saved.demo.requests)) {
        const ui = freshUi()
        const ok = saved.report && typeof saved.report.decisions === 'object' && Array.isArray(saved.report.finished) && FORMS.some((f) => f.id === saved.report?.form)
        const report = saved.report && ok ? { ...saved.report, editing: null } : ui.report
        return withCheck({ demo: saved.demo, ui: { ...ui, tab: saved.tab ?? 0, now: saved.now ?? ui.now, room: saved.room ?? ui.room, report } })
      }
    }
  } catch {
    // 저장소를 쓸 수 없는 환경에서는 처음 상태로 시작한다
  }
  return freshState()
}

export function useStore() {
  const [state, dispatch] = useReducer(reducer, undefined, load)
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get('shot')) return
    try {
      const keep: Saved4 = { demo: state.demo, tab: state.ui.tab, now: state.ui.now, room: state.ui.room, report: state.ui.report }
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(keep))
    } catch {
      // 저장하지 못해도 화면은 그대로 쓴다
    }
  }, [state.demo, state.ui.tab, state.ui.now, state.ui.room, state.ui.report])
  return [state, dispatch] as const
}
