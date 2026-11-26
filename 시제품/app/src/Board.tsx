import type { ReactNode } from 'react'
import { Bot, Chips } from './chat'
import * as M from './model'
import { ProgramTable, ProjectTable, ReportCanvas, Stats } from './Month'
import { shotState } from './store'
import { CheckThread, Preview } from './Today'
import { Icon } from './ui'

/**
 * 제안서에 넣는 그림용 화면 (?shot=board).
 * 시제품의 실제 컴포넌트를 미리 정한 예시 상태로 늘어놓는다. 단추는 눌러도 움직이지 않는다.
 * rows=top 이면 ①②③(휴대폰에서 묻고 답하기)만, rows=middle 이면 ④(사업별 집계)만, rows=bottom 이면 ⑤(서식을 골라 초안 확인)만 그린다.
 */
const noop = () => {}

function Cell({ n, title, wide, children }: { n: number; title: string; wide?: boolean; children: ReactNode }) {
  return (
    <section className={'cell' + (wide ? ' wide' : '')}>
      <header>
        <span className="n">{n}</span>
        <strong>{title}</strong>
      </header>
      <div className="cellbody">{children}</div>
    </section>
  )
}

/** 휴대폰 틀. 묻고 답하는 일은 휴대폰에서 한다 */
function Phone({ children }: { children: ReactNode }) {
  return (
    <div className="phone">
      <div className="phonebar" aria-hidden="true">
        <span>11:10</span>
        <span className="notch" />
        <span>LTE</span>
      </div>
      <div className="phonebody">{children}</div>
    </div>
  )
}

/** 체험이 끝나면 오는 문자(예시). 문자 발송은 연결하지 않았다 */
function Sms() {
  const s = M.sessionsOn(M.TODAY_INDEX)[0]
  return (
    <div className="sms">
      <p className="smsfrom">
        <span className="avatar" aria-hidden="true">
          채
        </span>
        <strong>채움</strong>
      </p>
      <p className="stamp">오늘 {M.clockLabel(M.askTime(s.program))}</p>
      <div className="smsbubble">
        <p>
          [채움] {s.program.name}
          {s.group ? ` (${s.group})` : ''} 기록을 남겨 주세요. 질문은 두 개예요.
        </p>
        <span className="smslink">눌러서 답하기 ›</span>
      </div>
      <p className="smsnote">예시 화면 · 문자 발송은 아직 연결하지 않았어요</p>
    </div>
  )
}

export function Board({ rows }: { rows?: string | null }) {
  const ask = shotState('ask')!
  const confirm = shotState('confirm')!
  const month = shotState('month')!
  // 그림에는 길이가 짧고 세 사업이 한눈에 보이는 사업결과 보고서 초안을 싣는다(화면4 그림은 지방보조금 실적보고서)
  const report = shotState('report-coop')!
  const s = M.summary(month.demo, M.REPORT_MONTH)
  return (
    <div className="board">
      {(!rows || rows === 'top') && (
        <div className="boardgrid">
          <Cell n={1} title="체험이 끝나면 문자가 온다">
            <Phone>
              <Sms />
            </Phone>
          </Cell>
          <Cell n={2} title="누르면 채움이 먼저 묻는다">
            <Phone>
              <div className="thread">
                <CheckThread state={ask} dispatch={noop} />
              </div>
            </Phone>
          </Cell>
          <Cell n={3} title="누른 답이 그대로 기록이 된다">
            <Phone>
              <div className="thread">
                <Bot>
                  <p>이렇게 기록할게요.</p>
                  <Chips
                    items={[
                      { label: <><Icon name="check" size={18} /> 저장</>, strong: true, onPick: noop },
                      { label: '다시 답하기', onPick: noop },
                    ]}
                  />
                </Bot>
              </div>
              <Preview state={confirm} />
            </Phone>
          </Cell>
        </div>
      )}
      {(!rows || rows === 'middle') && (
          <Cell n={4} title="한 달 기록을 사업별로 모은다" wide>
            <div className="monthcols">
              <div>
                <p className="lead">{Number(M.REPORT_MONTH.slice(5))}월 기록을 모았어요.</p>
                <Stats s={s} />
                <ProgramTable s={s} compact />
              </div>
              <div>
                <p className="lead">사업별로 보면 이래요.</p>
                <ProjectTable s={s} />
                <p className="sub">보고서는 사업마다 따로 내요. 일정에 사업 구분을 붙여 두면 같은 기록이 사업별로 모여요.</p>
              </div>
            </div>
          </Cell>
      )}
      {(!rows || rows === 'bottom') && (
          <Cell n={5} title="서식을 고르면 그 서식의 초안이 나온다. '확인 필요'만 채운다" wide>
            <ReportCanvas state={report} dispatch={noop} board />
          </Cell>
      )}
    </div>
  )
}
