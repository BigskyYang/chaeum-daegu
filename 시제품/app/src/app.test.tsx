import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import App from './App'
import * as M from './model'
import * as R from './report'
import { DRAFT, reducer, reportStatus, shotState } from './store'

const user = () => userEvent.setup()
/** 왼쪽 메뉴의 단추 */
const tab = (name: string) => within(screen.getByRole('navigation', { name: '업무 선택' })).getByRole('button', { name: new RegExp(name) })
const chat = () => within(screen.getByRole('region', { name: '채움과의 대화' }))
const preview = () => within(screen.getByRole('region', { name: '이렇게 기록돼요' }))
const box = () => chat().getByRole('textbox', { name: '채움에게 남기기' })

describe('오늘 기록: 채움이 묻고 운영자가 누른다', () => {
  it('첫 화면에서 채움이 먼저 묻고, 네 번 누르면 기록이 된다. 이어서 어제 빠진 기록을 묻는다', async () => {
    const u = user()
    render(<App />)
    expect(chat().getByText('방금 체험이 끝났어요.')).toBeTruthy()
    expect(chat().getByText(/○○지역아동센터 · 예약 15명/)).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '네, 끝났어요' }))
    expect(chat().getByText('몇 분 오셨어요? 예약은 15명이었어요.')).toBeTruthy()
    expect(preview().getByText('진행함')).toBeTruthy()
    expect(preview().getByText('답을 기다려요')).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '14명' }))
    expect(preview().getByText('14명')).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '없어요' }))
    expect(chat().getByText(/14명 참석/)).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '저장' }))
    expect(chat().getByText('기록했어요')).toBeTruthy()
    expect(chat().getByText('어제 기록이 비어 있어요.')).toBeTruthy()
    expect(chat().getByText(/○○경로당 · 예약 12명/)).toBeTruthy()
  })

  it('다른 인원을 직접 넣을 수 있고, 예약보다 많이 적으면 이유를 묻는다', async () => {
    const u = user()
    render(<App />)
    await u.click(chat().getByRole('button', { name: '네, 끝났어요' }))
    await u.click(chat().getByRole('button', { name: '직접 입력' }))
    const n = chat().getByRole('spinbutton', { name: '다른 인원' }) as HTMLInputElement
    await u.clear(n)
    await u.type(n, '6')
    await u.click(chat().getByRole('button', { name: '이 인원으로' }))
    expect(chat().getByText('예약(15명)보다 적었네요. 이유를 남길까요?')).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '건너뛰기' }))
    await u.click(chat().getByRole('button', { name: '재료가 모자랐어요' }))
    await u.type(chat().getByRole('textbox', { name: '짧게 적기' }), '모나카 껍질')
    await u.click(chat().getByRole('button', { name: '남기기' }))
    expect(chat().getByText(/6명 참석 · 재료 부족: 모나카 껍질/)).toBeTruthy()
  })

  it('누르지 않고 글로 답해도 된다', async () => {
    const u = user()
    render(<App />)
    await u.type(box(), '네 잘 끝났어요')
    await u.click(chat().getByRole('button', { name: '보내기' }))
    expect(chat().getByText('몇 분 오셨어요? 예약은 15명이었어요.')).toBeTruthy()
    expect((box() as HTMLInputElement).value).toBe('')
    await u.type(box(), '열세 명')
    await u.click(chat().getByRole('button', { name: '보내기' }))
    expect(screen.getByRole('status').textContent).toContain('숫자')
    expect((box() as HTMLInputElement).value).toBe('열세 명') // 읽지 못하면 적은 말을 지우지 않는다
    await u.clear(box())
    await u.type(box(), '13명')
    await u.click(chat().getByRole('button', { name: '보내기' }))
    expect(chat().getByText('따로 남길 일이 있나요?')).toBeTruthy()
  })

  it('못 했다고 답하면 인원을 묻지 않고, 다시 답할 수 있다', async () => {
    const u = user()
    render(<App />)
    await u.click(chat().getByRole('button', { name: '못 했어요' }))
    expect(chat().queryByText(/몇 분 오셨어요/)).toBeNull()
    await u.click(chat().getByRole('button', { name: '단체가 취소함' }))
    expect(chat().getByText(/휴강 · 사유: 단체가 취소함/)).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '다시 답하기' }))
    expect(chat().getByRole('button', { name: '네, 끝났어요' })).toBeTruthy()
  })

  it('오후 5:10으로 바꾸면 오늘 남은 일정도 묻는다. 다 답하면 물어볼 것이 없다고 알린다', async () => {
    const u = user()
    render(<App />)
    expect(within(screen.getByRole('region', { name: '오늘 남은 일정' })).getByText(/오후 3:40에 물어봐요/)).toBeTruthy()
    await u.selectOptions(screen.getByRole('combobox', { name: '지금 시각' }), '17:10')
    expect(screen.queryByRole('region', { name: '오늘 남은 일정' })).toBeNull()
    expect(tab('오늘 기록').textContent).toContain('4')
    for (let i = 0; i < 4; i++) {
      await u.click(chat().getByRole('button', { name: '못 했어요' }))
      await u.click(chat().getByRole('button', { name: '건너뛰기' }))
      await u.click(chat().getByRole('button', { name: '저장' }))
    }
    expect(chat().getByText('지금은 물어볼 것이 없어요.')).toBeTruthy()
  })

  it('프로그램 이름을 넣어 글로 남기면 따로 기록하고, 그 일정은 다시 묻지 않는다', async () => {
    const u = user()
    render(<App />)
    expect(screen.getByText('빠짐')).toBeTruthy()
    await u.type(box(), '어제 젓가락 받침 12명 왔어요')
    await u.click(chat().getByRole('button', { name: '보내기' }))
    expect(chat().getByText('이렇게 읽었어요.')).toBeTruthy()
    expect((chat().getByRole('spinbutton', { name: '읽은 인원' }) as HTMLInputElement).value).toBe('12')
    await u.click(within(chat().getByText('이렇게 읽었어요.').parentElement as HTMLElement).getByRole('button', { name: '저장' }))
    expect(screen.queryByText('빠짐')).toBeNull()
    expect(tab('오늘 기록').textContent).toContain('1')
  })
})

describe('월간 보고와 보고서 초안', () => {
  it('10월 기록을 모아 보여 주고, 확인할 기록을 빼고 초안을 열면 표 숫자 대조 결과가 나온다', async () => {
    const u = user()
    render(<App />)
    await u.click(tab('월간 보고'))
    expect(chat().getByText('10월 기록을 모았어요.')).toBeTruthy()
    expect(chat().getAllByText('274').length).toBeGreaterThan(0)
    expect(chat().getByText(/인원이 비어 있어요/)).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '빼고 보고서 쓰기' }))
    // 초안은 서식을 골라서 본다. 처음에는 지방보조금 실적보고서가 열리므로, 서식이 없는 월간 운영 실적 보고로 바꾼다
    await u.click(screen.getByRole('tab', { name: /운영 실적 보고/ }))
    const side = within(screen.getByRole('region', { name: '확인할 곳' }))
    expect(side.getByText('27일 건은 빼고 보고서 초안 써 줘')).toBeTruthy()
    expect(side.getByText(/표의 숫자 24개가 월간 집계와 모두 같아요/)).toBeTruthy()
    expect(side.getByText('확인할 곳이 3곳 있어요.')).toBeTruthy()
    const done = screen.getByRole('button', { name: '확인 완료' })
    expect(done).toHaveProperty('disabled', true)
    await u.click(side.getByRole('button', { name: '1번 이대로 둘게요' }))
    await u.click(side.getByRole('button', { name: '2번 이대로 둘게요' }))
    expect(done).toHaveProperty('disabled', true)
    await u.click(side.getByRole('button', { name: '3번 빼기' }))
    expect(side.getByText('확인할 곳을 모두 봤어요.')).toBeTruthy()
    expect(done).toHaveProperty('disabled', false)
    await u.click(done)
    expect(within(screen.getByRole('region', { name: '보고서 초안' })).getAllByText('확인 완료').length).toBe(2)
  })

  it('확인할 곳은 문서에서 바로 고칠 수 있다', async () => {
    const u = user()
    render(<App />)
    await u.click(tab('월간 보고'))
    await u.click(chat().getByRole('button', { name: '빼고 보고서 쓰기' }))
    // 초안은 서식을 골라서 본다. 처음에는 지방보조금 실적보고서가 열리므로, 서식이 없는 월간 운영 실적 보고로 바꾼다
    await u.click(screen.getByRole('tab', { name: /운영 실적 보고/ }))
    const side = within(screen.getByRole('region', { name: '확인할 곳' }))
    await u.click(side.getByRole('button', { name: '1번 고치기' }))
    const text = screen.getByRole('textbox', { name: '고칠 글' })
    await u.clear(text)
    await u.type(text, '10월 8일(목) 어르신 제과 모임: 오븐 고장. 10월 14일에 고쳤습니다.')
    await u.click(screen.getByRole('button', { name: '고친 글 저장' }))
    expect(side.getByText('고침')).toBeTruthy()
    expect(within(screen.getByRole('region', { name: '보고서 초안' })).getByText(/10월 14일에 고쳤습니다/)).toBeTruthy()
  })

  it('빠진 인원을 지금 답하면 다시 모으고, 그 전에 쓴 초안과 다른 숫자를 알려 준다', async () => {
    const u = user()
    render(<App />)
    await u.click(tab('월간 보고'))
    await u.click(chat().getByRole('button', { name: '지금 답하기' }))
    expect(chat().getByText('10월 27일 기록에 인원이 비어 있어요.')).toBeTruthy()
    await u.click(chat().getByRole('button', { name: '네, 끝났어요' }))
    await u.click(chat().getByRole('button', { name: '13명' }))
    await u.click(chat().getByRole('button', { name: '없어요' }))
    await u.click(chat().getByRole('button', { name: '저장' }))
    expect(chat().getByText('고쳐서 다시 모았어요')).toBeTruthy()
    expect(chat().getAllByText('287').length).toBeGreaterThan(0)
    await u.click(chat().getByRole('button', { name: '보고서 초안 써 줘' }))
    // 기록이 바뀌면 어느 서식의 초안이든 확인을 끝낼 수 없다
    expect(screen.getByText(/초안을 쓴 뒤에 10월 기록이 바뀌어/)).toBeTruthy()
    expect(screen.getByRole('button', { name: '확인 완료' })).toHaveProperty('disabled', true)
    await u.click(screen.getByRole('tab', { name: /운영 실적 보고/ }))
    expect(screen.getByText(/표의 숫자 7개가 지금 집계와 달라요/)).toBeTruthy()
    expect(screen.getByRole('button', { name: '확인 완료' })).toHaveProperty('disabled', true)
  })
})

describe('빈 시간 활용과 단체 예약', () => {
  it('빈칸을 고르면 후보가 나오고, 협의 요청은 회신과 조건 확인을 거쳐야 모집을 승인할 수 있다', async () => {
    const u = user()
    render(<App />)
    await u.click(tab('빈 시간 활용'))
    expect(screen.getByRole('button', { name: /11\/21 \(토\) 10:00–12:00 · 문화강좌실 젓가락 받침 만들기/ })).toHaveProperty('disabled', true)
    await u.click(screen.getByRole('button', { name: /11\/21 \(토\) 14:00–16:00 · 문화강좌실 빈 시간/ }))
    expect(screen.getByText('7세 이하 놀이 수업')).toBeTruthy()
    await u.click(screen.getAllByRole('button', { name: '협의 요청' })[0])
    await u.type(screen.getByPlaceholderText('선택'), '토요일 오후')
    await u.click(screen.getByRole('button', { name: '요청 등록' }))
    const list = within(screen.getByRole('region', { name: '요청 진행 상황' }))
    expect(list.getByText(/12\/5 14:00 · 문화강좌실 · 12명/)).toBeTruthy()
    // 요청했다고 그 칸이 예약되지는 않는다
    expect(screen.getByRole('button', { name: /11\/21 \(토\) 14:00–16:00 · 문화강좌실 빈 시간/ })).toBeTruthy()
    await u.click(list.getByRole('button', { name: '협의 가능' }))
    const approve = list.getByRole('button', { name: '모집 준비 승인' })
    expect(approve).toHaveProperty('disabled', true)
    for (const c of list.getAllByRole('checkbox')) await u.click(c)
    expect(approve).toHaveProperty('disabled', false)
    await u.click(approve)
    expect(list.queryByRole('button', { name: '모집 준비 승인' })).toBeNull()
  })

  it('대관 후보는 단체 예약으로 이어지고, 신청은 운영자가 승인해야 확정된다', async () => {
    const u = user()
    render(<App />)
    await u.click(tab('빈 시간 활용'))
    await u.click(screen.getByRole('button', { name: /11\/21 \(토\) 14:00–16:00 · 문화강좌실 빈 시간/ }))
    await u.click(screen.getByRole('button', { name: '대관 신청으로' }))
    expect(screen.getByRole('heading', { name: '단체 예약' })).toBeTruthy()
    await u.click(screen.getByRole('button', { name: '신청' }))
    expect(screen.getByRole('button', { name: /11\/21 \(토\) 14:00–16:00 · 문화강좌실 승인 대기/ })).toHaveProperty('disabled', true)
    await u.click(screen.getByRole('button', { name: '반려' }))
    expect(screen.getByRole('button', { name: /11\/21 \(토\) 14:00–16:00 · 문화강좌실 신청 가능/ })).toBeTruthy()
  })
})

describe('저장과 그림용 화면', () => {
  it('새로고침해도 기록이 남고, 처음으로를 누르면 지워진다', async () => {
    const u = user()
    const first = render(<App />)
    await u.click(chat().getByRole('button', { name: '네, 끝났어요' }))
    await u.click(chat().getByRole('button', { name: '14명' }))
    await u.click(chat().getByRole('button', { name: '없어요' }))
    await u.click(chat().getByRole('button', { name: '저장' }))
    first.unmount()
    render(<App />) // 다시 연 것과 같다
    expect(chat().getByText('어제 기록이 비어 있어요.')).toBeTruthy()
    expect(tab('오늘 기록').textContent).toContain('1')
    await u.click(screen.getByRole('button', { name: '처음으로' }))
    expect(chat().getByText('방금 체험이 끝났어요.')).toBeTruthy()
    expect(tab('오늘 기록').textContent).toContain('2')
  })

  it('미리 정한 화면 상태가 만들어지고, 규칙을 어긴 조작은 상태를 바꾸지 않는다', () => {
    expect(shotState('ask')?.ui.check).toMatchObject({ programId: 'P1', held: '진행' })
    expect(shotState('confirm')?.ui.check).toMatchObject({ count: 14, extra: '재료가 모자랐어요', memo: '모나카 껍질' })
    expect(shotState('month')?.ui.tab).toBe(1)
    expect(shotState('report')?.ui.report).toMatchObject({ open: true, ask: '27일 건은 빼고 보고서 초안 써 줘' })
    expect(shotState('planner')?.ui.selected).toEqual({ room: '문화강좌실', day: 5, time: 1 })
    expect(shotState('request')?.demo.requests[0].status).toBe('조건 협의 중')
    expect(shotState('nothing')).toBeNull()
    const s0 = shotState('request')!
    const s1 = reducer(s0, { type: 'approve', id: 'REQ-1' })
    expect(s1.demo).toBe(s0.demo)
    expect(s1.ui.flash?.text).toContain('확인하지 않은 조건')
    // 답을 다 하기 전에는 저장되지 않고, 확인할 곳이 남으면 확인 완료가 되지 않는다
    const a0 = shotState('ask')!
    expect(reducer(a0, { type: 'saveCheck' }).demo).toBe(a0.demo)
    const r0 = shotState('report')!
    expect(reducer(r0, { type: 'finishReport' }).ui.report.finished).toEqual([])
  })
})

describe('검토(11회차)에서 찾은 상태 문제', () => {
  it("확인 단계에서 '저장하지 마세요'는 저장하지 않는다", () => {
    const c0 = shotState('confirm')!
    const c1 = reducer(c0, { type: 'say', text: '저장하지 마세요' })
    expect(c1.demo).toBe(c0.demo)
    expect(c1.ui.check).toEqual(c0.ui.check)
    expect(reducer(c0, { type: 'say', text: '저장' }).demo).not.toBe(c0.demo)
  })

  it('시각을 되돌리면 아직 물을 때가 아닌 오늘 질문은 내려놓는다', () => {
    let s = reducer(shotState('ask')!, { type: 'now', now: '17:10' })
    s = reducer(s, { type: 'startCheck', programId: 'P4', date: '2026-11-19' })
    s = reducer(s, { type: 'answer', value: '네, 끝났어요' })
    s = reducer(s, { type: 'now', now: '11:10' })
    expect(s.ui.check?.programId).not.toBe('P4')
  })

  it('보고서를 확인한 뒤 10월 기록이 바뀌면 확인 완료를 무른다', () => {
    let s = shotState('report-monthly')!
    for (const spot of R.reviewSpots(DRAFT)) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: spot.kind === 'memo' ? '넣기' : '확인' })
    s = reducer(s, { type: 'finishReport' })
    expect(s.ui.report.finished).toEqual(['monthly'])
    s = reducer(s, { type: 'startCheck', programId: 'P3', date: '2026-10-27' })
    for (const v of ['네, 끝났어요', '13명', '없어요']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'saveCheck' })
    expect(s.ui.report.finished).toEqual([])
    expect(s.ui.flash?.text).toContain('보고서 확인을 다시')
  })
})

describe('검토(12회차)에서 찾은 상태 문제', () => {
  it('보고서를 확인한 뒤 숫자가 같은 사유만 바뀌어도 확인 완료를 무른다', () => {
    let s = shotState('report-monthly')!
    for (const spot of R.reviewSpots(DRAFT)) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: spot.kind === 'memo' ? '넣기' : '확인' })
    s = reducer(s, { type: 'finishReport' })
    expect(s.ui.report.finished).toEqual(['monthly'])
    s = reducer(s, { type: 'startCheck', programId: 'P4', date: '2026-10-08' })
    for (const v of ['못 했어요', '시설 사정']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'saveCheck' })
    expect(s.ui.report.finished).toEqual([])
  })
})

describe('검토(13회차)에서 찾은 상태 문제', () => {
  it('10월 기록이 바뀌면 미리 쓴 초안으로는 다시 확인 완료할 수 없다', () => {
    let s = shotState('report-monthly')!
    for (const spot of R.reviewSpots(DRAFT)) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: spot.kind === 'memo' ? '넣기' : '확인' })
    s = reducer(s, { type: 'finishReport' })
    expect(s.ui.report.finished).toEqual(['monthly'])
    s = reducer(s, { type: 'startCheck', programId: 'P4', date: '2026-10-08' })
    for (const v of ['못 했어요', '공휴일·행사']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'saveCheck' })
    expect(s.ui.report).toMatchObject({ finished: [], decisions: {} })
    expect(reportStatus(s)).toMatchObject({ stale: true, ready: false })
    for (const spot of R.reviewSpots(DRAFT)) s = reducer(s, { type: 'decideSpot', id: spot.id, decision: spot.kind === 'memo' ? '넣기' : '확인' })
    s = reducer(s, { type: 'finishReport' })
    expect(s.ui.report.finished).toEqual([])
  })
})

describe('검토(14회차)에서 찾은 상태 문제', () => {
  it('보고서 바탕에는 예약 인원도 들어간다', () => {
    const s0 = shotState('report')!
    const r = s0.demo.journal.find((x) => x.date === '2026-10-27')!
    const changed = { ...s0.demo, journal: s0.demo.journal.map((x) => (x === r ? { ...x, reserved: 20 } : x)) }
    expect(reportStatus({ ...s0, demo: changed }).stale).toBe(true)
  })

  it('시작 시각이 지난 신청은 화면에서도 승인하지 않는다', () => {
    let s = reducer(shotState('booking')!, { type: 'now', now: '11:10' })
    s = reducer(s, { type: 'slot', slot: { room: '생활체육실', day: 3, time: 1 } })
    s = reducer(s, { type: 'book', people: '6', purpose: '주민 모임' })
    s = reducer(s, { type: 'now', now: '17:10' })
    s = reducer(s, { type: 'decide', id: 'BOOK-1', approved: true })
    expect(s.demo.bookings[0].status).toBe('승인 대기')
    expect(s.ui.flash?.text).toContain('승인할 수 없어요')
  })
})

describe('검토(15회차)에서 찾은 상태 문제', () => {
  it('일정에 없는 날짜로 남긴 확인 대기 기록도 목록에 남고, 눌러 다시 답할 수 있다', () => {
    let s = reducer(shotState('ask')!, { type: 'say', text: '11월 12일 제과 모임 선생님 못 온다고 했어요' })
    expect(s.ui.draft?.status).toBe('확인 필요')
    s = reducer(s, { type: 'saveDraft' })
    expect(M.pendingSessions(s.demo).map((x) => x.date + ' ' + x.program.name)).toEqual(['2026-11-12 어르신 제과 모임'])
    s = reducer(s, { type: 'startCheck', programId: 'P4', date: '2026-11-12' })
    for (const v of ['네, 끝났어요', '9명', '없어요']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'saveCheck' })
    expect(M.pendingSessions(s.demo)).toEqual([])
    expect(s.demo.journal.find((r) => r.date === '2026-11-12')?.count).toBe(9)
  })

  it('인원만 고치거나 같은 휴강을 다시 저장해도 이미 있는 메모·사유는 남는다', () => {
    let s = reducer(shotState('ask')!, { type: 'now', now: '17:10' })
    s = reducer(s, { type: 'say', text: '10월 22일 찹쌀떡 16명' })
    s = reducer(s, { type: 'saveDraft', count: '16' })
    expect(s.demo.journal.find((r) => r.date === '2026-10-22' && r.program === '찹쌀떡 만들기 체험')).toMatchObject({ count: 16, note: '재료(팥앙금)가 모자람' })
    s = reducer(s, { type: 'say', text: '10월 8일 제과 모임 쉬었어요' })
    s = reducer(s, { type: 'saveDraft' })
    expect(s.demo.journal.find((r) => r.date === '2026-10-08' && r.program === '어르신 제과 모임')?.note).toBe('오븐 고장')
  })

  it('남길 말을 묻는 단계에서는 프로그램 이름이 든 글도 그 답으로 받는다', () => {
    let s = shotState('ask')!
    for (const v of ['14명', '재료가 모자랐어요']) s = reducer(s, { type: 'answer', value: v })
    s = reducer(s, { type: 'say', text: '모나카 껍질' })
    expect(s.ui.check?.memo).toBe('모나카 껍질')
    expect(s.ui.draft).toBeNull()
  })
})
