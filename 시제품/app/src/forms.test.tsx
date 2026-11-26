/**
 * 사업 구분과 서식별 초안의 규칙.
 * 같은 한 달 기록이 사업별로 모이고, 서식을 고르면 그 서식의 초안이 나오며, 초안의 숫자는 코드가 집계와 대조한다.
 */
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import App from './App'
import * as M from './model'
import * as R from './report'
import { FORMS, SEED, formOf, reducer, reportStatus, shotState } from './store'

const fresh = () => M.createState(SEED)
const october = () => M.summary(fresh(), M.REPORT_MONTH)

beforeEach(() => window.localStorage.clear())

describe('사업 구분', () => {
  it('예시 기록마다 사업 구분이 있고, 프로그램에 붙여 둔 사업과 같다', () => {
    expect(SEED.length).toBe(20)
    for (const r of SEED) expect(r.사업).toBe(M.PROGRAMS.find((p) => p.name === r.프로그램)!.project)
    expect(fresh().journal.filter((r) => r.date.startsWith(M.REPORT_MONTH)).every((r) => (M.PROJECTS as readonly string[]).includes(M.projectOf(r)))).toBe(true)
  })

  it('한 달 기록이 사업별로 모이고, 사업별 합은 전체와 같다', () => {
    const s = october()
    expect(s.byProject.map((p) => [p.name, p.done, p.people, p.groups, p.off, p.pending])).toEqual([
      ['자체사업', 10, 180, 9, 0, 0],
      ['구청 마을공동체 지원사업', 4, 36, 0, 1, 0],
      ['문화재단 생활문화 지원사업', 4, 58, 4, 0, 1],
    ])
    const sum = (k: 'done' | 'people' | 'off' | 'pending') => s.byProject.reduce((n, p) => n + p[k], 0)
    expect([sum('done'), sum('people'), sum('off'), sum('pending')]).toEqual([s.sessions, s.people, s.cancel, s.pending])
  })

  it('새로 남긴 기록도 프로그램의 사업으로 모인다', () => {
    const s = M.saveRecord(fresh(), { date: '2026-10-30', program: '어르신 제과 모임', status: '진행', count: 7 })
    expect(M.summary(s, M.REPORT_MONTH).byProject.find((p) => p.name === '구청 마을공동체 지원사업')).toMatchObject({ done: 5, people: 43 })
  })
})

describe('서식별 초안', () => {
  const forms = FORMS.filter((f) => f.kind === 'form')

  it('실제 서식 세 종의 초안과, 서식이 없는 월간 운영 실적 보고를 고를 수 있다', () => {
    expect(FORMS.map((f) => [f.id, f.kind])).toEqual([
      ['subsidy', 'form'],
      ['culture', 'form'],
      ['coop', 'form'],
      ['monthly', 'free'],
    ])
    // 문단 id가 서식끼리 겹치지 않는다
    const ids = FORMS.flatMap((f) => f.blocks.map((b) => b.id))
    expect(new Set(ids).size).toBe(ids.length)
  })

  it('처음 기록으로는 세 초안에 나온 횟수·인원이 모두 집계에 있는 값이다', () => {
    const s = october()
    for (const f of forms) {
      const r = R.checkNumbers(f.blocks, s)
      expect([f.id, r.wrong]).toEqual([f.id, []])
      expect(r.checked).toBeGreaterThan(5)
    }
  })

  it('집계에 없는 수를 적으면 잡아낸다', () => {
    const md = '## 1. 추진실적\n\n- 어르신 제과 모임 5회 진행, 참석 연인원 37명.\n- 사업계획: [확인 필요: 계획 99회]\n'
    const r = R.checkNumbers(R.parseDraft(md, 'x-'), october())
    expect(r.checked).toBe(2)
    expect(r.wrong.map((w) => w.got)).toEqual(['5회', '37명'])
  })

  it("확인할 곳은 초안이 '[확인 필요: …]'로 남긴 문단이다", () => {
    expect(forms.map((f) => [f.id, R.formSpots(f.blocks).length])).toEqual([
      ['subsidy', 7],
      ['culture', 5],
      ['coop', 2],
    ])
    const first = R.formSpots(formOf('subsidy').blocks)[0]
    expect(first).toMatchObject({ kind: 'check', title: '사업계획 열', detail: '교부신청서에 적은 일정별 계획(시기와 회차)' })
    // 돈에 관한 칸은 '확인 필요'로 묻지 않는다
    expect(R.formSpots(formOf('subsidy').blocks).some((x) => x.title.includes('투입 대비 산출'))).toBe(false)
  })

  it('확인은 서식마다 따로 한다', () => {
    let s = shotState('report')!
    expect(s.ui.report.form).toBe('subsidy')
    expect(reducer(s, { type: 'finishReport' }).ui.report.finished).toEqual([])
    for (const spot of reportStatus(s).spots) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: '확인' })
    s = reducer(s, { type: 'finishReport' })
    expect(s.ui.report.finished).toEqual(['subsidy'])
    s = reducer(s, { type: 'pickForm', id: 'culture' })
    expect(reportStatus(s)).toMatchObject({ done: false, ready: false })
    expect(reportStatus(s).left.length).toBe(5)
    // 없는 서식을 고르면 첫 서식으로 돌아간다
    expect(reducer(s, { type: 'pickForm', id: 'nothing' }).ui.report.form).toBe('subsidy')
  })

  it('기록이 바뀌면 서식별 초안도 낡은 것이 되어 확인을 끝낼 수 없다', () => {
    let s = shotState('report-culture')!
    for (const spot of reportStatus(s).spots) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: '확인' })
    s = reducer(s, { type: 'startCheck', programId: 'P3', date: '2026-10-27' })
    for (const v of ['네, 끝났어요', '13명', '없어요']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'saveCheck' })
    expect(s.ui.report).toMatchObject({ finished: [], decisions: {} })
    expect(reportStatus(s)).toMatchObject({ stale: true, ready: false })
  })
})

describe('화면: 사업별 합계와 서식 고르기', () => {
  it('월간 보고에 사업별 합계가 나오고, 초안 화면에서 서식을 바꾸면 그 서식의 확인 필요가 나온다', async () => {
    const u = userEvent.setup()
    render(<App />)
    await u.click(within(screen.getByRole('navigation', { name: '업무 선택' })).getByRole('button', { name: /월간 보고/ }))
    const chat = within(screen.getByRole('region', { name: '채움과의 대화' }))
    expect(chat.getByText('구청 마을공동체 지원사업')).toBeTruthy()
    expect(chat.getByText('문화재단 생활문화 지원사업')).toBeTruthy()
    await u.click(chat.getByRole('button', { name: '빼고 보고서 쓰기' }))
    const side = within(screen.getByRole('region', { name: '확인할 곳' }))
    expect(screen.getAllByRole('tab').length).toBe(4)
    expect(screen.getByRole('tab', { name: /지방보조금 실적보고서/ }).getAttribute('aria-selected')).toBe('true')
    expect(side.getByText(/초안에 나온 횟수·인원 \d+개가 집계와 모두 같아요/)).toBeTruthy()
    expect(side.getByText("기록에 없어 '확인 필요'로 남긴 곳이 7곳 있어요.")).toBeTruthy()
    await u.click(screen.getByRole('tab', { name: /문화재단 성과보고서/ }))
    expect(side.getByText("기록에 없어 '확인 필요'로 남긴 곳이 5곳 있어요.")).toBeTruthy()
    // 지금 채우면 문서의 글이 바뀐다
    await u.click(side.getByRole('button', { name: '1번 지금 채우기' }))
    const text = screen.getByRole('textbox', { name: '고칠 글' })
    await u.clear(text)
    await u.type(text, '참여인원 기준: 연인원으로 적음')
    await u.click(screen.getByRole('button', { name: '고친 글 저장' }))
    expect(within(screen.getByRole('region', { name: '보고서 초안' })).getByText(/연인원으로 적음/)).toBeTruthy()
    expect(side.getByText("기록에 없어 '확인 필요'로 남긴 곳이 5곳 있어요.")).toBeTruthy()
  })
})
