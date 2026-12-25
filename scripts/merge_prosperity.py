import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'


# Runtime metadata: 萬家福／樂家康 share one activity catalog.
data_path = PUB / 'assets' / 'data.js'
raw = data_path.read_text(encoding='utf-8')
prefix = 'window.SPORT_DATA='
assert raw.startswith(prefix) and raw.endswith(';')
data = json.loads(raw[len(prefix):-1])
wan = data['stores']['wanjiafu']
wan['name'] = '萬家福／樂家康'
wan['short'] = '萬家福／樂家康'
data['stores'].pop('lejiakang', None)
data_path.write_text(prefix + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';', encoding='utf-8')

# Keep old /lejiakang/ links working, but make them a noindex redirect.
lej_dir = PUB / 'lejiakang'
lej_dir.mkdir(parents=True, exist_ok=True)
(lej_dir / 'index.html').write_text('''<!doctype html><html lang="zh-Hant"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><link rel="canonical" href="https://sport.meshthings.com/wanjiafu/"><meta http-equiv="refresh" content="0;url=/wanjiafu/"><title>萬家福／樂家康｜揮汗有禮</title></head><body><p>萬家福與樂家康共用同一份活動商品清單，正在前往<a href="/wanjiafu/">萬家福／樂家康</a>。</p></body></html>''', encoding='utf-8')

# Guardrails. build_v2.py 產生頁面時就把兩個通路合併，不應再出現單獨的樂家康。
assert 'lejiakang' not in data['stores']
assert data['stores']['wanjiafu']['name'] == '萬家福／樂家康'
assert '/lejiakang/</loc>' not in (PUB / 'sitemap.xml').read_text(encoding='utf-8')
for p in PUB.rglob('*.html'):
    if p.parent == lej_dir:
        continue
    text = p.read_text(encoding='utf-8')
    assert 'href="/lejiakang/"' not in text, p
    assert '<h2>樂家康</h2>' not in text and '<b>樂家康</b>' not in text, p

print('CHANNEL MERGE PASSED: 萬家福／樂家康 displayed as one shared channel')
