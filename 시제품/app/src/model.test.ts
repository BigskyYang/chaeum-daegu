import { describe, expect, it } from 'vitest'
import data from './data.json'
import agg from '../../월간보고/월간보고_예시_집계.json'
import * as M from './model'
import * as R from './report'

const EV = data.evidence as M.Evidence
const SEED = data.records as M.SeedRecord[]
const SAT_PM: M.Slot = { room: '문화강좌실', day: 5, time: 1 }
const fresh = () => M.createState(SEED)
const MONAKA = { programId: 'P1', date: M.TODAY }
const JEOT = { programId: 'P3', date: '2026-11-18' }
const BAKE = { programId: 'P4', date: M.TODAY }

describe('시간표', () => {
  it('빈칸, 이번 주 일정, 휴관, 지난 일정을 구분한다', () => {
    const s = fresh()
    expect(M.availability(s, SAT_PM)).toBe('신청 가능')
    expect(M.availability(s, { ...SAT_PM, day: 6 })).toBe('휴관')
    expect(M.availability(s, { ...SAT_PM, day: 2 })).toBe('지난 일정')
    expect(M.availability(s, { ...SAT_PM, time: 0 })).toBe('이용 중') // 토요일 오전 젓가락 받침 만들기
    expect(M.occupant({ ...SAT_PM, time: 0 })?.name).toBe('젓가락 받침 만들기')
    // 공유부엌에서 여는 체험은 두 공간의 시간표를 차지하지 않는다
    expect(M.availability(s, { room: '문화강좌실', day: 4, time: 0 })).toBe('신청 가능')
    expect(M.availability(s, { ...SAT_PM, time: 9 })).toBe('선택 불가')
  })

  it('날짜와 요일 표시가 2026년 11월 달력과 맞는다', () => {
    expect(M.isoDate(3)).toBe(M.TODAY)
    expect(M.dayLabel(3)).toBe('11/19 (목)')
    expect(M.dayLabel(5)).toBe('11/21 (토)')
    expect(M.isoDate(5, 14)).toBe('2026-12-05')
    expect(new Date(M.TODAY + 'T00:00:00Z').getUTCDay()).toBe(4) // 목요일
  })
})

describe('활용 후보', () => {
  it('저녁에는 7세 이하 수업을 권하지 않는다', () => {
    expect(M.candidates({ ...SAT_PM, time: 2 }, EV).some((c) => c.id === 'child')).toBe(false)
    expect(M.candidates(SAT_PM, EV).map((c) => c.id)).toEqual(['meeting', 'child', 'adult'])
  })

  it('추천 사유의 숫자는 조사 자료에서 온다', () => {
    const [, child, adult] = M.candidates(SAT_PM, EV)
    expect(child.why).toContain(`걸어서 ${EV.유아.걸어서분}분`)
    expect(child.why).toContain(`강좌 ${EV.유아.강좌수}개`)
    expect(adult.why).toContain(`도서관 ${EV.주말성인.삼십분.도서관수}곳`)
    // 문구의 전제: 가장 가까운 유아 강좌는 정원이 찼고, 걸어서 30분 안 도서관의 주말 성인 강좌는 신청이 엇갈린다
    expect(EV.유아.신청).toBe(EV.유아.정원)
    expect(EV.주말성인.삼십분.찬강좌수).toBeGreaterThan(0)
    expect(EV.주말성인.삼십분.찬강좌수).toBeLessThan(EV.주말성인.삼십분.강좌수)
  })

  it('대관은 이번 주, 새 강좌는 2주 뒤 일정으로 둔다', () => {
    const list = M.candidates(SAT_PM, EV)
    expect(list.find((c) => c.kind === '대관')?.lead).toBe(0)
    expect(list.filter((c) => c.kind === '신규 강좌').every((c) => c.lead === 14)).toBe(true)
  })
})

describe('협의 요청', () => {
  const child = M.candidates(SAT_PM, EV)[1]
  const form = { people: 12, note: '', reviewed: true }

  it('확인 표시 없이는 등록하지 않고, 같은 요청을 두 번 받지 않는다', () => {
    const s = fresh()
    expect(() => M.addRequest(s, SAT_PM, child, { ...form, reviewed: false })).toThrow(M.DemoError)
    const s1 = M.addRequest(s, SAT_PM, child, form)
    expect(s1.requests[0].status).toBe('담당자 확인 대기')
    expect(s1.requests[0].date).toBe('2026-12-05')
    expect(() => M.addRequest(s1, SAT_PM, child, form)).toThrow(M.DemoError)
    expect(s.requests).toHaveLength(0) // 원래 상태는 그대로
  })

  it('요청은 공간 예약이 아니다', () => {
    const s1 = M.addRequest(fresh(), SAT_PM, child, form)
    expect(M.availability(s1, SAT_PM)).toBe('신청 가능')
  })

  it('회신 전과 조건이 다 확인되기 전에는 모집을 승인할 수 없다', () => {
    let s = M.addRequest(fresh(), SAT_PM, child, form)
    expect(() => M.approveRequest(s, 'REQ-1')).toThrow(M.DemoError)
    s = M.replyRequest(s, 'REQ-1', 'yes')
    for (const c of M.CONDITIONS.slice(0, -1)) s = M.setCondition(s, 'REQ-1', c, true)
    expect(() => M.approveRequest(s, 'REQ-1')).toThrow(M.DemoError)
    s = M.setCondition(s, 'REQ-1', M.CONDITIONS[M.CONDITIONS.length - 1], true)
    s = M.approveRequest(s, 'REQ-1')
    expect(s.requests[0].status).toBe('모집 준비 승인')
    expect(() => M.replyRequest(s, 'REQ-1', 'decline')).toThrow(M.DemoError)
  })

  it('기관이 거절하면 진행하지 않는다', () => {
    let s = M.addRequest(fresh(), SAT_PM, child, form)
    s = M.replyRequest(s, 'REQ-1', 'decline')
    expect(s.requests[0].status).toBe('진행 어려움')
    expect(M.canOpen(s.requests[0])).toBe(false)
    expect(() => M.setCondition(s, 'REQ-1', M.CONDITIONS[0], true)).toThrow(M.DemoError)
  })

  it('대관 후보로는 협의 요청을 만들지 않는다', () => {
    expect(() => M.addRequest(fresh(), SAT_PM, M.candidates(SAT_PM, EV)[0], form)).toThrow(M.DemoError)
  })
})

describe('공간 예약', () => {
  it('승인 대기 중에는 중복 신청을 막고, 반려하면 다시 열린다', () => {
    let s = M.addBooking(fresh(), SAT_PM, 6, '주민 모임')
    expect(M.availability(s, SAT_PM)).toBe('승인 대기')
    expect(() => M.addBooking(s, SAT_PM, 6, '중복')).toThrow(M.DemoError)
    s = M.decideBooking(s, 'BOOK-1', false)
    expect(M.availability(s, SAT_PM)).toBe('신청 가능')
    s = M.addBooking(s, SAT_PM, 6, '다시 신청')
    s = M.decideBooking(s, 'BOOK-2', true)
    expect(M.availability(s, SAT_PM)).toBe('예약 확정')
    expect(() => M.decideBooking(s, 'BOOK-2', false)).toThrow(M.DemoError)
  })

  it('인원과 목적을 확인한다', () => {
    expect(() => M.addBooking(fresh(), SAT_PM, 0, '모임')).toThrow(M.DemoError)
    expect(() => M.addBooking(fresh(), SAT_PM, 21, '모임')).toThrow(M.DemoError)
    expect(() => M.addBooking(fresh(), SAT_PM, 5, '  ')).toThrow(M.DemoError)
  })
})


describe('활동일지와 월간 집계', () => {
  it('10월 예시 기록의 집계가 월간 보고서 시연의 집계 파일과 같다', () => {
    const oct = M.summary(fresh(), M.REPORT_MONTH)
    const all = agg.전체
    expect([oct.programs, oct.sessions, oct.people, oct.cancel, oct.pending, oct.groups]).toEqual([all['프로그램 수'], all['진행 횟수'], all['참석 연인원'], all.휴강, all['확인 대기'], all['방문 단체 수']])
    expect([oct.sessions, oct.people, oct.groups, oct.cancel, oct.pending]).toEqual([18, 274, 11, 1, 1])
    expect(oct.byProgram.map((p) => [p.name, p.done, p.people, p.avg, p.off, p.pending])).toEqual(
      agg.프로그램별.map((a) => [a.프로그램, a['진행 횟수'], a['참석 연인원'], a['회당 평균'], a.휴강, a['확인 대기']]),
    )
  })

  it('같은 날짜·프로그램을 다시 저장하면 정정이고, 달이 섞이지 않는다', () => {
    let s = M.saveRecord(fresh(), { date: M.TODAY, program: '모나카 만들기 체험', status: '진행', count: 14 })
    s = M.saveRecord(s, { date: M.TODAY, program: '모나카 만들기 체험', status: '진행', count: 15 })
    const nov = M.summary(s, '2026-11')
    expect(nov.rows.filter((r) => r.program === '모나카 만들기 체험')).toHaveLength(1)
    expect(nov.people).toBe(9 + 15 + 15) // 11/12 제과 9명, 11/17 찹쌀떡 15명, 오늘 15명
    expect(M.summary(s, '2026-10').people).toBe(274)
    expect(s.audit.at(-1)).toContain('정정')
  })

  it('확인 필요는 진행에도 휴강에도 넣지 않고, 인원을 채우면 실적이 된다', () => {
    const s = fresh()
    const r = s.journal.find((x) => x.status === '확인 필요')!
    expect([r.date, r.program, r.group, r.reserved]).toEqual(['2026-10-27', '젓가락 받침 만들기', '○○복지관', 15])
    const s1 = M.saveRecord(s, { date: r.date, program: r.program, status: '진행', count: 13 })
    const oct = M.summary(s1, M.REPORT_MONTH)
    expect([oct.sessions, oct.people, oct.pending, oct.cancel]).toEqual([19, 287, 0, 1])
    expect(s1.journal.find((x) => x.id === r.id)?.group).toBe('○○복지관') // 단체는 그대로 남는다
  })

  it('빈 인원, 달력에 없는 날짜, 없는 프로그램, 아직 열리지 않은 날의 진행 기록은 저장하지 않는다', () => {
    const s = fresh()
    expect(() => M.saveRecord(s, { date: M.TODAY, program: '모나카 만들기 체험', status: '진행', count: '' })).toThrow(M.DemoError)
    expect(() => M.saveRecord(s, { date: '2026-11-31', program: '모나카 만들기 체험', status: '휴강' })).toThrow(M.DemoError)
    expect(() => M.saveRecord(s, { date: M.TODAY, program: '없는 체험', status: '휴강' })).toThrow(M.DemoError)
    expect(() => M.saveRecord(s, { date: '2026-11-20', program: '모나카 만들기 체험', status: '진행', count: 18 })).toThrow(M.DemoError)
    expect(M.saveRecord(s, { date: '2026-11-20', program: '모나카 만들기 체험', status: '휴강' }).journal).toHaveLength(s.journal.length + 1)
  })

  it('잘못된 인원은 저장하지 않는다', () => {
    for (const count of [-1, 101, 2.5, '열'] as const) expect(() => M.saveRecord(fresh(), { date: M.TODAY, program: '모나카 만들기 체험', status: '진행', count })).toThrow(M.DemoError)
  })
})

describe('글로 남긴 말 읽기 (시연용 규칙)', () => {
  it('어제 젓가락 받침 12명: 일정에서 단체와 예약 인원을 붙인다', () => {
    expect(M.parseUtterance('어제 젓가락 받침 12명 왔어요')).toEqual({ date: '2026-11-18', program: '젓가락 받침 만들기', status: '진행', count: 12, note: '', group: '○○경로당', reserved: 12 })
  })

  it('못 온다는 말은 쉬었다고 단정하지 않고 되묻는다', () => {
    const d = M.parseUtterance('모나카 하는 아이들이 오늘 못 온대요')
    expect(d.status).toBe('확인 필요')
    expect(d.ask).toContain('쉬었나요')
  })

  it('그날 일정이 없으면 기록은 만들되 날짜를 되묻는다', () => {
    const d = M.parseUtterance('그저께 모나카 10명')
    expect(d.date).toBe('2026-11-17')
    expect(d.ask).toContain('일정이 없어요')
  })

  it('쉬었다는 말과 취소', () => {
    expect(M.parseUtterance('오늘 제과 모임 쉬었어요').status).toBe('휴강')
    expect(M.parseUtterance('찹쌀떡 체험 취소됐어').status).toBe('휴강')
    // 부정이 섞인 말은 휴강으로도 진행으로도 확정하지 않는다
    expect(() => M.parseUtterance('찹쌀떡 휴강 아니고 14명')).toThrow(M.DemoError)
  })

  it('고쳐 말한 인원은 뒤의 수를 쓰고, 표시 없이 수가 두 번 나오면 읽지 않는다', () => {
    expect(M.parseUtterance('모나카 15명 아니고 14명').count).toBe(14)
    expect(() => M.parseUtterance('모나카 15명 14명')).toThrow(M.DemoError)
  })

  it('아직 열리지 않은 날의 인원, 여러 프로그램, 이름 없는 말은 지어내지 않는다', () => {
    expect(() => M.parseUtterance('내일 모나카 18명')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('모나카랑 찹쌀떡 30명')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('오늘 12명 왔어요')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('   ')).toThrow(M.DemoError)
  })
})

describe('똑똑이 먼저 묻는 흐름', () => {
  const s0 = fresh()

  it('처음 상태: 어제 젓가락 받침 만들기만 비어 있다', () => {
    expect(M.sessionsOn(M.TODAY_INDEX).map((x) => x.program.name)).toEqual(['모나카 만들기 체험', '찹쌀떡 만들기 체험', '어르신 제과 모임'])
    expect(M.sessionsOn(2).map((x) => M.sessionState(s0, x, '11:10'))).toEqual(['답 기다림'])
    expect(M.sessionsOn(1).map((x) => M.sessionState(s0, x, '11:10'))).toEqual(['기록됨'])
  })

  it('끝나고 10분 뒤부터 묻는다. 오늘 끝난 것을 먼저, 지난 날의 빠진 기록을 그다음에 묻는다', () => {
    expect(M.askTime(M.PROGRAMS[0])).toBe('11:10')
    expect(M.askTime(M.PROGRAMS[1])).toBe('15:40')
    expect(M.dueSessions(s0, '11:00').map((x) => x.program.name)).toEqual(['젓가락 받침 만들기'])
    expect(M.dueSessions(s0, '11:10').map((x) => x.program.name)).toEqual(['모나카 만들기 체험', '젓가락 받침 만들기'])
    expect(M.dueSessions(s0, '17:10')).toHaveLength(4)
  })

  it('꼭 답할 질문은 진행 여부와 인원 둘뿐이고, 예약 인원을 보기로 준다', () => {
    let c: M.Check = { ...MONAKA }
    expect(M.intro(s0, c)).toBe('방금 체험이 끝났어요.')
    expect(M.question(s0, c)).toMatchObject({ step: 'held', required: true, options: ['네, 끝났어요', '못 했어요'] })
    c = M.answer(s0, c, '네, 끝났어요')
    expect(M.question(s0, c)).toMatchObject({ step: 'count', text: '몇 분 오셨어요? 예약은 15명이었어요.', options: ['15명 그대로', '14명', '13명'] })
    c = M.answer(s0, c, '15명 그대로')
    expect(M.question(s0, c)).toMatchObject({ step: 'extra', required: false })
    c = M.answer(s0, c, '없어요')
    expect(M.question(s0, c).step).toBe('confirm')
    expect(M.checkRecord(s0, c)).toEqual({ date: M.TODAY, program: '모나카 만들기 체험', status: '진행', count: 15, note: '', group: '○○지역아동센터', reserved: 15 })
  })

  it('예약이 없는 주민 모임은 평소 인원을 보기로 준다', () => {
    const c = M.answer(s0, { ...BAKE }, '네, 끝났어요')
    expect(M.intro(s0, BAKE)).toBe('방금 모임이 끝났어요.')
    expect(M.question(s0, c)).toMatchObject({ text: '몇 분 오셨어요? 평소 9명쯤 와요.', options: ['8명', '9명', '10명'] })
  })

  it('예약보다 많이 적으면 이유를 한 번 묻고, 건너뛸 수 있다', () => {
    let c = M.answer(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '8')
    expect(M.question(s0, c)).toMatchObject({ step: 'low', text: '예약(15명)보다 적었네요. 이유를 남길까요?' })
    c = M.answer(s0, c, '단체 사정')
    c = M.answer(s0, c, '없어요')
    expect(M.checkRecord(s0, c).note).toBe('예약보다 적음: 단체 사정')
    const skip = M.answer(s0, M.answer(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '8'), M.SKIP)
    expect(skip.low).toBe('')
  })

  it('따로 남길 일은 종류를 고르고 짧게 적는다', () => {
    let c = M.answer(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '14명')
    c = M.answer(s0, c, '재료가 모자랐어요')
    expect(M.question(s0, c)).toMatchObject({ step: 'memo', text: '무엇이 모자랐나요?', input: 'text' })
    c = M.answer(s0, c, '모나카 껍질')
    expect(M.recordLine(M.checkRecord(s0, c))).toBe('14명 참석 · 재료 부족: 모나카 껍질')
  })

  it('못 했으면 인원을 묻지 않고 쉰 이유만 묻는다', () => {
    let c = M.answer(s0, { ...MONAKA }, '못 했어요')
    expect(M.question(s0, c)).toMatchObject({ step: 'reason', options: ['단체가 취소함', '시설 사정', '재료 사정', M.SKIP] })
    c = M.answer(s0, c, '단체가 취소함')
    expect(M.checkRecord(s0, c)).toMatchObject({ status: '휴강', count: null, note: '사유: 단체가 취소함' })
  })

  it('글로 한 답도 지금 질문의 답으로 읽는다', () => {
    let c = M.answerText(s0, { ...MONAKA }, '네 잘 끝났어요')
    expect(c.held).toBe('진행')
    c = M.answerText(s0, c, '14명 왔어요')
    expect(c.count).toBe(14)
    c = M.answerText(s0, c, '오븐 온도가 낮았어요')
    expect(M.checkRecord(s0, c).note).toBe('메모: 오븐 온도가 낮았어요')
    expect(M.answerText(s0, { ...MONAKA }, '취소됐어요').held).toBe('휴강')
    expect(() => M.answerText(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '열네 명')).toThrow(M.DemoError)
    expect(() => M.answerText(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '14명 아니 15명')).toThrow(M.DemoError)
  })

  it('보기에 없는 답과 잘못된 인원은 받지 않는다', () => {
    expect(() => M.answer(s0, { ...MONAKA }, '아마도')).toThrow(M.DemoError)
    const c = M.answer(s0, { ...MONAKA }, '네, 끝났어요')
    for (const v of ['', '-1', '101', '열넷']) expect(() => M.answer(s0, c, v)).toThrow(M.DemoError)
  })

  it('주고받은 말은 답한 순서대로 남고, 지난 날의 기록은 날짜를 붙여 묻는다', () => {
    let c: M.Check = { ...JEOT }
    expect(M.intro(s0, c)).toBe('어제 기록이 비어 있어요.')
    c = M.answer(s0, c, '네, 끝났어요')
    c = M.answer(s0, c, '12명 그대로')
    expect(M.transcript(s0, c).map((l) => l.text)).toEqual(['잘 끝났나요?', '네, 끝났어요', '몇 분 오셨어요? 예약은 12명이었어요.', '12명'])
    // 10월의 확인 필요 기록은 기록에 남은 단체와 예약 인원으로 묻는다
    const oct = { programId: 'P3', date: '2026-10-27' }
    expect(M.intro(s0, oct)).toBe('10월 27일 기록에 인원이 비어 있어요.')
    expect(M.question(s0, M.answer(s0, oct, '네, 끝났어요')).text).toBe('몇 분 오셨어요? 예약은 15명이었어요.')
  })
})

describe('보고서 초안 확인', () => {
  const blocks = R.parseDraft(data.report.draft)

  it('언어모델이 쓴 초안의 표 숫자가 예시 기록의 집계와 모두 같다', () => {
    const r = R.compareDraft(blocks, M.summary(fresh(), M.REPORT_MONTH))
    expect(r.checked).toBe(24)
    expect(r.wrong).toEqual([])
  })

  it('초안을 쓴 뒤 기록이 바뀌면 다른 숫자를 찾아낸다', () => {
    const s = M.saveRecord(fresh(), { date: '2026-10-27', program: '젓가락 받침 만들기', status: '진행', count: 13 })
    const r = R.compareDraft(blocks, M.summary(s, M.REPORT_MONTH))
    expect(r.wrong.map((w) => w.row + ':' + w.col).sort()).toEqual(['젓가락 받침 만들기:1', '젓가락 받침 만들기:2', '젓가락 받침 만들기:3', '젓가락 받침 만들기:5', '합계:1', '합계:2', '합계:5'].sort())
  })

  it('확인할 곳은 초안이 확인 필요라고 적은 곳과 특이사항이다', () => {
    const spots = R.reviewSpots(blocks)
    expect(spots.map((x) => [x.kind, x.title])).toEqual([
      ['check', '10월 8일(목) 어르신 제과 모임'],
      ['check', '10월 27일(화) 젓가락 받침 만들기, ○○복지관(예약 인원 15명)'],
      ['memo', '10월 22일(목) 찹쌀떡 만들기 체험'],
    ])
  })

  it('고친 글과 뺀 문단이 파일에 반영된다', () => {
    const [oven, , memo] = R.reviewSpots(blocks)
    const text = R.draftText(blocks, { [oven.id]: '10월 8일(목) 어르신 제과 모임: 오븐 고장. 10월 14일에 고쳤습니다.' }, { [oven.id]: '고침', [memo.id]: '빼기' })
    expect(text).toContain('10월 14일에 고쳤습니다')
    expect(text).not.toContain('오븐을 고쳤는지는')
    expect(text).not.toContain('팥앙금')
    expect(text).toContain('| 합계 | 18 | 274 | - | 1 | 1 |')
  })
})

describe('검토(11회차)에서 찾은 경우', () => {
  const s0 = fresh()
  const held = M.answer(s0, { ...MONAKA }, '네, 끝났어요')

  it('부정과 긍정이 섞인 글 답은 진행 여부로 읽지 않고 다시 고르게 한다', () => {
    for (const t of ['안 끝났어요', '취소는 아니고 끝났어요', '네, 한 명이 못 왔어요']) expect(() => M.answerText(s0, { ...MONAKA }, t)).toThrow(M.DemoError)
    expect(M.answerText(s0, { ...MONAKA }, '못 했어요').held).toBe('휴강')
    expect(M.answerText(s0, { ...MONAKA }, '네 잘 끝났어요').held).toBe('진행')
  })

  it('부호·소수·큰 수는 일부만 떼어 인원으로 읽지 않는다', () => {
    for (const t of ['모나카 -1명', '모나카 1.5명', '모나카 1000명']) expect(() => M.parseUtterance(t)).toThrow(M.DemoError)
    for (const t of ['-1명', '1.5명', '1000명']) expect(() => M.answerText(s0, held, t)).toThrow(M.DemoError)
    expect(M.answerText(s0, held, '14명 왔어요').count).toBe(14)
  })

  it("'취소는 아니고'를 휴강으로 읽지 않는다", () => {
    expect(() => M.parseUtterance('모나카 내일 취소는 아니고 18명 와요')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('찹쌀떡 취소는 아니고 어제 했어요 16명')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('내일 모나카 18명')).toThrow('아직 열리지 않은 날')
  })

  it('오늘이라도 끝나기 전의 프로그램은 진행으로 기록하지 않는다', () => {
    expect(() => M.parseUtterance('제과 오늘 9명 왔어요', '11:10')).toThrow('아직 끝나지 않았어요')
    expect(() => M.parseUtterance('제과 오늘 아직 안 끝났고 9명 예정', '11:10')).toThrow(M.DemoError)
    expect(M.parseUtterance('제과 오늘 9명 왔어요', '17:10').count).toBe(9)
    const rec = { date: M.TODAY, program: '어르신 제과 모임', status: '진행' as const, count: 9 }
    expect(() => M.saveRecord(s0, rec, '11:10')).toThrow(M.DemoError)
    expect(M.saveRecord(s0, rec, '17:10').journal.at(-1)?.count).toBe(9)
  })

  it('오늘 시작 시각이 지난 칸은 예약도 요청도 받지 않는다', () => {
    const gym = { room: '생활체육실' as const, day: M.TODAY_INDEX, time: 0 }
    expect(M.availability(s0, gym, '09:00')).toBe('신청 가능')
    expect(M.availability(s0, gym, '11:10')).toBe('지난 일정')
    expect(M.availability(s0, { ...gym, time: 2 }, '17:10')).toBe('신청 가능')
    expect(() => M.addBooking(s0, gym, 6, '주민 모임', '17:10')).toThrow(M.DemoError)
  })

  it('확인 대기로 저장한 일정은 곧바로 다시 묻지 않지만 확인할 목록에 남는다', () => {
    const s1 = M.saveRecord(s0, { date: M.TODAY, program: '모나카 만들기 체험', status: '확인 필요', note: '못 온다는 연락' })
    const monaka = M.sessionsOn(M.TODAY_INDEX)[0]
    expect(M.sessionState(s1, monaka, '11:10')).toBe('확인 대기')
    expect(M.dueSessions(s1, '11:10').map((x) => x.program.name)).toEqual(['젓가락 받침 만들기'])
    expect(M.pendingSessions(s1).map((x) => x.program.name)).toEqual(['모나카 만들기 체험'])
  })

  it('초안 표의 음수, 없는 행, 같은 행, 바뀐 머리행을 틀린 것으로 센다', () => {
    const s = M.summary(fresh(), M.REPORT_MONTH)
    const md = data.report.draft
    const bad = (from: string, to: string) => R.compareDraft(R.parseDraft(md.replace(from, to)), s).wrong
    expect(bad('| 모나카 만들기 체험 | 6 |', '| 모나카 만들기 체험 | -6 |').some((w) => w.row === '모나카 만들기 체험' && w.col === 1)).toBe(true)
    const extra = '| 합계 |'
    expect(bad(extra, '| 없는 프로그램 | 99 | 99 | 1.0 | 0 | 0 |\n' + extra).some((w) => w.row === '없는 프로그램')).toBe(true)
    expect(bad(extra, '| 모나카 만들기 체험 | 6 | 112 | 18.7 | 0 | 0 |\n' + extra).some((w) => w.got === '같은 행이 두 번 있음')).toBe(true)
    expect(bad('| 프로그램 | 진행 횟수 |', '| 프로그램 | 진행 |').some((w) => w.row === '(머리행)')).toBe(true)
    expect(R.compareDraft(R.parseDraft(md), s).wrong).toEqual([])
  })

  it('하위 줄이 있는 문단을 고쳐도 하위 줄은 남는다', () => {
    const blocks = R.parseDraft(data.report.draft)
    const withSub = R.reviewSpots(blocks).map((x) => blocks.find((b) => b.id === x.id)!).find((b) => b.sub.length > 0)!
    const text = R.draftText(blocks, { [withSub.id]: '고친 글' }, { [withSub.id]: '고침' })
    expect(text).toContain('- 고친 글\n  - ' + withSub.sub[0])
  })
})

describe('검토(12회차)에서 찾은 경우', () => {
  const s0 = fresh()
  const held = M.answer(s0, { ...MONAKA }, '네, 끝났어요')

  it('진행 여부는 정해 둔 짧은 답만 글로 받는다', () => {
    for (const t of ['처음에는 못 했지만 결국 끝났어요', '진행 중이네요', '곧 끝날 예정이에요', '네, 근데 늦게 끝났어요']) expect(() => M.answerText(s0, { ...MONAKA }, t)).toThrow(M.DemoError)
    expect(M.answerText(s0, { ...MONAKA }, '네, 끝났어요!').held).toBe('진행')
    expect(M.answerText(s0, { ...MONAKA }, '쉬었어요.').held).toBe('휴강')
  })

  it('인원은 숫자 하나와 짧은 꼬리말만 받는다', () => {
    for (const t of ['.5명', '−1명', '–1명', '14명은 아니에요', '14명 아니고 아직 안 셌어요', '1e2명']) expect(() => M.answerText(s0, held, t)).toThrow(M.DemoError)
    expect(M.answerText(s0, held, '14').count).toBe(14)
    expect(M.answerText(s0, held, '14명이요.').count).toBe(14)
  })

  it('기록 초안도 부정·전환이 섞이거나 수가 이상하면 확정하지 않는다', () => {
    for (const t of ['모나카 .5명', '모나카 −1명', '오늘 모나카 취소하지 않고 14명 왔어요', '모나카 14명은 아니에요', '모나카 14명 아니고 아직 안 셌어요']) expect(() => M.parseUtterance(t)).toThrow(M.DemoError)
  })

  it('날짜가 둘 이상이거나 읽지 않는 날짜 표현이면 확정하지 않고, ○월 ○일은 그대로 읽는다', () => {
    expect(() => M.parseUtterance('모나카 어제 아니고 오늘 14명 왔어요')).toThrow('날짜가 둘 이상')
    expect(() => M.parseUtterance('지난주 모나카 14명')).toThrow(M.DemoError)
    expect(() => M.parseUtterance('화요일 젓가락 받침 12명')).toThrow(M.DemoError)
    expect(M.parseUtterance('10월 27일 젓가락 받침 12명 왔어요', '17:10')).toMatchObject({ date: '2026-10-27', count: 12, status: '진행' })
    expect(() => M.parseUtterance('11월 31일 모나카 12명')).toThrow('달력에 없는')
  })

  it('초안 표의 합계 회당 평균 칸은 - 여야 한다', () => {
    const s = M.summary(fresh(), M.REPORT_MONTH)
    const md = data.report.draft.replace('| 합계 | 18 | 274 | - |', '| 합계 | 18 | 274 | 999 |')
    expect(R.compareDraft(R.parseDraft(md), s).wrong.some((w) => w.row === '합계' && w.col === 3)).toBe(true)
  })
})

describe('검토(13회차)에서 찾은 경우', () => {
  const s0 = fresh()

  it('기록 초안은 정해 둔 문장 꼴과 전체가 맞을 때만 읽는다', () => {
    for (const t of ['모나카 14명 예약했어요', '모나카 14명 신청했어요', '모나카 14명 안왔어요', '모나카 쉬었지만 오늘은 했어요', '모나카 14명 왔어요 근데 늦었어요'])
      expect(() => M.parseUtterance(t)).toThrow(M.DemoError)
    expect(M.parseUtterance('어제 젓가락 받침 만들기 12명 왔어요')).toMatchObject({ date: '2026-11-18', count: 12, status: '진행' })
    expect(M.parseUtterance('오늘 어르신 제과 모임 쉬었어요').status).toBe('휴강')
    expect(M.parseUtterance('모나카 하는 아이들이 오늘 못 온대요').status).toBe('확인 필요')
  })

  it('연도나 다른 꼴의 날짜는 오늘이나 올해로 바꾸지 않고 거절한다', () => {
    for (const t of ['2025년 10월 27일 젓가락 받침 12명 왔어요', '2026-10-27 젓가락 받침 12명 왔어요', '10/27 젓가락 받침 12명 왔어요'])
      expect(() => M.parseUtterance(t, '17:10')).toThrow(M.DemoError)
  })

  it("따로 남길 일은 '없어요'와 똑같을 때만 없다고 보고, 나머지는 메모로 남긴다", () => {
    const c = M.answer(s0, M.answer(s0, { ...MONAKA }, '네, 끝났어요'), '14명')
    expect(M.answerText(s0, c, '없어요.').extra).toBe('')
    const kept = M.answerText(s0, c, '없어진 재료가 있어요')
    expect(M.checkRecord(s0, kept).note).toBe('메모: 없어진 재료가 있어요')
  })
})

describe('검토(14회차)에서 찾은 경우', () => {
  it('신청한 뒤 시작 시각이 지난 예약은 승인하지 않고, 반려는 할 수 있다', () => {
    const gym = { room: '생활체육실' as const, day: M.TODAY_INDEX, time: 1 }
    const s1 = M.addBooking(fresh(), gym, 6, '주민 모임', '11:10')
    expect(() => M.decideBooking(s1, 'BOOK-1', true, '17:10')).toThrow(M.DemoError)
    expect(M.decideBooking(s1, 'BOOK-1', false, '17:10').bookings[0].status).toBe('반려')
    expect(M.decideBooking(s1, 'BOOK-1', true, '11:10').bookings[0].status).toBe('예약 확정')
  })

  it('고쳐 말한 앞의 인원도 0~100인지 본다', () => {
    for (const t of ['모나카 101명 아니고 14명', '모나카 999명 아니고 14명']) expect(() => M.parseUtterance(t)).toThrow(M.DemoError)
    expect(M.parseUtterance('모나카 15명 아니고 14명').count).toBe(14)
  })

  it('2절에 표가 둘 이상이면 틀린 것으로 센다', () => {
    const s = M.summary(fresh(), M.REPORT_MONTH)
    const extra = ['', '', '덧붙인 표', '', '| 프로그램 | 진행 횟수 | 참석 연인원 | 회당 평균 | 휴강 | 확인 대기 |', '|---|---|---|---|---|---|', '| 합계 | 99 | 999 | - | 1 | 1 |', ''].join('\n')
    const md = data.report.draft.replace('\n\n## 3.', extra + '\n## 3.')
    expect(md).not.toBe(data.report.draft)
    expect(R.compareDraft(R.parseDraft(md), s).wrong.some((w) => w.row === '(표)')).toBe(true)
  })
})
