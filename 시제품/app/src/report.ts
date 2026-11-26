/**
 * 보고서 초안 확인 규칙. 화면과 분리해 두고 테스트한다.
 * 초안은 언어모델(별도 작업 창의 Claude)이 집계 파일과 지침만 보고 미리 쓴 예시다(시제품/월간보고/월간보고_초안_예시.md).
 * 이 화면은 그 초안을 새로 쓰지 않는다. 코드가 하는 일은 셋이다.
 *   1) 초안 표의 숫자를 지금 집계와 대조한다.
 *   2) 초안이 스스로 '확인 필요'라고 적은 곳과 특이사항을 '확인할 곳'으로 뽑는다.
 *   3) 운영자가 고치거나 뺀 내용을 반영해 파일로 내보낸다.
 */
import type { Summary } from './model'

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

/**
 * 서식별 초안의 숫자 대조. 초안에 나오는 횟수와 인원(○회, ○명, ○곳, ○건, ○팀)이 지금 집계에 있는 값인지 본다.
 * '[확인 필요: …]' 안의 글은 보지 않는다. 날짜와 시각은 단위가 달라 걸리지 않는다.
 * 집계에 있는 값은 전체·사업별·프로그램별 합계와, 기록 한 건의 참석 인원·예약 인원이다.
 * 월간 운영 실적 보고(compareDraft)처럼 칸마다 맞추는 대조는 아니다. 초안이 집계에 없는 수를 지어내지 않았는지를 본다.
 */
export function checkNumbers(blocks: Block[], s: Summary): { checked: number; wrong: Mismatch[] } {
  const ok = new Set<number>([s.sessions, s.people, s.groups, s.cancel, s.pending])
  for (const p of s.byProgram) for (const v of [p.done, p.people, p.off, p.pending]) ok.add(v)
  for (const p of s.byProject) for (const v of [p.done, p.people, p.groups, p.off, p.pending]) ok.add(v)
  for (const r of s.rows) {
    if (r.count !== null) ok.add(r.count)
    if (r.reserved != null) ok.add(r.reserved)
  }
  let checked = 0
  const wrong: Mismatch[] = []
  for (const b of blocks) {
    if (b.type !== 'p' && b.type !== 'li' && b.type !== 'table') continue
    const texts = b.type === 'table' ? b.rows.slice(1).map((r) => r.join(' | ')) : [b.text, ...b.sub]
    for (const raw of texts) {
      const text = withoutNeeds(plain(raw))
      for (const m of text.matchAll(/(\d[\d,]*)\s*(회|명|곳|건|팀)/g)) {
        checked += 1
        if (!ok.has(Number(m[1].replace(/,/g, '')))) wrong.push({ row: text.trim().slice(0, 30), col: 0, want: NaN, got: m[0] })
      }
    }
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
