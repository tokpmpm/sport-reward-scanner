"""檢查建置後的文字：期限、清單年份、2027 頁與常見問題結構化資料。"""
import html, json, pathlib, re
from site_text import PHASE_FIELDS, load_campaign, load_guide, resolve_campaign

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'
CAMPAIGN = load_campaign()
GUIDE = load_guide()
CLOSED = CAMPAIGN['couponClosed']
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def read(rel):
    return (PUB / rel).read_text(encoding='utf-8')


def visible(text):
    text = re.sub(r'(?s)<head>.*?</head>|<script.*?</script>', '', text)
    return html.unescape(re.sub(r'<[^>]+>', '', text))


home = read('index.html')
home_text = visible(home)
LEAD = '每週完成一項指定運動任務並上傳紀錄，通過審查可領 50 元運動幣（每季限量 200 萬份，發完為止）'
for phrase in (CAMPAIGN['nextTitle'], LEAD, CAMPAIGN['couponExpired'], '已截止，留作備查'):
    check(phrase in home_text, f'首頁缺少：{phrase}')
main = re.search(r'(?s)<main.*</main>', home).group(0)
entries = [(h, visible(x)) for h, x in re.findall(r'(?s)<a class="entry[^"]*" href="([^"]+)">(.*?)</a>', main)]
check(entries == [('/2027/', '2027 怎麼參加'), ('/500/', '抽中 500 元運動幣？1/18 上午 10 點起領'), ('/2027/#where', '2027 哪裡可以換？官方還沒公布')], f'首頁三個入口不符：{entries}')
order = [main.find(x) for x in ('<h1', 'class="entries"', 'class="stores', 'id="search"', 'class="nycard', '沒有條碼／不好掃', 'data-recommendations', '大家可能在找', 'id="faq"')]
check(-1 not in order and order == sorted(order), f'首頁區塊順序不符：{order}')
check('/scan/' in main[order[3]:order[4]], '掃條碼要和搜尋放在一起')

HOME_TITLE = '揮汗有禮可以換什麼？2027 年 1/18 開跑、通路待公布｜附 2026 兌換清單'
for tag in (f'<title>{HOME_TITLE}</title>', f'property="og:title" content="{HOME_TITLE}"', f'name="twitter:title" content="{HOME_TITLE}"'):
    check(tag in home, f'首頁標題不符：{tag}')
plain = re.sub(r'</?span[^>]*>', '', home)
for m in re.finditer(r'可領 50 元運動幣', plain):
    check(plain.startswith(('，每季限量，發完為止', '（每季限量 200 萬份，發完為止）'), m.end()), '首頁有 50 元運動幣沒有註明每季限量')

schemas = [json.loads(x) for x in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', home)]
schemas = [y for x in schemas for y in (x if isinstance(x, list) else [x])]
faq = next(x for x in schemas if x.get('@type') == 'FAQPage')
structured = [(q['name'], q['acceptedAnswer']['text']) for q in faq['mainEntity']]
shown = [(html.unescape(q), html.unescape(a)) for q, a in re.findall(r'<details(?: open)?><summary>([^<]+)</summary><p>([^<]+)</p></details>', home)]
check(structured == shown, '常見問題的 JSON-LD 和畫面不一致')

stores = ['7-eleven', 'familymart', 'hilife', 'pxmart', 'wanjiafu']
products = sorted(p.parent.name for p in (PUB / 'product').glob('*/index.html'))
for rel in [f'{s}/index.html' for s in stores] + [f'product/{p}/index.html' for p in products] + ['lookup/index.html', 'scan/index.html']:
    text = visible(read(rel))
    check(text.count(CLOSED) == 1, f'{rel} 的「{CLOSED}」要剛好出現一次')
    check(CAMPAIGN['archiveNote'] in text, f'{rel} 缺少備查說明')
    check(CAMPAIGN['nextListStatus'] in text, f'{rel} 缺少 2027 清單狀態')
for s in stores:
    title = re.search(r'<title>(.*?)</title>', read(f'{s}/index.html')).group(1)
    name = ' 7-11 ' if s == '7-eleven' else ''
    check(title.startswith(f'揮汗有禮{name}') and '可以換什麼？2026 清單（已截止），2027 待公布' in title, f'{s} 標題不符：{title}')
for rel in ['index.html', 'scan/index.html', 'lookup/index.html'] + [f'{s}/index.html' for s in stores] + [f'product/{p}/index.html' for p in products]:
    desc = re.search(r'<meta name="description" content="([^"]*)"', read(rel)).group(1)
    check(desc.count(CLOSED) == 1, f'{rel} 搜尋說明沒有寫明已截止')
# 金額要看得出是 2026 年、已截止或當時的事。
for path in PUB.rglob('index.html'):
    for m in re.finditer(r'[^。\n]*可折 \d+ 元[^。\n]*', visible(path.read_text(encoding='utf-8'))):
        check('2026 年可折' in m.group(0) and '已截止' in m.group(0) or '當時' in m.group(0), f'{path.relative_to(PUB)} 的金額沒標明已截止：{m.group(0)}')
for p in products:
    labels = re.findall(r'<span class="status-label">([^<]+)</span>', read(f'product/{p}/index.html'))
    allowed = {CAMPAIGN['eligibleLabel'], CAMPAIGN['eligibleCategoryLabel'], '尚未確認'}
    check(labels and set(labels) <= allowed, f'product/{p} 的兌換標示沒有年份')

guide = read('2027/index.html')
guide_text = visible(guide)
check(html.escape(GUIDE['title']) in guide, '2027 頁標題不符')
check('非官方整理' in guide_text and CAMPAIGN['siteUpdatedAt'] in guide_text, '2027 頁缺少非官方標示或更新日期')
positions = [guide.find(f'<h2>{html.escape(s["title"])}</h2>') for s in GUIDE['sections']]
check(-1 not in positions and positions == sorted(positions), '2027 頁段落缺漏或順序不符')
for source in GUIDE['sources']:
    check(html.escape(source['url']) in guide, f'2027 頁缺少來源：{source["label"]}')
check('/2027/</loc>' in read('sitemap.xml'), 'sitemap 缺少 2027 頁')

# 通路卡的數字要和通路頁一致，也要對得到官方清單。
official = {s: json.loads((ROOT / f'data/official/{k}.json').read_text(encoding='utf-8')) for s, k in zip(stores, ('seven', 'family', 'hilife', 'pxmart', 'wanjiafu'))}
cards = dict(re.findall(r'<a class="store" href="/([^/"]+)/"><b>.*?</b><span>([^<]+)</span>', home))
check(list(cards) == ['hilife', '7-eleven', 'pxmart', 'familymart', 'wanjiafu'], '首頁通路卡缺漏或順序不符')
check('可折' not in ''.join(re.findall(r'(?s)<a class="store".*?</a>', home)), '首頁通路卡不再顯示可折金額')
for s in stores:
    others = re.findall(r'<a class="store" href="/([^/"]+)/">.*?2026 年可折 \d+ 元（已截止）', read(f'{s}/index.html'))
    check(others == [x for x in stores if x != s], f'{s} 的「看其他通路」被改到了：{others}')
for s in stores:
    page, store = read(f'{s}/index.html'), official[s]
    check(f'<strong>{cards.get(s)}</strong>' in page, f'{s} 通路卡和通路頁的數字不一致')
    total = store.get('officialTotal', store.get('officialCategoryCount'))
    check(str(total) in cards.get(s, ''), f'{s} 通路卡的數字對不到官方清單')
    for prefix, cats in (('cat', store['categories']), ('bonus', store.get('bonusCategories', []))):
        for i, cat in enumerate(cats, 1):
            block = re.search(rf'id="{prefix}-{i}".*?</(?:details|article)>', page, re.S)
            shown_items = [html.unescape(x) for x in re.findall(r'<li>(.*?)</li>', block.group(0))] if block else []
            check(block and html.escape(cat['name']) in block.group(0) and shown_items == list(dict.fromkeys(cat.get('items', []))), f'{s} 的 {prefix}-{i} 品項不符')

# 500 元運動幣頁：期望值照運動部公布內容寫死，不從建置資料取。
coin_path = PUB / '500/index.html'
coin = coin_path.read_text(encoding='utf-8') if coin_path.exists() else ''
coin_text = visible(coin)
check(coin, '沒有 /500/ 頁')
check(re.findall(r'<li>(\d\d)</li>', coin) == ['07', '09', '13', '29', '41', '47', '55', '75', '80'], '/500/ 末兩碼不符')
for phrase in ('500 元運動幣怎麼領、怎麼用？', '2026 延續活動拿到金級證書，而且身分證末兩碼是', '2027/1/18（一）上午 10 點起', '到活動官網登入領取', '6/30 前完成領用', '逾期失效', '官網只寫「合作店家」，還沒公告店家名單。', '能不能分次', '能不能找零', '能不能和 50 元幣一起用', '6/30 前只要領到，還是也要花完', '不用抽籤，每季限量', '本站不是運動部官方網站', '2027/1/2 查看'):
    check(phrase in coin_text, f'/500/ 缺少：{phrase}')
for name in ('7-ELEVEN', '7-11', '全家', '萊爾富', 'OKmart', '全聯', '萬家福', '樂家康', '美廉社', '美聯社', '添裝備', '看比賽', '現在可以領', '即將'):
    check(name not in coin, f'/500/ 不可出現：{name}')
COIN_TITLE = '揮汗有禮 500 元運動幣怎麼領、怎麼用？2027/1/18 起領取'
check(f'<title>{COIN_TITLE}</title>' in coin, '/500/ 標題不符')
check('<link rel="canonical" href="https://sport.meshthings.com/500/">' in coin, '/500/ canonical 不符')
desc = re.search(r'<meta name="description" content="([^"]*)"', coin)
check(desc and all(x in desc.group(1) for x in ('金級證書', '末兩碼', '1/18', '6/30')), '/500/ 搜尋說明不符')
check('G-VZ2E4RJMB7' in coin and 'ca-pub-9747455231872729' in coin, '/500/ 缺少統計或廣告程式')
check('<loc>https://sport.meshthings.com/500/</loc>' in read('sitemap.xml'), 'sitemap 缺少 /500/')
where = re.search(r'(?s)<section class="part" id="where">(.*?)</section>', guide)
check(where and '合作通路名單尚未公布' in where.group(1), '/2027/ 缺少「合作通路名單尚未公布」段落')
diff = re.search(r'(?s)<section class="part" id="diff">(.*?)</section>', guide)
check(diff and 'href="/500/"' in diff.group(1), '/2027/ 的 500 元段落沒有連到 /500/')
for path in PUB.rglob('*.html'):
    check('before-use' not in path.read_text(encoding='utf-8'), f'{path.relative_to(PUB)} 還有 before-use')

# 活動狀態：沒有核准文字或文字不齊就要建置失敗；其他狀態的文字不可流到前端。
raw = json.loads((ROOT / 'data/campaign.json').read_text(encoding='utf-8'))
approved = raw['phases'][raw['phase']]
for label, broken in (
    ('沒有核准文字的狀態', {**raw, 'phase': 'no-such-phase'}),
    ('空白的狀態', {**raw, 'phase': 'x', 'phases': {'x': {}}}),
    ('缺欄位的狀態', {**raw, 'phase': 'x', 'phases': {'x': {k: approved[k] for k in PHASE_FIELDS[1:]}}}),
):
    try:
        resolve_campaign(broken)
        check(False, f'{label}沒有讓建置失敗')
    except SystemExit:
        pass
switched = resolve_campaign({**raw, 'phase': 'x', 'phases': {**raw['phases'], 'x': {**approved, 'nextTitle': '測試標題'}}})
check(switched['nextTitle'] == '測試標題' and 'phases' not in switched, '只改 phase 沒有切換文字')
check('"phases"' not in read('assets/data.js'), '前端資料帶到其他狀態的文字')

# 放大字體：不可擋住使用者的縮放，文字不可被截掉。
css = re.sub(r'(?s)/\*.*?\*/', '', read('assets/sport.css'))
check(css.count('.even body>*{max-height:9999999px}') == 1, 'sport.css 缺少舊版安卓 Chrome 的放大設定')
css = css.replace('.even body>*{max-height:9999999px}', '')
for banned in ('text-size-adjust', 'text-overflow', 'line-clamp', 'max-height'):
    check(banned not in css, f'sport.css 不可使用 {banned}')
check(not re.search(r'font-size:[\d.]+px', css), 'sport.css 的字級要用 rem')
check(min(float(x) for x in re.findall(r'font-size:([\d.]+)rem', css)) >= 1, 'sport.css 有小於 1rem 的字級')
for path in PUB.rglob('index.html'):
    text = path.read_text(encoding='utf-8')
    check('user-scalable' not in text and 'maximum-scale' not in text, f'{path.relative_to(PUB)} 擋住了縮放')
    if path.parent.name != 'lejiakang':
        check('id="fit"' in text and 'name="text-scale" content="scale"' in text, f'{path.relative_to(PUB)} 缺少放大字體的設定')
        check('if(!/Android/.test(navigator.userAgent))return;' in text and 'if(!(z>1.02))z=1' in text, f'{path.relative_to(PUB)} 只能在安卓、且使用者已放大時改 html 字級')
# 流量統計用連結文字當參數，改了文字就接不上原本的數據。
links = re.findall(r'<a data-recommendation-link href="[^"]*">(.*?)</a>', home)
picks = json.loads((ROOT / 'data/recommendations.json').read_text(encoding='utf-8'))['items']
check(sorted(visible(x) for x in links) == sorted(f'{x["linkLabel"]} →' for x in picks), '推薦連結的文字和流量統計用的名稱不一致')
for p in products:
    texts = re.findall(r'<a href="https://500\.gov\.tw/registrant/intro[^"]*"[^>]*>(.*?)</a>', read(f'product/{p}/index.html'))
    check(len(texts) == len(stores) and set(texts) == {'運動部官方清單 ↗'}, f'product/{p} 的官方清單連結文字不一致')
# 頁內跳轉不可算成點通路。
check("if(href.startsWith('#'))return;" in read('assets/analytics.js'), '頁內跳轉會誤送 store_click')

data = json.loads(read('assets/data.js')[len('window.SPORT_DATA='):-1])
check(data.get('campaign') == CAMPAIGN, '掃碼結果使用的活動文字和 campaign.json 不一致')

# 沒有年份的舊說法：1/1 之後會誤導，任何頁面都不應再出現。
STALE = ['加碼券 12/31', '加碼券須於', '完整官方清單', '將於 115 年 12 月 31 日前', '運動幣發放時間與適用範圍將', '領用完畢', '許可資格的外籍', '用 2026 加碼券前', '要一次折抵完', '在使用期限內', '2026/12/25', '不能兌換', '不能換', '全聯兌換清單｜', '{verifiedAt}', '{rewardSummary}']
for path in list(PUB.rglob('*.html')) + list((PUB / 'assets').glob('*.js')):
    text = path.read_text(encoding='utf-8')
    for phrase in STALE:
        check(phrase not in text, f'{path.relative_to(PUB)} 還有舊文字：{phrase}')
    dated = f"截至 {CAMPAIGN['verifiedAt']}，"
    for m in re.finditer(r'[^。；"<>]*尚未公布', text):
        check(dated in m.group(0), f'{path.relative_to(PUB)} 的「尚未公布」沒有查證日期：{m.group(0)[-40:]}')
    if path.suffix == '.html' and path.parent.name not in ('lejiakang', 'data-status'):
        check(text.count('name="twitter:title"') == 1, f'{path.relative_to(PUB)} 缺少 Twitter 分享文字')

if errors:
    raise SystemExit('SITE TEXT QA FAILED:\n- ' + '\n- '.join(errors))
print(f'SITE TEXT QA PASSED {len(stores)} stores, {len(products)} products, {len(shown)} FAQs')
