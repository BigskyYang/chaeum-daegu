import * as M from './model'
import { Icon, Seg } from './ui'

interface Props {
  demo: M.DemoState
  room: M.Room
  selected: M.Slot | null
  /** planner: 운영자가 빈 시간을 고른다 / booking: 주민이 신청할 시간을 고른다 */
  mode: 'planner' | 'booking'
  onRoom: (room: M.Room) => void
  onSelect: (slot: M.Slot) => void
  /** 그림용: 지난 요일을 접는다 */
  compact?: boolean
  /** 지금 시각(오늘의 지난 시간대를 막는다) */
  now?: string
}

function cellText(a: M.Availability, slot: M.Slot, mode: Props['mode']): string {
  if (a === '신청 가능') return mode === 'planner' ? '빈 시간' : '신청 가능'
  if (a === '이용 중') return M.occupant(slot)?.name ?? '이용 중'
  return a
}

const TONE: Record<M.Availability, string> = {
  '신청 가능': 'free',
  '승인 대기': 'wait',
  '예약 확정': 'busy',
  '이용 중': 'busy',
  휴관: 'off',
  '지난 일정': 'off',
  '선택 불가': 'off',
}

const ROOM_OPTIONS = M.ROOMS.map((r) => ({ value: r, label: r }))

export function Timetable({ demo, room, selected, mode, onRoom, onSelect, compact, now }: Props) {
  const days = M.DAY_NAMES.map((_, i) => i)
  return (
    <section className={'card week' + (compact ? ' compact' : '')} aria-label="이번 주 시간표">
      <header className="cardhead">
        <h2>이번 주</h2>
        <Seg label="공간" value={room} options={ROOM_OPTIONS} onChange={onRoom} />
      </header>
      <div className="tablewrap" tabIndex={0} aria-label="주간 시간표">
        <table>
          <thead>
            <tr>
              <th scope="col" />
              {days.map((d) => (
                <th key={d} scope="col" className={(d < M.TODAY_INDEX ? 'past ' : '') + (d === M.TODAY_INDEX ? 'today' : '')}>
                  <span>{M.DAY_NAMES[d]}</span>
                  <b>{Number(M.isoDate(d).slice(8))}</b>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {M.TIMES.map((t, ti) => (
              <tr key={t}>
                <th scope="row">{t.split('–')[0]}</th>
                {days.map((d) => {
                  const slot: M.Slot = { room, day: d, time: ti }
                  const a = M.availability(demo, slot, now)
                  const free = a === '신청 가능'
                  const chosen = !!selected && M.slotKey(selected) === M.slotKey(slot)
                  return (
                    <td key={d} className={d < M.TODAY_INDEX ? 'past' : undefined}>
                      <button
                        type="button"
                        className={'slot ' + TONE[a] + (chosen ? ' chosen' : '')}
                        disabled={!free}
                        aria-pressed={free ? chosen : undefined}
                        aria-label={`${M.slotLabel(slot)} ${cellText(a, slot, mode)}`}
                        onClick={() => onSelect(slot)}
                      >
                        {free ? <Icon name={chosen ? 'check' : 'plus'} size={16} /> : null}
                        <span>{a === '지난 일정' ? '' : cellText(a, slot, mode)}</span>
                      </button>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
