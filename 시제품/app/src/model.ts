/**
 * 채움 화면 시제품의 규칙. 화면과 분리해 두고 테스트한다.
 * 실제 AI, 기관 전송, 예약 시스템은 연결하지 않았다. 모든 함수는 상태를 받아 새 상태를 돌려준다(원래 상태를 고치지 않는다).
 */

export const ROOMS = ['문화강좌실', '생활체육실'] as const
export type Room = (typeof ROOMS)[number]

/** 시연 기준 주(2026-11-16 월 ~ 11-22 일). 기준일은 11월 19일 목요일. */
export const WEEK_START = '2026-11-16'
export const TODAY = '2026-11-19'
export const TODAY_INDEX = 3
/** 보고서를 쓰는 달. 11월 1일 아침에 채움이 10월 기록을 모았다는 장면이다 */
export const REPORT_MONTH = '2026-10'
export const DAY_NAMES = ['월', '화', '수', '목', '금', '토', '일'] as const
export const TIMES = ['10:00–12:00', '14:00–16:00', '19:00–21:00'] as const

export interface Slot {
  room: Room
  day: number
  time: number
}

export type ProgramKind = '단체 체험' | '주민 정기'

/**
 * 사업 구분. 보고서는 사업마다 따로 내므로(구청 보조금, 문화재단 지원사업, 조합 자체사업) 일정에 미리 붙여 둔다.
 * 시제품/월간보고/월간보고_예시.py의 PROJECT와 같다.
 */
export const PROJECTS = ['자체사업', '구청 마을공동체 지원사업', '문화재단 생활문화 지원사업'] as const
export type Project = (typeof PROJECTS)[number]

/**
 * 예시 시설의 프로그램(시제품/월간보고/월간보고_예시.py의 PROGRAMS와 같다).
 * 2026년 11월 20일 대구창의도시재생위크에서 팀원이 해 본 체험을 본떴다. 단체 체험은 센터가 연결한 단체가 예약하고 온다.
 * room이 없으면 시간표의 두 공간 밖(공유부엌)에서 열린다.
 */
export interface Program {
  id: string
  name: string
  /** 말로 남길 때 알아듣는 줄임말 */
  alias: string[]
  kind: ProgramKind
  /** 이 프로그램을 여는 사업 */
  project: Project
  start: string
  /** 끝나는 시각. 채움은 끝나고 10분 뒤에 묻는다 */
  end: string
  place: string
  room?: Room
  time?: number
}

export const PROGRAMS: Program[] = [
  { id: 'P1', name: '모나카 만들기 체험', alias: ['모나카'], kind: '단체 체험', project: '자체사업', start: '10:00', end: '11:00', place: '공유부엌' },
  { id: 'P2', name: '찹쌀떡 만들기 체험', alias: ['찹쌀떡'], kind: '단체 체험', project: '자체사업', start: '14:00', end: '15:30', place: '공유부엌' },
  { id: 'P3', name: '젓가락 받침 만들기', alias: ['젓가락', '받침'], kind: '단체 체험', project: '문화재단 생활문화 지원사업', start: '10:00', end: '11:30', place: '문화강좌실', room: '문화강좌실', time: 0 },
  { id: 'P4', name: '어르신 제과 모임', alias: ['제과'], kind: '주민 정기', project: '구청 마을공동체 지원사업', start: '16:00', end: '17:00', place: '공유부엌' },
]

/** 이번 주 일정(예시). 단체 체험에는 예약한 단체와 인원이 있다. */
export interface Plan {
  programId: string
  day: number
  group?: string
  reserved?: number
}

export const WEEK_PLAN: Plan[] = [
  { programId: 'P2', day: 1, group: '○○초등학교 돌봄교실', reserved: 16 },
  { programId: 'P3', day: 2, group: '○○경로당', reserved: 12 },
  { programId: 'P1', day: 3, group: '○○지역아동센터', reserved: 15 },
  { programId: 'P2', day: 3, group: '○○복지관', reserved: 15 },
  { programId: 'P4', day: 3 },
  { programId: 'P1', day: 4, group: '○○유치원', reserved: 18 },
  { programId: 'P3', day: 5, group: '○○가족센터', reserved: 14 },
]

export type Availability = '신청 가능' | '승인 대기' | '예약 확정' | '이용 중' | '휴관' | '지난 일정' | '선택 불가'

export type CandidateKind = '대관' | '신규 강좌'

export interface Candidate {
  id: 'meeting' | 'child' | 'adult'
  name: string
  kind: CandidateKind
  /** 희망 시작일까지의 준비 기간(일). 기관 규정이 아니라 시연용 가정이다. */
  lead: number
  source: string
  /** 카드에 보이는 한 줄 근거 */
  short: string
  why: string
  todo: string
}

export type RequestStatus = '담당자 확인 대기' | '조건 협의 중' | '진행 어려움' | '모집 준비 승인'

export interface ProgramRequest {
  id: string
  slot: Slot
  candidate: Candidate
  date: string
  people: number
  note: string
  status: RequestStatus
  checks: Record<string, boolean>
}

export type BookingStatus = '승인 대기' | '예약 확정' | '반려'

export interface Booking {
  id: string
  slot: Slot
  people: number
  purpose: string
  status: BookingStatus
}

export type RecordStatus = '진행' | '휴강' | '확인 필요'

export interface JournalRecord {
  id: string
  date: string
  program: string
  status: RecordStatus
  count: number | null
  note: string
  group?: string
  reserved?: number | null
  /** 사업 구분. 없으면 프로그램의 사업으로 본다 */
  project?: string
}

export interface DemoState {
  bookings: Booking[]
  requests: ProgramRequest[]
  journal: JournalRecord[]
  audit: string[]
}

/** 팀이 정한 한 달 예시 기록(시제품/월간보고/월간보고_예시_기록.csv)의 한 줄 */
export interface SeedRecord {
  날짜: string
  시간: string
  프로그램: string
  구분: string
  단체: string
  예약: string
  상태: string
  참석: string
  '확인 필요': string
  메모: string
  사업?: string
}

/** 걸어서 30분 안에 있는 도서관들의 강좌를 합친 신청 현황 */
export interface Within30 {
  도서관수: number
  강좌수: number
  신청: number
  정원: number
  대기자: number
  찬강좌수: number
  목록: { 도서관: string; 걸어서분: number; 강좌수: number; 신청: number; 정원: number; 대기자: number }[]
}

/** 조사 자료에서 가져온 추천 근거(분석/stats_*.json → data.json) */
export interface Evidence {
  조회일: string
  걸어서20분_기관수: number
  유아: { 가까운곳: string; 걸어서분: number; 강좌수: number; 신청: number; 정원: number; 대기자: number; 전체강좌수: number; 전체신청률: number; 삼십분: Within30 }
  주말성인: { 가까운곳: string; 걸어서분: number; 전체강좌수: number; 전체신청률: number; 삼십분: Within30 }
  저녁: { 기관: string; 걸어서분: number; 칸: number }
}

export const CONDITIONS = [
  '기관 수락·진행 일정',
  '강사 또는 모임 책임자',
  '강사비·추가 운영비 부담',
  '공간 사용·개방 책임자',
  '주민 수요·모집 기간·최소 인원',
] as const

export class DemoError extends Error {}

/** 11월의 예시 기록. 수요일(어제) 젓가락 받침 만들기는 일부러 비워 두었다(빠진 기록을 다시 묻는 것을 보여 주려고). */
export const WEEK_SEED: Omit<JournalRecord, 'id'>[] = [
  { date: '2026-11-12', program: '어르신 제과 모임', status: '진행', count: 9, note: '' },
  { date: '2026-11-17', program: '찹쌀떡 만들기 체험', status: '진행', count: 15, note: '', group: '○○초등학교 돌봄교실', reserved: 16 },
]

/** 기록의 사업 구분. 기록에 적혀 있지 않으면 프로그램에 붙여 둔 사업으로 본다 */
export const projectOf = (r: { program: string; project?: string }): string => r.project ?? PROGRAMS.find((p) => p.name === r.program)?.project ?? '사업 구분 없음'

export function createState(seed: SeedRecord[] = []): DemoState {
  return {
    bookings: [],
    requests: [],
    journal: [
      ...seed.map((r, i) => ({
        id: 'seed' + i,
        date: r.날짜,
        program: r.프로그램,
        status: (r['확인 필요'] ? '확인 필요' : r.상태) as RecordStatus,
        count: r.참석 === '' ? null : Number(r.참석),
        note: r.메모 || '',
        ...(r.단체 ? { group: r.단체 } : {}),
        reserved: r.예약 === '' ? null : Number(r.예약),
        ...(r.사업 ? { project: r.사업 } : {}),
      })),
      ...WEEK_SEED.map((r, i) => ({ ...r, id: 'week' + i })),
    ],
    audit: [],
  }
}

export const slotKey = (s: Slot) => `${s.room}:${s.day}:${s.time}`

export function isoDate(day: number, lead = 0): string {
  const [y, m, d] = WEEK_START.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d + day + lead)).toISOString().slice(0, 10)
}

/** 날짜의 요일(0=월) */
export const weekday = (date: string) => (new Date(date + 'T00:00:00Z').getUTCDay() + 6) % 7

export function dayLabel(day: number): string {
  const iso = isoDate(day)
  return `${Number(iso.slice(5, 7))}/${Number(iso.slice(8, 10))} (${DAY_NAMES[day]})`
}

/** '11월 19일 (목)' */
export const dateLabel = (date: string) => `${Number(date.slice(5, 7))}월 ${Number(date.slice(8, 10))}일 (${DAY_NAMES[weekday(date)]})`

/** 오늘, 어제, 그 밖에는 '10월 27일' */
export const dateWord = (date: string) => (date === TODAY ? '오늘' : date === isoDate(TODAY_INDEX - 1) ? '어제' : `${Number(date.slice(5, 7))}월 ${Number(date.slice(8, 10))}일`)

export function slotLabel(s: Slot): string {
  return `${dayLabel(s.day)} ${TIMES[s.time]} · ${s.room}`
}

export interface Session {
  program: Program
  date: string
  day: number
  group?: string
  reserved?: number
}

const programById = (id: string) => {
  const p = PROGRAMS.find((x) => x.id === id)
  if (!p) throw new DemoError('프로그램을 찾을 수 없습니다.')
  return p
}

/** 그 요일(0=월)의 일정 */
export function sessionsOn(day: number): Session[] {
  return WEEK_PLAN.filter((x) => x.day === day)
    .map((x) => ({ program: programById(x.programId), date: isoDate(day), day, group: x.group, reserved: x.reserved }))
    .sort((a, b) => a.program.start.localeCompare(b.program.start))
}

/** 그 칸에서 열리는 이번 주 일정 */
export function occupant(s: Slot): Program | undefined {
  return sessionsOn(s.day)
    .map((x) => x.program)
    .find((p) => p.room === s.room && p.time === s.time)
}

/** 그 칸의 시작 시각이 이미 지났는가(지난 요일이거나, 오늘인데 시작 시각이 지났다) */
export const slotPassed = (s: Slot, now: string) => s.day < TODAY_INDEX || (s.day === TODAY_INDEX && minutes(now) >= minutes(TIMES[s.time].slice(0, 5)))

export function availability(state: DemoState, s: Slot, now = '00:00'): Availability {
  const valid =
    (ROOMS as readonly string[]).includes(s.room) && Number.isInteger(s.day) && s.day >= 0 && s.day <= 6 && Number.isInteger(s.time) && s.time >= 0 && s.time < TIMES.length
  if (!valid) return '선택 불가'
  // 오늘이라도 시작 시각이 지난 칸은 지난 일정이다
  if (slotPassed(s, now)) return '지난 일정'
  if (s.day === 6) return '휴관'
  if (occupant(s)) return '이용 중'
  const b = state.bookings.find((x) => slotKey(x.slot) === slotKey(s) && x.status !== '반려')
  if (!b) return '신청 가능'
  return b.status === '예약 확정' ? '예약 확정' : '승인 대기'
}

/**
 * 빈칸에 맞는 활용 후보(최대 3개). 조건에 맞지 않는 후보는 억지로 채우지 않는다.
 * - 대관: 강사를 구하지 않아도 돼 이번 주에 검토할 수 있다.
 * - 7세 이하 수업: 저녁 시간에는 권하지 않는다.
 * - 성인 수업: 주말인지, 평일 저녁인지에 따라 근거가 다르다.
 */
export function candidates(s: Slot, ev: Evidence): Candidate[] {
  const gym = s.room === '생활체육실'
  const weekend = s.day === 5
  const evening = s.time === 2
  const out: Candidate[] = [
    {
      id: 'meeting',
      name: gym ? '주민 체육 모임 대관' : '주민 독서·취미 모임 대관',
      kind: '대관',
      lead: 0,
      source: '시설 운영 담당(예시)',
      short: '강사 없이 이번 주에 쓸 수 있어요',
      why: '강사를 새로 구하지 않는 활용 방식입니다. 실제로 이용할 모임이 있는지 확인하고 대관 심사를 받습니다.',
      todo: '이용 모임, 시설 규칙, 현장 책임자 확인',
    },
  ]
  if (!evening) {
    out.push({
      id: 'child',
      name: gym ? '보호자와 함께하는 유아 놀이 수업' : '7세 이하 놀이 수업',
      kind: '신규 강좌',
      lead: 14,
      source: '어린이 프로그램 담당(협의 후보)',
      short: `걸어서 ${ev.유아.걸어서분}분 거리 도서관의 강좌 ${ev.유아.강좌수}개가 모두 마감`,
      why: `모은 공개 목록에서는 걸어서 20분 안에서 7세 이하가 들을 수 있는 수업을 찾지 못했습니다. 걸어서 ${ev.유아.걸어서분}분 거리 도서관의 강좌 ${ev.유아.강좌수}개는 정원이 모두 찼습니다.`,
      todo: '참여할 가족이 있는지, 보호자 동반과 안전, 강사 확인',
    })
  }
  out.push({
    id: 'adult',
    name: gym ? '성인 생활체육 입문 수업' : weekend ? '성인 주말 강좌' : evening ? '성인 저녁 강좌' : '성인 낮 강좌',
    kind: '신규 강좌',
    lead: 14,
    source: gym ? '생활체육 공급기관(협의 후보)' : '도서관 프로그램 담당(협의 후보)',
    short: weekend ? '가까운 주말 강좌는 신청이 엇갈려요. 수요 확인이 먼저' : evening ? `걸어서 ${ev.저녁.걸어서분}분 거리에 저녁 수업이 이미 있어요` : '낮 수업은 주변에 많아요. 겹치는지 확인이 먼저',
    why: weekend
      ? `모은 공개 목록에서는 걸어서 20분 안에서 주말 성인 수업을 찾지 못했습니다. 걸어서 30분 안 도서관 ${ev.주말성인.삼십분.도서관수}곳의 주말 강좌는 신청이 엇갈려(정원이 찬 강좌 ${ev.주말성인.삼십분.찬강좌수}개, 자리가 남은 강좌 ${ev.주말성인.삼십분.강좌수 - ev.주말성인.삼십분.찬강좌수}개), 참여할 주민이 있는지 먼저 확인합니다.`
      : evening
        ? `평일 저녁 수업은 걸어서 ${ev.저녁.걸어서분}분 거리 도서관에서 이미 열립니다. 내용이 겹치지 않는지 먼저 확인합니다.`
        : '주변의 성인 수업은 대부분 평일 낮에 열리고 신청도 잘 찹니다. 같은 내용이 가까이에 있는지 먼저 확인합니다.',
    todo: '강사, 예산, 시설 사용, 모집 조건 확인',
  })
  return out.slice(0, 3)
}

export interface RequestForm {
  people: number | string
  note: string
  reviewed: boolean
}

/** 협의 요청 등록. 요청은 공간 예약도, 개설 확정도 아니다. 외부로 보내지 않는다. */
export function addRequest(state: DemoState, slot: Slot, candidate: Candidate, form: RequestForm, now = '00:00'): DemoState {
  if (availability(state, slot, now) !== '신청 가능') throw new DemoError('선택한 시간이 더 이상 비어 있지 않습니다. 다른 시간을 골라 주세요.')
  if (candidate.kind !== '신규 강좌') throw new DemoError('대관은 예약 화면에서 신청합니다.')
  if (!form.reviewed) throw new DemoError('요청 내용을 확인해 주세요.')
  if (state.requests.some((r) => slotKey(r.slot) === slotKey(slot) && r.candidate.id === candidate.id)) throw new DemoError('같은 시간과 프로그램의 요청이 이미 있습니다.')
  const people = Number(form.people)
  if (!Number.isInteger(people) || people < 1 || people > 20) throw new DemoError('희망 인원은 1~20명으로 입력해 주세요.')
  const r: ProgramRequest = {
    id: 'REQ-' + (state.requests.length + 1),
    slot: { ...slot },
    candidate: { ...candidate },
    date: isoDate(slot.day, candidate.lead),
    people,
    note: form.note.trim(),
    status: '담당자 확인 대기',
    checks: {},
  }
  return { ...state, requests: [...state.requests, r], audit: [...state.audit, `${r.id} 협의 요청 등록 (시연, 외부 전송 없음)`] }
}

const mapRequest = (state: DemoState, id: string, f: (r: ProgramRequest) => ProgramRequest): DemoState => {
  if (!state.requests.some((r) => r.id === id)) throw new DemoError('요청을 찾을 수 없습니다.')
  return { ...state, requests: state.requests.map((r) => (r.id === id ? f(r) : r)) }
}

/** 담당자 회신(시연에서는 사람이 눌러 본다). 거절하면 강좌도 예약도 만들지 않는다. */
export function replyRequest(state: DemoState, id: string, answer: 'yes' | 'decline'): DemoState {
  return mapRequest(state, id, (r) => {
    if (r.status === '모집 준비 승인') throw new DemoError('이미 모집 준비를 승인했습니다.')
    return { ...r, status: answer === 'decline' ? '진행 어려움' : '조건 협의 중', checks: {} }
  })
}

export function setCondition(state: DemoState, id: string, condition: string, value: boolean): DemoState {
  return mapRequest(state, id, (r) => {
    if (r.status !== '조건 협의 중') throw new DemoError('조건을 협의하는 단계가 아닙니다.')
    return { ...r, checks: { ...r.checks, [condition]: value } }
  })
}

export const canOpen = (r: ProgramRequest) => r.status === '조건 협의 중' && CONDITIONS.every((c) => r.checks[c])

/** 모집 준비 승인. 다섯 조건이 모두 확인돼야 한다. 승인해도 공고 게시와 개강 확정은 남는다. */
export function approveRequest(state: DemoState, id: string): DemoState {
  return mapRequest(state, id, (r) => {
    if (!canOpen(r)) throw new DemoError('확인하지 않은 조건이 남아 있습니다.')
    return { ...r, status: '모집 준비 승인' }
  })
}

/** 단체·주민의 공간 이용 신청. 운영자가 승인하기 전까지는 '승인 대기'이고 같은 칸의 중복 신청을 막는다. */
export function addBooking(state: DemoState, slot: Slot, people: number | string, purpose: string, now = '00:00'): DemoState {
  if (availability(state, slot, now) !== '신청 가능') throw new DemoError('이미 신청되었거나 사용할 수 없는 시간입니다.')
  const n = Number(people)
  if (!Number.isInteger(n) || n < 1 || n > 20 || !purpose.trim()) throw new DemoError('신청한 곳과 1~20명의 인원을 입력해 주세요.')
  const b: Booking = { id: 'BOOK-' + (state.bookings.length + 1), slot: { ...slot }, people: n, purpose: purpose.trim(), status: '승인 대기' }
  return { ...state, bookings: [...state.bookings, b] }
}

export function decideBooking(state: DemoState, id: string, approved: boolean, now = '00:00'): DemoState {
  const b = state.bookings.find((x) => x.id === id)
  if (!b) throw new DemoError('신청을 찾을 수 없습니다.')
  if (b.status !== '승인 대기') throw new DemoError('이미 처리한 신청입니다.')
  // 신청한 뒤 시작 시각이 지났으면 승인하지 않는다(반려는 할 수 있다)
  if (approved && slotPassed(b.slot, now)) throw new DemoError('시작 시각이 지난 신청은 승인할 수 없어요. 반려해 주세요.')
  return { ...state, bookings: state.bookings.map((x) => (x.id === id ? { ...x, status: approved ? '예약 확정' : '반려' } : x)) }
}

export interface RecordInput {
  date: string
  program: string
  status: RecordStatus
  count?: number | string | null
  note?: string
  group?: string
  reserved?: number | null
}

/** 달력에 있는 날짜인가 (2026-11-31 같은 값을 거른다) */
export function isRealDate(date: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return false
  const d = new Date(date + 'T00:00:00Z')
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === date
}

/**
 * 활동일지 저장. 같은 날짜·프로그램을 다시 저장하면 새 줄을 만들지 않고 기존 기록을 고친다.
 * 아직 열리지 않은 날은 '진행'으로 저장하지 않는다(휴강, 확인 필요는 저장할 수 있다).
 */
export function saveRecord(state: DemoState, input: RecordInput, now = '23:59'): DemoState {
  const program = PROGRAMS.find((p) => p.name === input.program)
  if (!isRealDate(input.date) || !program || !['진행', '휴강', '확인 필요'].includes(input.status)) {
    throw new DemoError('기록 항목을 확인해 주세요.')
  }
  if (input.status === '진행') {
    if (input.date > TODAY) throw new DemoError('아직 열리지 않은 날은 진행으로 기록하지 않습니다.')
    if (!isOver(program, input.date, now)) throw new DemoError('아직 끝나지 않은 프로그램은 진행으로 기록하지 않습니다.')
    if (input.count === '' || input.count === null || input.count === undefined) throw new DemoError('참석 인원을 입력해 주세요.')
  }
  const count = input.status === '진행' ? Number(input.count) : null
  if (input.status === '진행' && (!Number.isInteger(count) || (count as number) < 0 || (count as number) > 100)) throw new DemoError('참석 인원을 0~100명으로 확인해 주세요.')
  const existing = state.journal.find((x) => x.date === input.date && x.program === input.program)
  const group = input.group ?? existing?.group
  const clean = {
    date: input.date,
    program: input.program,
    status: input.status,
    count,
    note: input.note ?? existing?.note ?? '',
    ...(group ? { group } : {}),
    reserved: input.reserved ?? existing?.reserved ?? null,
  }
  const journal = existing ? state.journal.map((x) => (x === existing ? { ...x, ...clean } : x)) : [...state.journal, { ...clean, id: 'log' + state.journal.length }]
  const line = `${input.date} ${input.program} ${existing ? '정정' : '저장'}: ${input.status}${count !== null ? ' ' + count + '명' : ''}`
  return { ...state, journal, audit: [...state.audit, line] }
}

export interface ProgramRow {
  name: string
  kind: ProgramKind
  done: number
  people: number
  /** 회당 평균(소수 첫째 자리) */
  avg: number
  off: number
  pending: number
}

export interface ProjectRow {
  name: string
  done: number
  people: number
  /** 진행한 활동에 온 단체 수(중복 없이) */
  groups: number
  off: number
  pending: number
}

export interface Summary {
  rows: JournalRecord[]
  programs: number
  sessions: number
  people: number
  cancel: number
  pending: number
  /** 진행한 단체 체험에 온 단체 수(중복 없이) */
  groups: number
  byProgram: ProgramRow[]
  /** 사업별 합계. 보고서는 사업마다 따로 낸다 */
  byProject: ProjectRow[]
}

/** 월간 집계. 합계는 코드가 계산한다. '확인 필요'는 진행 실적에도 휴강에도 넣지 않는다. */
export function summary(state: DemoState, month: string): Summary {
  const rows = state.journal.filter((r) => r.date.startsWith(month)).sort((a, b) => (a.date + a.program).localeCompare(b.date + b.program))
  const done = rows.filter((r) => r.status === '진행')
  const byProgram = PROGRAMS.filter((p) => rows.some((r) => r.program === p.name)).map((p) => {
    const mine = rows.filter((r) => r.program === p.name)
    const d = mine.filter((r) => r.status === '진행')
    const people = d.reduce((n, r) => n + (r.count ?? 0), 0)
    return {
      name: p.name,
      kind: p.kind,
      done: d.length,
      people,
      avg: d.length ? Math.round((people / d.length) * 10) / 10 : 0,
      off: mine.filter((r) => r.status === '휴강').length,
      pending: mine.filter((r) => r.status === '확인 필요').length,
    }
  })
  const names = [...PROJECTS.filter((p) => rows.some((r) => projectOf(r) === p)), ...new Set(rows.map(projectOf).filter((p) => !(PROJECTS as readonly string[]).includes(p)))]
  const byProject = names.map((name) => {
    const mine = rows.filter((r) => projectOf(r) === name)
    const d = mine.filter((r) => r.status === '진행')
    return {
      name,
      done: d.length,
      people: d.reduce((n, r) => n + (r.count ?? 0), 0),
      groups: new Set(d.filter((r) => r.group).map((r) => r.group)).size,
      off: mine.filter((r) => r.status === '휴강').length,
      pending: mine.filter((r) => r.status === '확인 필요').length,
    }
  })
  return {
    rows,
    programs: new Set(done.map((r) => r.program)).size,
    sessions: done.length,
    people: done.reduce((n, r) => n + (r.count ?? 0), 0),
    cancel: rows.filter((r) => r.status === '휴강').length,
    pending: rows.filter((r) => r.status === '확인 필요').length,
    groups: new Set(done.filter((r) => r.group).map((r) => r.group)).size,
    byProgram,
    byProject,
  }
}

export interface Draft {
  date: string
  program: string
  status: RecordStatus
  count: number | null
  note: string
  group?: string
  reserved?: number
  /** 운영자에게 되묻는 이유(있으면 저장 전에 확인한다) */
  ask?: string
}

const DAY_WORDS: Record<string, number> = { 월: 0, 화: 1, 수: 2, 목: 3, 금: 4, 토: 5, 일: 6 }

/**
 * 글에서 인원으로 읽을 수를 모두 꺼낸다. 부호, 소수, 네 자리 이상, 100 넘는 수가 하나라도 있으면 거절한다
 * (숫자의 일부만 떼어 '-1명'을 1명으로, '1000명'을 0명으로 읽지 않으려고). withUnit이면 '○명' 꼴만 본다.
 */
export function readCounts(text: string, withUnit: boolean): number[] {
  // 수 앞뒤의 부호(-, −, –, +), 소수점, 쉼표, 지수 표기까지 한 덩어리로 읽고 덩어리 전체를 검사한다('.5명'을 5명으로, '−1명'을 1명으로 읽지 않는다)
  const token = /[-−–+]?\.?\d+(?:[.,]\d+)*(?:[eE][-+]?\d+)?/g
  const vals = [...text.matchAll(token)].filter((m) => !withUnit || /^\s*명/.test(text.slice((m.index ?? 0) + m[0].length))).map((m) => m[0])
  for (const v of vals) if (!/^\d{1,3}$/.test(v) || Number(v) > 100) throw new DemoError('인원은 0~100 사이의 정수로 적어 주세요.')
  return vals.map(Number)
}

const DATE_WORD = /(오늘|그저께|어제|내일|모레|다음\s*주\s*[월화수목금토일]요일|\d{1,2}월\s*\d{1,2}일)/g
const DAY_OFFSET: Record<string, number> = { 오늘: 0, 어제: -1, 그저께: -2, 내일: 1, 모레: 2 }

/** 그 프로그램이 그 날짜에 이미 끝났는가(오늘이면 끝나는 시각과 지금 시각을 견준다) */
export const isOver = (p: Program, date: string, now: string) => date < TODAY || (date === TODAY && minutes(now) >= minutes(p.end))

/** 말에 프로그램 이름(줄임말)이 들어 있는가 */
export const mentionsProgram = (text: string) => PROGRAMS.some((p) => p.alias.some((a) => text.includes(a)))

/** 기록 초안으로 읽는 프로그램 이름의 꼴(별칭 뒤에 '만들기', '체험', '모임'을 붙여도 된다) */
const PROG_FORMS: Record<string, string> = {
  P1: '모나카(?: 만들기)?(?: 체험)?',
  P2: '찹쌀떡(?: 만들기)?(?: 체험)?',
  P3: '(?:젓가락 받침|젓가락|받침)(?: 만들기)?(?: 체험)?',
  P4: '(?:어르신 )?제과(?: 모임)?',
}
const DATE_FORM = '(오늘|그저께|어제|내일|모레|다음 ?주 [월화수목금토일]요일|\\d{1,2}월 ?\\d{1,2}일)'
const COUNT_TAIL = '(?: ?(?:왔어요|왔어|왔습니다|오셨어요|참석했어요|참석|이요|요|입니다|이에요))?'
const REST_FORM = '(?:쉬었어요|쉬었어|쉬었습니다|휴강했어요|휴강이에요|휴강입니다|취소됐어요|취소됐어|취소되었어요|못 ?했어요|안 ?했어요)'
const AWAY_FORM = '(?: 하는)? (?:아이들|학생들|단체|어르신들|선생님|강사님?)(?:이|가|은|는)?(?: ' + DATE_FORM + ')? (?:못 온대요|못 온대|못 온다고 했어요|안 온대요|아프대요)'

/**
 * 말 한 줄을 기록 초안으로 바꾸는 **시연용 규칙**이다. 실제 AI가 아니다.
 * 낱말을 골라 읽지 않고, 문장 전체가 정해 둔 꼴과 맞을 때만 읽는다. 그 밖의 말은 확정하지 않고 다시 적게 한다.
 * - 인원: [날짜] 프로그램 [날짜] N명 [왔어요·이요 등]. 고쳐 말한 'N명 아니고 M명'은 M을 쓴다.
 * - 휴강: [날짜] 프로그램 [날짜] 쉬었어요·취소됐어요·못 했어요 등.
 * - 못 온다는 연락: [날짜] 프로그램 (하는) 아이들·단체·선생님(이) [날짜] 못 온대요 → 확인 필요.
 * 날짜는 하나만(오늘·어제·그저께·내일·모레·다음 주 ○요일·○월 ○일. 없으면 오늘). 연도나 '2026-10-27' 같은 꼴은 읽지 않는다.
 * 아직 열리지 않았거나 오늘 아직 끝나지 않은 프로그램의 인원은 기록하지 않는다.
 */
export function parseUtterance(text: string, now = '23:59'): Draft {
  const t = text.trim().replace(/\s+/g, ' ').replace(/[.!~]+$/, '')
  if (!t) throw new DemoError('남길 말을 적어 주세요.')
  const found = PROGRAMS.filter((p) => p.alias.some((a) => t.includes(a)))
  if (found.length === 0) throw new DemoError('어느 프로그램인지 찾지 못했어요. 프로그램 이름을 넣어 주세요.')
  if (found.length > 1) throw new DemoError('한 번에 한 프로그램만 읽어요. 나눠서 남겨 주세요.')
  const p = found[0]
  if ([...t.matchAll(DATE_WORD)].length > 1) throw new DemoError('날짜가 둘 이상 나와요. 날짜 하나만 적어 주세요.')
  const prog = PROG_FORMS[p.id]
  const head = `^(?:${DATE_FORM} )?(?:${prog})(?: ${DATE_FORM})?`
  const mCount = t.match(new RegExp(`${head} (?:(\\d{1,3}) ?명 아니고 )?(\\d{1,3}) ?명${COUNT_TAIL}$`))
  const mRest = t.match(new RegExp(`${head} ${REST_FORM}$`))
  const mAway = t.match(new RegExp(`${head}${AWAY_FORM}$`))
  const m = mCount ?? mRest ?? mAway
  if (!m) throw new DemoError('정해 둔 짧은 문장만 읽어요. 예: "어제 젓가락 받침 12명 왔어요", "오늘 제과 모임 쉬었어요"')
  const w = m[1] ?? m[2] ?? (m === mAway ? m[3] : undefined)
  let date = TODAY
  if (w) {
    const md = w.match(/(\d{1,2})월 ?(\d{1,2})일/)
    const nx = w.match(/다음 ?주 ([월화수목금토일])요일/)
    if (md) date = `${TODAY.slice(0, 4)}-${md[1].padStart(2, '0')}-${md[2].padStart(2, '0')}`
    else if (nx) date = isoDate(DAY_WORDS[nx[1]], 7)
    else date = isoDate(TODAY_INDEX + DAY_OFFSET[w])
    if (!isRealDate(date)) throw new DemoError('달력에 없는 날짜예요.')
  }
  const plan = WEEK_PLAN.find((x) => x.programId === p.id && isoDate(x.day) === date)
  const base = { date, program: p.name, ...(plan?.group ? { group: plan.group } : {}), ...(plan?.reserved ? { reserved: plan.reserved } : {}) }
  if (mAway && !mCount) {
    return { ...base, status: '확인 필요', count: null, note: '못 온다는 연락, 진행 여부 미확인', ask: '못 온다는 말만으로는 쉬었는지 알 수 없어요. 쉬었나요?' }
  }
  if (mRest && !mCount) return { ...base, status: '휴강', count: null, note: '' }
  const count = Number(mCount![4])
  // 고쳐 말한 앞의 수까지 0~100인지 본다
  if (count > 100 || (mCount![3] !== undefined && Number(mCount![3]) > 100)) throw new DemoError('인원은 0~100 사이의 정수로 적어 주세요.')
  if (date > TODAY) throw new DemoError('아직 열리지 않은 날이에요. 인원은 끝난 뒤에 남겨 주세요.')
  if (!isOver(p, date, now)) throw new DemoError('아직 끝나지 않았어요. 인원은 끝난 뒤에 남겨 주세요.')
  const draft: Draft = { ...base, status: '진행', count, note: '' }
  if (!plan && date >= WEEK_START && date <= isoDate(6)) draft.ask = `그날은 ${p.name} 일정이 없어요. 날짜가 맞나요?`
  return draft
}

/* ------------------------------------------------------------------ */
/* 채움이 먼저 묻는 흐름                                                 */
/* 운영자가 문장을 지어내지 않아도 되게, 프로그램이 끝난 뒤 채움이 묻고 운영자는 누르거나 짧게 답한다. */
/* ------------------------------------------------------------------ */

export const minutes = (hhmm: string) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3, 5))

/** 채움이 묻는 시각: 끝나고 10분 뒤 */
export function askTime(p: Program): string {
  const m = minutes(p.end) + 10
  return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0')
}

/** '오전 11:10', '오후 3:40' */
export const clockLabel = (hhmm: string) => {
  const h = Number(hhmm.slice(0, 2))
  return `${h < 12 ? '오전' : '오후'} ${h > 12 ? h - 12 : h}:${hhmm.slice(3)}`
}

export const recordOf = (state: DemoState, s: { date: string; program: Program }) => state.journal.find((r) => r.date === s.date && r.program === s.program.name)

/** 확인 대기: '못 온다는 연락'처럼 확인 필요로 저장해 둔 기록. 곧바로 다시 묻지는 않고 확인할 목록에 남긴다 */
export type SessionState = '기록됨' | '확인 대기' | '답 기다림' | '아직'

export function sessionState(state: DemoState, session: Session, now: string): SessionState {
  const rec = recordOf(state, session)
  if (rec) return rec.status === '확인 필요' ? '확인 대기' : '기록됨'
  if (session.date < TODAY) return '답 기다림'
  return session.date === TODAY && minutes(now) >= minutes(askTime(session.program)) ? '답 기다림' : '아직'
}

/** 지금 물어야 하는 일정: 오늘 끝난 것을 먼저, 그다음 이번 주의 지난 날에 빠진 기록(가까운 날 먼저). */
export function dueSessions(state: DemoState, now: string): Session[] {
  const out: Session[] = []
  for (let day = TODAY_INDEX; day >= 0; day--) for (const s of sessionsOn(day)) if (sessionState(state, s, now) === '답 기다림') out.push(s)
  return out
}

/** 이번 달에 확인 대기로 남은 기록 */
export function pendingSessions(state: DemoState): Session[] {
  // 이번 주 일정만 보지 않고, 이번 달 일지에서 확인 필요로 남은 기록을 모두 모은다(일정에 없는 날짜로 남긴 기록도 빠지지 않게)
  return state.journal
    .filter((r) => r.status === '확인 필요' && r.date.startsWith(TODAY.slice(0, 7)))
    .map((r) => ({ program: PROGRAMS.find((p) => p.name === r.program)!, date: r.date, day: weekday(r.date), group: r.group, reserved: r.reserved ?? undefined }))
    .sort((a, b) => (b.date + a.program.start).localeCompare(a.date + b.program.start))
}

/** 그 프로그램의 평소 인원(그 날짜 전의 진행 기록 가운데 최근 4회 평균). 기록이 없으면 null */
export function usualCount(state: DemoState, programName: string, before: string): number | null {
  const past = state.journal
    .filter((r) => r.program === programName && r.status === '진행' && r.count !== null && r.date < before)
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, 4)
  if (past.length === 0) return null
  return Math.round(past.reduce((n, r) => n + (r.count as number), 0) / past.length)
}

/** 한 일정에 대해 운영자가 지금까지 답한 것 */
export interface Check {
  programId: string
  date: string
  held?: '진행' | '휴강'
  count?: number
  /** 예약이나 평소보다 적었던 이유(선택 질문. 건너뛰면 빈 문자열) */
  low?: string
  /** 쉰 이유(선택 질문) */
  reason?: string
  /** 따로 남길 일의 종류(선택 질문) */
  extra?: string
  /** 따로 남길 일을 자유롭게 적은 말 */
  memo?: string
}

export type CheckStep = 'held' | 'count' | 'low' | 'reason' | 'extra' | 'memo' | 'confirm'

export interface Question {
  step: CheckStep
  text: string
  required: boolean
  options: string[]
  input?: 'number' | 'text'
}

export const SKIP = '건너뛰기'
export const DIRECT = '직접 입력'
const HELD: Record<string, Check['held']> = { '네, 끝났어요': '진행', '못 했어요': '휴강' }
/** 글로 한 진행 여부 답으로 받는 짧은 말(띄어쓰기·문장부호를 뺀 꼴) */
const HELD_YES = new Set(['네', '예', '끝났어요', '네끝났어요', '잘끝났어요', '네잘끝났어요', '했어요', '네했어요', '진행했어요', '마쳤어요', '네마쳤어요', '끝났습니다'])
const HELD_NO = new Set(['못했어요', '안했어요', '쉬었어요', '취소됐어요', '취소되었어요', '휴강했어요', '휴강이에요', '못했습니다', '쉬었습니다'])
const EXTRA: Record<string, { label: string; ask: string }> = {
  '재료가 모자랐어요': { label: '재료 부족', ask: '무엇이 모자랐나요?' },
  '시설 문제': { label: '시설 문제', ask: '어디가 문제인가요?' },
  '쓴 돈': { label: '쓴 돈', ask: '얼마를 어디에 쓰셨나요?' },
  '직접 적기': { label: '메모', ask: '남길 말을 적어 주세요.' },
}

const programOf = (c: { programId: string }) => programById(c.programId)

/** 그 날 그 프로그램의 일정 정보. 이번 주 일정에 없으면 이미 있는 기록(단체·예약 인원)에서 찾는다 */
export function sessionOf(state: DemoState, c: { programId: string; date: string }): Session {
  const program = programOf(c)
  const plan = WEEK_PLAN.find((x) => x.programId === c.programId && isoDate(x.day) === c.date)
  const rec = state.journal.find((r) => r.date === c.date && r.program === program.name)
  return { program, date: c.date, day: weekday(c.date), group: plan?.group ?? rec?.group, reserved: plan?.reserved ?? rec?.reserved ?? undefined }
}

/** 몇 명쯤 올지: 예약 인원이 있으면 그것, 없으면 평소 인원 */
export function expected(state: DemoState, c: { programId: string; date: string }): { n: number; by: '예약' | '평소' } | null {
  const s = sessionOf(state, c)
  if (s.reserved) return { n: s.reserved, by: '예약' }
  const u = usualCount(state, s.program.name, c.date)
  return u === null ? null : { n: u, by: '평소' }
}

/** 예상의 60% 이하면 '적었다'고 보고 이유를 한 번 묻는다(선택 질문) */
export const isLow = (count: number, n: number | null) => n !== null && n >= 5 && count <= n * 0.6

export function checkStep(state: DemoState, c: Check): CheckStep {
  if (!c.held) return 'held'
  if (c.held === '휴강') return c.reason === undefined ? 'reason' : 'confirm'
  if (c.count === undefined) return 'count'
  if (isLow(c.count, expected(state, c)?.n ?? null) && c.low === undefined) return 'low'
  if (c.extra === undefined) return 'extra'
  if (c.extra !== '' && c.memo === undefined) return 'memo'
  return 'confirm'
}

/** 질문 앞에 붙이는 말 */
export function intro(state: DemoState, c: Check): string {
  const s = sessionOf(state, c)
  const rec = recordOf(state, s)
  if (rec?.status === '확인 필요') return `${dateWord(c.date)} 기록에 인원이 비어 있어요.`
  if (c.date === TODAY) return s.program.kind === '단체 체험' ? '방금 체험이 끝났어요.' : '방금 모임이 끝났어요.'
  return `${dateWord(c.date)} 기록이 비어 있어요.`
}

/** 지금 물을 질문. 꼭 답할 질문은 진행 여부와 인원 두 가지뿐이고 나머지는 건너뛸 수 있다. */
export function question(state: DemoState, c: Check): Question {
  const step = checkStep(state, c)
  const kind = programOf(c).kind
  if (step === 'held') return { step, text: '잘 끝났나요?', required: true, options: Object.keys(HELD) }
  if (step === 'count') {
    const e = expected(state, c)
    if (!e) return { step, text: '몇 분 오셨어요?', required: true, options: [], input: 'number' }
    const options = e.by === '예약' ? [`${e.n}명 그대로`, `${e.n - 1}명`, `${e.n - 2}명`] : [`${e.n - 1}명`, `${e.n}명`, `${e.n + 1}명`]
    const text = e.by === '예약' ? `몇 분 오셨어요? 예약은 ${e.n}명이었어요.` : `몇 분 오셨어요? 평소 ${e.n}명쯤 와요.`
    return { step, text, required: true, options: options.filter((o) => parseInt(o, 10) >= 0), input: 'number' }
  }
  if (step === 'low') {
    const e = expected(state, c)!
    return { step, text: `${e.by === '예약' ? `예약(${e.n}명)` : `평소(${e.n}명쯤)`}보다 적었네요. 이유를 남길까요?`, required: false, options: ['단체 사정', '날씨', '잘 모르겠음', SKIP] }
  }
  if (step === 'reason') {
    const options = kind === '단체 체험' ? ['단체가 취소함', '시설 사정', '재료 사정', SKIP] : ['시설 사정', '공휴일·행사', '진행자 사정', SKIP]
    return { step, text: '쉰 이유를 남길까요?', required: false, options }
  }
  if (step === 'extra') return { step, text: '따로 남길 일이 있나요?', required: false, options: ['없어요', ...Object.keys(EXTRA)] }
  if (step === 'memo') return { step, text: EXTRA[c.extra as string]?.ask ?? EXTRA['직접 적기'].ask, required: false, options: [SKIP], input: 'text' }
  return { step, text: '이렇게 기록할게요.', required: true, options: ['저장', '다시 답하기'] }
}

/** 질문에 답한다(누른 답). 고를 수 없는 답은 받지 않는다. */
export function answer(state: DemoState, c: Check, value: string): Check {
  const q = question(state, c)
  const v = value.trim()
  if (q.step === 'held') {
    if (!HELD[v]) throw new DemoError('보기에서 골라 주세요.')
    return { ...c, held: HELD[v] }
  }
  if (q.step === 'count') {
    const m = v.match(/^(\d{1,3})\s*(명|명 그대로)?$/)
    const n = m ? Number(m[1]) : NaN
    if (!Number.isInteger(n) || n < 0 || n > 100) throw new DemoError('참석 인원을 0~100 사이의 수로 적어 주세요.')
    return { ...c, count: n }
  }
  if (q.step === 'low') return { ...c, low: v === SKIP ? '' : v }
  if (q.step === 'reason') return { ...c, reason: v === SKIP ? '' : v }
  if (q.step === 'extra') {
    if (!q.options.includes(v)) throw new DemoError('보기에서 골라 주세요.')
    return { ...c, extra: v === '없어요' ? '' : v }
  }
  if (q.step === 'memo') return { ...c, memo: v === SKIP ? '' : v.slice(0, 200) }
  throw new DemoError('저장하거나 다시 답해 주세요.')
}

/**
 * 글로 한 답을 지금 질문의 답으로 읽는 **시연용 규칙**이다(실제 AI가 아니다).
 * 진행 여부는 '네·끝났어요'와 '못 했어요·취소', 인원은 숫자 하나를 읽는다. 선택 질문에는 적은 말을 그대로 남긴다.
 */
export function answerText(state: DemoState, c: Check, text: string): Check {
  const q = question(state, c)
  const t = text.trim()
  if (!t) throw new DemoError('남길 말을 적어 주세요.')
  if (q.step === 'held') {
    // 정해 둔 짧은 답과 띄어쓰기·문장부호를 빼고 똑같을 때만 읽는다. 그 밖의 말('처음엔 못 했지만 결국 끝났어요', '진행 중이네요')은 보기로 다시 고르게 한다
    const k = t.replace(/[\s,.!~?]/g, '')
    if (HELD_YES.has(k)) return answer(state, c, '네, 끝났어요')
    if (HELD_NO.has(k)) return answer(state, c, '못 했어요')
    throw new DemoError('끝났는지, 못 했는지 보기에서 골라 주세요.')
  }
  if (q.step === 'count') {
    // 숫자 하나와 짧은 꼬리말만 받는다('14명', '14명 왔어요'). '14명은 아니에요', '.5명', '−1명'은 받지 않는다
    const k = t.replace(/\s/g, '').replace(/(?<=\D)[.!~]+$/, '')
    const m = k.match(/^(\d{1,3})명?(이요|요|왔어요|오셨어요|이에요|입니다|참석)?$/)
    if (!m || Number(m[1]) > 100) throw new DemoError('인원은 숫자만 적어 주세요. 예: 14명')
    return answer(state, c, m[1])
  }
  if (q.step === 'extra') {
    // '없어요', '아니요'와 똑같을 때만 남길 일이 없다고 본다('없어진 재료가 있어요'는 메모로 남긴다)
    if (['없어요', '없음', '없습니다', '없어', '아니요', '아니오', '아뇨'].includes(t.replace(/[\s,.!~?]/g, ''))) return answer(state, c, '없어요')
    return { ...c, extra: '직접 적기', memo: t.slice(0, 200) }
  }
  if (q.step === 'memo') return answer(state, c, t)
  if (q.step === 'low' || q.step === 'reason') return answer(state, c, t.slice(0, 100))
  throw new DemoError("'저장'을 누르거나 다시 답해 주세요.")
}

/** 답한 내용으로 만들 기록 */
export function checkRecord(state: DemoState, c: Check): RecordInput {
  const s = sessionOf(state, c)
  const notes: string[] = []
  if (c.low) notes.push(`${expected(state, c)?.by === '예약' ? '예약' : '평소'}보다 적음: ${c.low}`)
  if (c.reason) notes.push('사유: ' + c.reason)
  if (c.extra) notes.push(EXTRA[c.extra]?.label + (c.memo ? ': ' + c.memo : ''))
  return {
    date: c.date,
    program: s.program.name,
    status: c.held === '휴강' ? '휴강' : '진행',
    count: c.held === '휴강' ? null : c.count,
    note: notes.join(' / '),
    ...(s.group ? { group: s.group } : {}),
    reserved: s.reserved ?? null,
  }
}

/** 기록을 한 줄로 */
export function recordLine(r: { status: RecordStatus; count?: number | string | null; note?: string }): string {
  const head = r.status === '진행' ? `${r.count}명 참석` : r.status
  return r.note ? `${head} · ${r.note}` : head
}

export interface ChatLine {
  from: 'bot' | 'me'
  text: string
  optional?: boolean
}

/** 지금까지 주고받은 말(이미 답한 질문과 답). 화면은 이 뒤에 지금 물을 질문을 붙인다. 첫 질문은 화면이 일정 카드와 함께 그린다. */
export function transcript(state: DemoState, c: Check): ChatLine[] {
  const out: ChatLine[] = []
  let cur: Check = { programId: c.programId, date: c.date }
  const said = (value: string | undefined, shown: string) => {
    if (value === undefined) return false
    const q = question(state, cur)
    out.push({ from: 'bot', text: q.text, optional: !q.required }, { from: 'me', text: shown })
    return true
  }
  if (!said(c.held, c.held === '진행' ? '네, 끝났어요' : '못 했어요')) return out
  cur = { ...cur, held: c.held }
  if (c.held === '휴강') {
    if (said(c.reason, c.reason || SKIP)) cur = { ...cur, reason: c.reason }
    return out
  }
  if (!said(c.count === undefined ? undefined : String(c.count), `${c.count}명`)) return out
  cur = { ...cur, count: c.count }
  if (checkStep(state, cur) === 'low') {
    if (!said(c.low, c.low || SKIP)) return out
    cur = { ...cur, low: c.low }
  }
  if (!said(c.extra, c.extra || '없어요')) return out
  cur = { ...cur, extra: c.extra }
  if (c.extra) said(c.memo, c.memo || SKIP)
  return out
}
