// 빌드 결과(dist)를 한 파일로 합쳐 시제품/화면_시제품.html 로 쓴다.
// 파일을 더블클릭해 열어도(file://) 움직이도록, 따로 불러오는 JS·CSS를 문서 안에 넣는다.
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const dist = join(here, '..', 'dist')
let html = readFileSync(join(dist, 'index.html'), 'utf8')
let scripts = 0
let styles = 0
html = html.replace(/<script type="module"[^>]*\ssrc="\.\/([^"]+)"[^>]*><\/script>/g, (_, file) => {
  scripts += 1
  const js = readFileSync(join(dist, file), 'utf8').replace(/<\/script/gi, '<\/script')
  return '<script type="module">' + js + '</script>'
})
html = html.replace(/<link rel="stylesheet"[^>]*\shref="\.\/([^"]+)"[^>]*>/g, (_, file) => {
  styles += 1
  return '<style>' + readFileSync(join(dist, file), 'utf8') + '</style>'
})
if (scripts !== 1 || styles !== 1) throw new Error(`묶을 파일 수가 예상과 다르다 (js ${scripts}, css ${styles})`)
if (/\s(src|href)="\.\//.test(html)) throw new Error('따로 불러오는 파일이 남아 있다')
const out = join(here, '..', '..', '화면_시제품.html')
writeFileSync(out, html)
console.log('한 파일로 저장:', out, Math.round(html.length / 1024) + ' KB')
