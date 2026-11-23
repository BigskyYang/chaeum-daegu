import type { ReactNode } from 'react'
import { Bot, Chips } from './chat'
import { MonthTurn, ReportCanvas } from './Month'
import { shotState } from './store'
import { CheckThread, Preview } from './Today'
import { Icon } from './ui'

/**
 * 제안서에 넣는 그림용 화면 (?shot=board).
 * 시제품의 실제 컴포넌트를 미리 정한 예시 상태로 늘어놓는다. 단추는 눌러도 움직이지 않는다.
 * rows=top 이면 ①②③(묻기·기록·집계)만, rows=bottom 이면 ④(보고서 초안 확인)만 그린다.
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

export function Board({ rows }: { rows?: string | null }) {
  const ask = shotState('ask')!
  const confirm = shotState('confirm')!
  const month = shotState('month')!
  const report = shotState('report')!
  return (
    <div className="board">
      {rows !== 'bottom' && (
        <div className="boardgrid">
          <Cell n={1} title="체험이 끝나면 똑똑이 먼저 묻는다">
            <div className="thread">
              <CheckThread state={ask} dispatch={noop} />
            </div>
          </Cell>
          <Cell n={2} title="누른 답이 그대로 기록이 된다">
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
          </Cell>
          <Cell n={3} title="한 달 기록을 모아 보여 준다">
            <div className="thread">
              <MonthTurn state={month} dispatch={noop} compact />
            </div>
          </Cell>
        </div>
      )}
      {rows !== 'top' && (
        <Cell n={4} title="AI가 쓴 보고서 초안에서 확인할 곳만 고른다" wide>
          <ReportCanvas state={report} dispatch={noop} board />
        </Cell>
      )}
    </div>
  )
}
