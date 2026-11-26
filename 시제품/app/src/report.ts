/**
 * 보고서 초안 확인 규칙. 화면과 분리해 두고 테스트한다.
 * 초안은 언어모델(별도 작업 창의 Claude)이 집계 파일과 지침만 보고 미리 쓴 예시다(시제품/월간보고/월간보고_초안_예시.md).
 * 이 화면은 그 초안을 새로 쓰지 않는다. 코드가 하는 일은 셋이다.
 *   1) 초안 표의 숫자를 지금 집계와 대조한다.
 *   2) 초안이 스스로 '확인 필요'라고 적은 곳과 특이사항을 '확인할 곳'으로 뽑는다.
 *   3) 운영자가 고치거나 뺀 내용을 반영해 파일로 내보낸다.
 */
import { projectOf } from './model'
import type { JournalRecord, Summary } from './model'

export type BlockType = 'h1' | 'h2' | 'p' | 'quote' | 'li' | 'table' | 'hr'

export interface Block {
  id: string
  type: BlockType
  text: string
  /** 목록 아래에 붙은 줄(들여 쓴 '- ') */
  sub: string[]
  rows: string[][]
  /** 몇 번째 절에 있는가(1절 = 1). 제목 앞이면 0 */
  section: number
}

/** 초안(마크다운의 일부)을 문단 단위로 나눈다. 서식별 초안은 문단 id가 겹치지 않게 prefix를 달리한다 */
export function parseDraft(md: string, prefix = 'b'): Block[] {
  const out: Block[] = []
  let section = 0
  const add = (type: BlockType, text: string) => {
    const b: Block = { id: prefix + out.length, type, text, sub: [], rows: [], section }
    out.push(b)
    return b
  }
  for (const raw of md.replace(/\r/g, '').split('\n')) {
    const line = raw.trimEnd()
    if (!line.trim()) continue
    const last = out[out.length - 1]
    if (line.startsWith('# ')) add('h1', line.slice(2))
    else if (line.startsWith('## ')) {
      const m = line.match(/^##\s*(\d+)\./)
      section = m ? Number(m[1]) : section
      out.push({ id: prefix + out.length, type: 'h2', text: line.slice(3), sub: [], rows: [], section })
    } else if (line.startsWith('> ')) add('quote', line.slice(2))
    else if (/^\s+- /.test(line) && last?.type === 'li') last.sub.push(line.replace(/^\s+- /, ''))
    else if (line.startsWith('- ')) add('li', line.slice(2))
    else if (line.startsWith('|')) {
      const cells = line.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim())
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue
      const t = last?.type === 'table' ? last : add('table', '')
      t.rows.push(cells)
    } else if (/^-{3,}$/.test(line.trim())) add('hr', '')
    else add('p', line)
  }
  return out
}

/** **굵게** 표시를 뺀 글 */
export const plain = (s: string) => s.replace(/\*\*/g, '')

export interface Mismatch {
  row: string
  col: number
  want: number
  got: string
}

export const DRAFT_HEADER = ['프로그램', '진행 횟수', '참석 연인원', '회당 평균', '휴강', '확인 대기']

/**
 * 초안 2절 표(프로그램, 진행 횟수, 참석 연인원, 회당 평균, 휴강, 확인 대기)를 지금 집계와 대조한다.
 * 칸은 0 이상의 수만 숫자로 읽는다('-6', '6회' 같은 칸은 틀린 것으로 본다). 머리행, 빠진 행, 없는 프로그램의 행, 같은 행이 두 번 나온 것도 틀린 것으로 센다(col 0).
 */
export function compareDraft(blocks: Block[], s: Summary): { checked: number; wrong: Mismatch[] } {
  const tables = blocks.filter((b) => b.type === 'table' && b.section === 2)
  const table = tables[0]
  const [head = [], ...body] = table?.rows ?? []
  const want: [string, (number | null)[]][] = [
    ...s.byProgram.map((p): [string, (number | null)[]] => [p.name, [p.done, p.people, p.avg, p.off, p.pending]]),
    ['합계', [s.sessions, s.people, null, s.cancel, s.pending]],
  ]
  const wrong: Mismatch[] = []
  // 2절의 표는 하나여야 한다(뒤에 붙은 다른 표가 검사를 빠져나가지 않게)
  if (tables.length !== 1) wrong.push({ row: '(표)', col: 0, want: NaN, got: `2절의 표 ${tables.length}개` })
  if (head.map(plain).join('|') !== DRAFT_HEADER.join('|')) wrong.push({ row: '(머리행)', col: 0, want: NaN, got: head.join(' | ') })
  const got = new Map<string, string[]>()
  for (const r of body) {
    const name = plain(r[0])
    if (got.has(name)) wrong.push({ row: name, col: 0, want: NaN, got: '같은 행이 두 번 있음' })
    else if (!want.some(([w]) => w === name)) wrong.push({ row: name, col: 0, want: NaN, got: '집계에 없는 행' })
    if (r.length !== DRAFT_HEADER.length) wrong.push({ row: name, col: 0, want: NaN, got: '칸 수가 다름' })
    got.set(name, r.slice(1))
  }
  let checked = 0
  for (const [row, vals] of want) {
    const cells = got.get(row)
    vals.forEach((v, i) => {
      if (v === null) return
      checked += 1
      const g = plain(cells?.[i] ?? '').trim()
      if (!/^\d+(\.\d+)?$/.test(g) || Number(g) !== v) wrong.push({ row, col: i + 1, want: v, got: g })
    })
  }
  // 합계 줄의 회당 평균 칸은 계산하지 않는 칸이라 지침대로 '-'여야 한다
  const total = got.get('합계')
  if (total && plain(total[2] ?? '').trim() !== '-') wrong.push({ row: '합계', col: 3, want: NaN, got: total[2] ?? '' })
  return { checked, wrong }
}

export type SpotKind = 'check' | 'memo'

export interface Spot {
  /** 초안의 문단 id */
  id: string
  kind: SpotKind
  title: string
  detail: string
}

/**
 * 확인할 곳. 초안이 '확인 필요'라고 적은 문단(지침 4번 규칙)과, 구청 보고서에 넣을지 운영자가 정할 특이사항(5절).
 * 숫자 표와 요약은 코드 대조로 보므로 여기에 넣지 않는다.
 */
export function reviewSpots(blocks: Block[]): Spot[] {
  const out: Spot[] = []
  for (const b of blocks) {
    if (b.type !== 'li' && b.type !== 'p') continue
    const all = plain([b.text, ...b.sub].join(' '))
    const head = plain(b.text)
    const cut = head.indexOf(':')
    const title = cut > 0 ? head.slice(0, cut).trim() : head.slice(0, 24)
    const rest = cut > 0 ? head.slice(cut + 1).trim() : head
    if (b.section === 5 && b.type === 'li') out.push({ id: b.id, kind: 'memo', title, detail: rest })
    else if ((b.section === 4 && b.type === 'li') || (b.section > 2 && /확인\s*필요/.test(all))) out.push({ id: b.id, kind: 'check', title, detail: rest })
  }
  return out
}

/** '[확인 필요: …]' 표시 하나. 서식별 초안에서 기록에 없어 채우지 못한 칸이다 */
export const NEED = /\[확인 필요:?\s*([^\]]*)\]/

/** '[확인 필요: …]' 표시를 뺀 글 */
export const withoutNeeds = (s: string) => s.replace(/\[확인 필요[^\]]*\]/g, '')

/** 서식의 대상이 한 사업이 아니라 조합 전체일 때 적는 말(시제품/서식별초안/서식_목록.json의 '대상 사업') */
export const ALL_PROJECTS = '전체 사업'

/** 한 범위(전체, 사업 하나, 프로그램 하나)의 집계 값 */
interface Tally {
  done: number
  people: number
  groups: number
  off: number
  pending: number
  /** 회당 평균(소수 첫째 자리) */
  avg: number
}

type Unit = '회' | '명' | '곳' | '건' | '팀'

/** 글에 나온 이름 하나. total은 '총계·합계·전체'처럼 서식의 대상 전체를 가리키는 말이다 */
interface Mention {
  kind: 'project' | 'program' | 'total'
  name: string
  start: number
  end: number
}

/** 단위가 붙은 수. 소수('18.7명')도 한 수로 읽는다. '1회차', '1회당'처럼 횟수가 아닌 것은 뺀다 */
const UNIT_NUMBER = /(\d[\d,]*(?:\.\d+)?)\s*(회(?![차당])|명|곳|건|팀)/g
const average = (people: number, done: number) => (done ? Math.round((people / done) * 10) / 10 : 0)
const DAY = /(\d{1,2})월\s*(\d{1,2})일/g
/** '10월 1일~31일'처럼 기간으로 적은 것. 하루를 가리키는 날짜로 보지 않는다 */
const DAY_RANGE = /\d{1,2}월\s*\d{1,2}일\s*[~∼–-]\s*(?:\d{1,2}월\s*)?\d{1,2}일/g
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/** 기록 묶음의 집계. 월간 집계(model.ts의 summary)와 같은 기준이다: '확인 필요'는 진행에도 휴강에도 넣지 않는다 */
function tally(rows: JournalRecord[]): Tally {
  const done = rows.filter((r) => r.status === '진행')
  const people = done.reduce((n, r) => n + (r.count ?? 0), 0)
  return {
    done: done.length,
    people,
    avg: average(people, done.length),
    groups: new Set(done.filter((r) => r.group).map((r) => r.group)).size,
    off: rows.filter((r) => r.status === '휴강').length,
    pending: rows.filter((r) => r.status === '확인 필요').length,
  }
}

/**
 * 서식별 초안의 숫자 대조. 초안에 나오는 횟수와 인원(○회, ○명, ○곳, ○건, ○팀)을, 그 수가 적힌 자리의 사업·프로그램·날짜에 해당하는 집계 값과 견준다.
 * 집계 어딘가에 있는 수라도 자리가 다르면 틀린 것으로 본다(다른 사업의 횟수, 다른 날의 인원, 휴강한 날의 인원).
 *
 * 글은 문장 단위로, 표는 줄 단위로 본다. 수 하나를 어느 값과 견줄지는 이렇게 정한다.
 *   1) 날짜(○월 ○일)가 있으면 그날의 기록과 견준다. 프로그램이나 사업 이름이 함께 있으면 그 기록만 본다.
 *      '명'은 진행한 기록의 참석 인원, 바로 앞에 '예약'이 있으면 예약 인원, '회·건'은 그날 기록 수다. '10월 1일~31일' 같은 기간은 날짜로 보지 않는다.
 *   2) 날짜가 없고 한 사업(과 그 사업의 프로그램)만 나오면: 프로그램 이름 바로 뒤에 붙은 수는 그 프로그램의 값, 나머지는 그 사업의 값과 견준다.
 *      사업 이름 없이 프로그램만 여럿이면 프로그램 하나의 값이거나 적힌 프로그램을 합친 값이어야 한다.
 *   3) 사업이 여럿이거나 '총계·합계·전체'가 섞여 있으면 수 바로 앞에 적힌 이름의 값과 견준다.
 *   4) 아무 이름도 없으면 서식의 대상 사업(target) 값과 견준다. 대상이 '전체 사업'이면 전체 합계다.
 * '회'는 진행 횟수('휴강'이 붙어 있으면 휴강 횟수), '명'은 참석 연인원('평균·회당'이 붙어 있으면 회당 평균), '곳·팀'은 방문 단체 수, '건'은 진행·휴강·확인 대기 가운데 하나와 같아야 한다.
 * 사업 이름은 가운데 말을 줄여 적어도('구청 지원사업') 다른 사업과 헷갈리지 않으면 같은 사업으로 본다.
 *
 * '[확인 필요: …]' 안의 글은 보지 않는다. 날짜·요일·시각·장소가 맞는지, 진행한 날을 빠뜨렸는지, 글자로 쓴 수('네 번')는 보지 않는다.
 */
export function checkNumbers(blocks: Block[], s: Summary, target: string = ALL_PROJECTS): { checked: number; wrong: Mismatch[] } {
  const year = s.rows[0]?.date.slice(0, 4) ?? ''
  const projects = new Map<string, Tally>(s.byProject.map((p) => [p.name, { ...p, avg: average(p.people, p.done) }]))
  // 프로그램별 방문 단체 수는 월간 집계 표에 없어 기록에서 센다
  const programs = new Map<string, Tally>(s.byProgram.map((p) => [p.name, { ...p, groups: tally(s.rows.filter((r) => r.program === p.name)).groups }]))
  const targetTally: Tally | undefined = target === ALL_PROJECTS ? { done: s.sessions, people: s.people, groups: s.groups, off: s.cancel, pending: s.pending, avg: average(s.people, s.sessions) } : projects.get(target)
  /** 프로그램이 속한 사업 */
  const home = new Map<string, Set<string>>()
  for (const r of s.rows) home.set(r.program, (home.get(r.program) ?? new Set<string>()).add(projectOf(r)))

  const shortOf = (name: string) => {
    const t = name.split(/\s+/)
    return t.length > 2 ? t[0] + ' ' + t[t.length - 1] : null
  }
  const names = [...projects.keys()]
  const projectRe = names.map((name): [string, RegExp] => {
    const t = name.split(/\s+/)
    const short = shortOf(name)
    const loose = short !== null && names.filter((x) => shortOf(x) === short).length === 1 && !names.includes(short)
    const src = loose ? `${esc(t[0])}(?:\\s+${t.slice(1, -1).map(esc).join('\\s+')})?\\s+${esc(t[t.length - 1])}` : t.map(esc).join('\\s*')
    return [name, new RegExp(src, 'g')]
  })

  const mentionsIn = (text: string): Mention[] => {
    const out: Mention[] = []
    const add = (kind: Mention['kind'], name: string, re: RegExp) => {
      for (const m of text.matchAll(re)) out.push({ kind, name, start: m.index ?? 0, end: (m.index ?? 0) + m[0].length })
    }
    for (const [name, re] of projectRe) add('project', name, re)
    for (const name of programs.keys()) add('program', name, new RegExp(esc(name), 'g'))
    add('total', '', /총계|합계|전체/g)
    return out.sort((a, b) => a.start - b.start)
  }
  const tallyOf = (m: Mention) => (m.kind === 'project' ? projects.get(m.name) : m.kind === 'program' ? programs.get(m.name) : targetTally)
  /** 이름과 수 사이에 조사·괄호·다른 수밖에 없는가('찹쌀떡 만들기 체험 4회(68명)'의 68명까지) */
  const adjacent = (gap: string) => /^[\s(（)）,·:：은는이가을를]*$/.test(gap.replace(UNIT_NUMBER, ''))

  /** 날짜가 없는 글에서 이 수가 견줄 범위(들). 어느 하나와 같으면 맞는 것으로 본다 */
  const scopes = (ms: Mention[], text: string, start: number): (Tally | undefined)[] => {
    if (!ms.length) return [targetTally]
    const projs = [...new Set(ms.filter((m) => m.kind === 'project').map((m) => m.name))]
    const progs = [...new Set(ms.filter((m) => m.kind === 'program').map((m) => m.name))]
    const before = [...ms].reverse().find((m) => m.end <= start)
    const oneFamily = !ms.some((m) => m.kind === 'total') && projs.length <= 1 && (projs.length === 0 || progs.every((q) => home.get(q)?.has(projs[0])))
    if (oneFamily) {
      if (before?.kind === 'program' && adjacent(text.slice(before.end, start))) return [programs.get(before.name)]
      if (projs.length) return [projects.get(projs[0])]
      if (progs.length === 1) return [programs.get(progs[0])]
      return [...progs.map((q) => programs.get(q)), tally(s.rows.filter((r) => progs.includes(r.program)))]
    }
    return before ? [tallyOf(before)] : ms.map(tallyOf)
  }
  const values = (unit: Unit, t: Tally | undefined, text: string, start: number, end: number): number[] => {
    if (!t) return []
    const lead = text.slice(Math.max(0, start - 6), start)
    if (unit === '명') return [/평균|회당/.test(lead) ? t.avg : t.people]
    if (unit === '곳' || unit === '팀') return [t.groups]
    if (unit === '건') return [t.done, t.off, t.pending]
    const off = lead.includes('휴강') || text.slice(end, end + 5).includes('휴강')
    return [off ? t.off : t.done]
  }

  /** 그날의 기록. 프로그램 이름이 있으면 그 프로그램, 사업 이름이 있으면 그 사업, 둘 다 없으면 서식의 대상 사업 것만 */
  const onDay = (iso: string, ms: Mention[]): JournalRecord[] => {
    const projs = ms.filter((m) => m.kind === 'project').map((m) => m.name)
    const progs = ms.filter((m) => m.kind === 'program').map((m) => m.name)
    return s.rows.filter((r) => r.date === iso && (progs.length ? progs.includes(r.program) : projs.length ? projs.includes(projectOf(r)) : target === ALL_PROJECTS || projectOf(r) === target))
  }
  const dayValues = (unit: Unit, rows: JournalRecord[], text: string, start: number): number[] => {
    if (!rows.length) return []
    if (unit === '곳' || unit === '팀') return [new Set(rows.filter((r) => r.group).map((r) => r.group)).size]
    if (unit !== '명') return [rows.length]
    if (text.slice(Math.max(0, start - 8), start).includes('예약')) return rows.flatMap((r) => (r.reserved == null ? [] : [r.reserved]))
    const counts = rows.flatMap((r) => (r.status === '진행' && r.count !== null ? [r.count] : []))
    // 같은 날 기록이 여럿이면 그날을 합친 인원도 맞는 값이다
    return counts.length > 1 ? [...counts, counts.reduce((a, b) => a + b, 0)] : counts
  }

  let checked = 0
  const wrong: Mismatch[] = []
  const check = (text: string) => {
    const ms = mentionsIn(text)
    const days = [...text.replace(DAY_RANGE, (m) => ' '.repeat(m.length)).matchAll(DAY)].map((m) => ({ iso: `${year}-${m[1].padStart(2, '0')}-${m[2].padStart(2, '0')}`, start: m.index ?? 0 }))
    for (const m of text.matchAll(UNIT_NUMBER)) {
      const start = m.index ?? 0
      const end = start + m[0].length
      const unit = m[2] as Unit
      let ok: number[]
      if (days.length) {
        const day = [...days].reverse().find((d) => d.start < start) ?? days[0]
        ok = dayValues(unit, onDay(day.iso, ms), text, start)
      } else ok = scopes(ms, text, start).flatMap((t) => values(unit, t, text, start, end))
      checked += 1
      if (!ok.includes(Number(m[1].replace(/,/g, '')))) wrong.push({ row: text.trim().slice(0, 30), col: 0, want: new Set(ok).size === 1 ? ok[0] : NaN, got: m[0] })
    }
  }
  for (const b of blocks) {
    if (b.type !== 'p' && b.type !== 'li' && b.type !== 'table') continue
    if (b.type === 'table') for (const r of b.rows.slice(1)) check(withoutNeeds(plain(r.join(' | '))))
    // 문장이 끝나면(한글이나 닫는 괄호 뒤의 마침표) 이름이 다음 문장으로 넘어가지 않게 끊는다
    else for (const raw of [b.text, ...b.sub]) for (const sentence of withoutNeeds(plain(raw)).split(/(?<=[가-힣)\]][.!?])\s+/)) check(sentence)
  }
  return { checked, wrong }
}

/** 서식별 초안의 확인할 곳: 초안이 '[확인 필요: …]'로 남긴 문단 하나하나 */
export function formSpots(blocks: Block[]): Spot[] {
  const out: Spot[] = []
  for (const b of blocks) {
    if (b.type !== 'li' && b.type !== 'p') continue
    const all = plain([b.text, ...b.sub].join(' '))
    const m = all.match(NEED)
    if (!m) continue
    const head = all.slice(0, m.index).trim().replace(/[:：]\s*$/, '')
    out.push({ id: b.id, kind: 'check', title: head || '확인 필요', detail: m[1].trim() })
  }
  return out
}

export type Decision = '확인' | '고침' | '넣기' | '빼기'

/** 운영자가 고친 글과 뺀 문단을 반영한 초안 글(파일로 받기) */
export function draftText(blocks: Block[], edits: Record<string, string>, decisions: Record<string, Decision>): string {
  const lines: string[] = []
  for (const b of blocks) {
    if (decisions[b.id] === '빼기') continue
    const text = edits[b.id] ?? b.text
    if (b.type === 'h1') lines.push('# ' + text, '')
    else if (b.type === 'h2') lines.push('', '## ' + text, '')
    else if (b.type === 'quote') lines.push('> ' + text, '')
    else if (b.type === 'li') lines.push('- ' + text, ...b.sub.map((x) => '  - ' + x))
    else if (b.type === 'table') lines.push(...b.rows.map((r, i) => '| ' + r.join(' | ') + ' |' + (i === 0 ? '\n|' + r.map(() => '---').join('|') + '|' : '')), '')
    else if (b.type === 'hr') lines.push('', '---')
    else lines.push(text, '')
  }
  return lines.join('\n').replace(/\n{3,}/g, '\n\n').trim() + '\n'
}
