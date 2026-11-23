"""hwpx 서식 2의 쪽수를 어림한다 (한글 없이). 글자 폭은 팀 파일의 실제 줄바꿈으로 맞춘 값.
usage: python estimate.py <hwpx> [--blocks] [--fig12 <cm>]
"""
import math, re, sys, zipfile
from lxml import etree

HP = '{http://www.hancom.co.kr/hwpml/2011/paragraph}'
HH = '{http://www.hancom.co.kr/hwpml/2011/head}'
W_H, W_A, W_S, W_O = 0.98, 0.64, 0.29, 0.6
PAGE_H, PAGE_W = 72850, 48190


NARROW = set("()[].,:;'\"!|/-·")
def cw(c):
    if c == ' ':
        return W_S
    if '가' <= c <= '힣':
        return W_H
    if c.isdigit():
        return 0.55
    if c in NARROW:
        return 0.33
    if ord(c) < 128:
        return 0.6
    return W_O


z = zipfile.ZipFile(sys.argv[1])
hdr = etree.fromstring(z.read('Contents/header.xml'))
sec = etree.fromstring(z.read('Contents/section0.xml'))
csize = {c.get('id'): int(c.get('height')) for c in hdr.iter(HH + 'charPr')}
pinfo = {}
for p in hdr.iter(HH + 'paraPr'):
    s = etree.tostring(p, encoding='unicode')
    left = int(re.search(r'<hc:left value="(-?\d+)"', s).group(1))
    intent = int(re.search(r'<hc:intent value="(-?\d+)"', s).group(1))
    ls = int(re.search(r'lineSpacing type="\w+" value="(\d+)"', s).group(1))
    keep = 'breakNonLatinWord="KEEP_WORD"' in s
    pinfo[p.get('id')] = (left, intent, ls, keep)


def lines_of(p, width):
    left, intent, ls, keep = pinfo.get(p.get('paraPrIDRef'), (0, 0, 160, True))
    w = width - left
    chars = []  # (char, size)
    for r in p.findall(HP + 'run'):
        h = csize.get(r.get('charPrIDRef'), 1000)
        for t in r.findall(HP + 't'):
            chars += [(c, h) for c in (t.text or '')]
    if not chars:
        h = csize.get(p.find(HP + 'run').get('charPrIDRef'), 1000) if p.find(HP + 'run') is not None else 1000
        return [h * ls / 100]
    # 단어 단위(또는 글자 단위) 채우기
    units, cur = [], []
    for c, h in chars:
        cur.append((c, h))
        if c == ' ' or not keep:
            units.append(cur); cur = []
    if cur:
        units.append(cur)
    lines, x, hmax, first = [], 0, 0, True
    for u in units:
        uw = sum(cw(c) * h for c, h in u)
        avail = w - (abs(intent) if (not first and intent < 0) else 0)
        if x + uw > avail and x > 0:
            lines.append(hmax * ls / 100); x, hmax, first = 0, 0, False
        x += uw
        hmax = max(hmax, max(h for _, h in u))
    lines.append(hmax * ls / 100)
    return lines


def tbl_rows(t):
    rows = []
    for tr in t.findall(HP + 'tr'):
        rh = 0
        for tc in tr.findall(HP + 'tc'):
            w = int(tc.find(HP + 'cellSz').get('width')) - 1020
            ps = tc.find(HP + 'subList').findall(HP + 'p')
            ch = sum(item_height(p, w) for p in ps)
            last = ps[-1]
            lh = csize.get(last.find(HP + 'run').get('charPrIDRef'), 1000) if last.find(HP + 'run') is not None else 1000
            ch -= lh * (pinfo.get(last.get('paraPrIDRef'), (0, 0, 160, 1))[2] - 100) / 100  # 마지막 줄 간격 제외
            m = tc.find(HP + 'cellMargin')
            ch += (int(m.get('top')) + int(m.get('bottom'))) if tc.get('hasMargin') == '1' else 280
            rh = max(rh, ch)
        rows.append(rh)
    return rows


def item_height(p, width):
    return sum(h for kind, h in items(p, width))


def items(p, width):
    """문단을 쪽 나눔 단위로: ('line', h) / ('pic', h) / ('row', h)"""
    out = []
    objs = False
    for r in p.findall(HP + 'run'):
        for o in r:
            if o.tag == HP + 'tbl':
                objs = True
                out += [('row', h) for h in tbl_rows(o)]
                out[-1] = ('row', out[-1][1] + 570)
            elif o.tag == HP + 'pic':
                objs = True
                out.append(('pic', int(o.find(HP + 'sz').get('height')) + 600))
    has_text = any((t.text or '').strip() for t in p.iter(HP + 't') if t.getparent().getparent() is p)
    if not objs or has_text:
        out = [('line', h) for h in lines_of(p, width)] + out
    return out


body = sec.findall(HP + 'p')
txt = [''.join(t.text or '' for t in p.iter(HP + 't')) for p in body]
a = next(i for i, t in enumerate(txt) if '【서식 2】' in t)
b = next(i for i, t in enumerate(txt) if '【서식 3】' in t)
fig12 = 0.0
if '--fig12' in sys.argv:
    fig12 = float(sys.argv[sys.argv.index('--fig12') + 1])

page, used = 1, 0.0
blocks, cur_sec, cur_block = {}, '1', '1절 앞부분'
for i in range(a, b):
    p = body[i]
    t = txt[i].strip()
    m = re.match(r'^(\d)\. ', t)
    if m and p.get('paraPrIDRef') == '66':
        cur_sec = m.group(1); cur_block = t[:20]
    elif t.startswith('○ '):
        cur_block = cur_sec + '절 ' + t[2:24]
    its = items(p, PAGE_W)
    if fig12 and '넣을 자리' in t:
        its = [('pic', fig12 * 2835.0)]
    for kind, h in its:
        if used + h > PAGE_H:
            if kind == 'pic' or h < PAGE_H * 0.15:
                if '--pages' in sys.argv: print('  %d쪽 끝: %.0f%% 참, 다음: %s %s' % (page, used / PAGE_H * 100, kind, cur_block[:30]))
                page += 1; used = 0.0
            else:  # 긴 행은 나뉜다
                if '--pages' in sys.argv: print('  %d쪽 끝: (긴 행이 나뉨) %s' % (page, cur_block[:30]))
                used = (used + h) - PAGE_H; page += 1
                blocks[cur_block] = blocks.get(cur_block, 0) + h
                continue
        used += h
        blocks[cur_block] = blocks.get(cur_block, 0) + h
print('서식 2 어림: %d쪽 (마지막 쪽 %.0f%% 참)' % (page, used / PAGE_H * 100), ('(그림 1·2 각 %.1fcm 높이 가정)' % fig12) if fig12 else '(그림 1·2 자리는 글 한 줄로 셈)')
if '--blocks' in sys.argv:
    for k, v in sorted(blocks.items(), key=lambda kv: -kv[1]):
        print('  %5.2f쪽  %s' % (v / PAGE_H, k))
