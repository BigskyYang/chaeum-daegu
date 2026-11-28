/**
 * 서식별 초안의 숫자 대조 결과를 파일로 남긴다. 제안서 스크립트(scripts/render_proposal.py)가 이 파일을 읽는다.
 * 화면이 쓰는 것과 같은 코드(src/report.ts의 checkNumbers, formSpots)로 처음 예시 기록을 대조한다.
 * npm test 를 돌릴 때마다 다시 쓴다. 출력: 시제품/서식별초안/숫자대조_결과.json
 */
import { createHash } from 'node:crypto'
import { writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, it } from 'vitest'
import data from '../src/data.json'
import * as M from '../src/model'
import * as R from '../src/report'
import { FORMS, SEED } from '../src/store'

it('서식별 초안의 숫자 대조 결과를 파일로 남긴다', () => {
  const s = M.summary(M.createState(SEED), M.REPORT_MONTH)
  const forms = FORMS.filter((f) => f.kind === 'form').map((f) => {
    const { checked, wrong } = R.checkNumbers(f.blocks, s, f.project)
    const draft = data.report.forms.find((x) => x.id === f.id)!.draft
    return {
      id: f.id,
      이름: f.name,
      '대상 사업': f.project,
      '대조한 횟수·인원': checked,
      '어긋난 수': wrong.length,
      '확인 필요로 남긴 곳': R.formSpots(f.blocks).length,
      '초안 sha256': createHash('sha256').update(draft, 'utf8').digest('hex'),
    }
  })
  expect(forms.length).toBe(3)
  expect(forms.every((f) => f['대조한 횟수·인원'] > 0 && f['어긋난 수'] === 0)).toBe(true)
  const out = {
    설명: '화면 시제품의 서식별 초안을 처음 예시 기록의 집계와 대조한 결과. 수마다 그 수가 적힌 자리의 사업·프로그램·날짜 값과 견준다.',
    '만든 곳': '시제품/app/scripts/form-check.test.ts (npm test)',
    '대상 월': M.REPORT_MONTH,
    '예시 기록 수': SEED.length,
    서식: forms,
  }
  // 테스트는 시제품/app 에서 돌린다(npm test). 화면 환경(jsdom)에서는 import.meta.url 이 파일 주소가 아니라서 작업 폴더를 기준으로 삼는다
  writeFileSync(resolve(process.cwd(), '..', '서식별초안', '숫자대조_결과.json'), JSON.stringify(out, null, 1) + '\n', 'utf8')
})
