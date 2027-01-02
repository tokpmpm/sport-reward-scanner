import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'
DATA = json.loads((ROOT / 'data' / 'recommendations.json').read_text(encoding='utf-8'))


def e(value):
    return html.escape(str(value), quote=True)


allowance_by_store = {x['store']: int(x['amount']) for x in DATA['allowances']}
errors = []
for item in DATA['items']:
    allowance = int(item['allowance'])
    total = int(item['total'])
    extra = int(item['extra'])
    if item['store'] not in allowance_by_store:
        errors.append(f"unknown store: {item['store']}")
    elif allowance_by_store[item['store']] != allowance:
        errors.append(f"allowance mismatch: {item['id']}")
    if total - allowance != extra:
        errors.append(f"extra mismatch: {item['id']} ({total}-{allowance}!={extra})")
    if extra < 0:
        errors.append(f"negative extra: {item['id']}")
    if item.get('image') and not item.get('imageAlt'):
        errors.append(f"missing imageAlt: {item['id']}")

if errors:
    raise SystemExit('RECOMMENDATION QA FAILED:\n- ' + '\n- '.join(errors))

items = sorted(DATA['items'], key=lambda x: (int(x['extra']), x['store'], x['title']))

store_order = ['seven', 'family', 'hilife', 'pxmart', 'prosperity']
store_labels = {
    'seven': '7-ELEVEN',
    'family': '全家',
    'hilife': '萊爾富',
    'pxmart': '全聯',
    'prosperity': '萬家福／樂家康',
}
present = {x['storeKey'] for x in items}
filter_html = '<button class="chip" type="button" data-recommendation-filter="all" aria-pressed="true">補最少</button>'
filter_html += ''.join(
    f'<button class="chip" type="button" data-recommendation-filter="{e(key)}" aria-pressed="false">{e(store_labels[key])}</button>'
    for key in store_order if key in present
)

cards = []
for item in items:
    extra = int(item['extra'])
    extra_label = '0 元' if extra == 0 else f'+{extra} 元'
    extra_class = ' zero' if extra == 0 else ''
    lines = ''.join(f'<li>{e(line)}</li>' for line in item['lines'])
    media = ''
    if item.get('image'):
        media = (
            f'<figure><img src="{e(item["image"])}" alt="{e(item["imageAlt"])}" '
            f'width="72" height="96" loading="lazy" decoding="async"></figure>'
        )
    cards.append(
        f'''<article class="pick" data-recommendation-card data-id="{e(item['id'])}" data-store="{e(item['storeKey'])}" data-store-name="{e(item['store'])}" data-title="{e(item['title'])}" data-extra="{extra}" data-has-photo="{'1' if item.get('image') else '0'}">
<div class="pay{extra_class}"><strong>{extra_label}</strong><span>{'當時剛好折完' if extra == 0 else '當時補差額'}</span></div>
<div class="body">{media}<p class="where">{e(item['store'])}</p><h3>{e(item['title'])}</h3><ul>{lines}</ul>
<p class="sum">2026 年可折 {int(item['allowance'])} 元（已截止），當時商品總額 {int(item['total'])} 元</p>
<a data-recommendation-link href="{e(item['link'])}">{e(item['linkLabel'])}<span aria-hidden="true"> →</span></a></div>
</article>'''
    )

section = f'''<section class="sec" data-recommendations><div class="wrap">
<div class="sec-h"><h2>2026 年 <span class="nb">50 元</span>怎麼換最划算？<span class="nb">（已截止）</span></h2><p>活動已經結束，以下是 2026 年網友回報的兌換組合和當時要補的金額，留作備查。當時 <span class="nb">7-ELEVEN、</span>全家可折 55 元，萊爾富可折 60 元。</p></div>
<div class="chips" role="group" aria-label="篩選推薦通路">{filter_html}</div>
<div class="picks">{''.join(cards)}</div>
<div class="recommendation-empty" data-recommendation-empty>目前這個通路還沒有網友推薦組合。</div>
<p class="note tail">2026 年網友回報整理（{e(DATA['updatedAt'])}）。價格、促銷和庫存是當時的狀況，現在可能不同。</p>
</div></section>'''

index = PUB / 'index.html'
text = index.read_text(encoding='utf-8')
marker = '<!--recommendations-->'
if marker not in text:
    raise SystemExit('RECOMMENDATION BUILD FAILED: recommendations marker not found')
text = text.replace(marker, section, 1)

js = '<script src="/assets/recommendations.js" defer></script>'
if js not in text:
    text = text.replace('</body>', js + '</body>', 1)
index.write_text(text, encoding='utf-8')

print(f'RECOMMENDATION QA PASSED {len(items)} items')
