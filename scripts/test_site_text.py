"""檢查建置後的文字：期限、清單年份、2027 頁與常見問題結構化資料。"""
import html, json, pathlib, re
from site_text import load_campaign, load_guide

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'
CAMPAIGN = load_campaign()
GUIDE = load_guide()
DEADLINE = CAMPAIGN['couponDeadline']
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
for phrase in (CAMPAIGN['nextTitle'], CAMPAIGN['nextSummary'], CAMPAIGN['nextLinkLabel'], DEADLINE, CAMPAIGN['couponReminder']):
    check(phrase in home_text, f'首頁缺少：{phrase}')
check('萬家福／樂家康的 2026 年可兌換清單' in home_text, '首頁通路合併文字沒有套用')
check(f'href="{CAMPAIGN["nextPath"]}"' in home, '首頁沒有 2027 頁連結')

HOME_TITLE = '揮汗有禮可以換什麼？2026 兌換清單：7-11、全家、萊爾富、全聯｜2027 運動幣 1/18 開跑'
for tag in (f'<title>{HOME_TITLE}</title>', f'property="og:title" content="{HOME_TITLE}"', f'name="twitter:title" content="{HOME_TITLE}"'):
    check(tag in home, f'首頁標題不符：{tag}')
for m in re.finditer(r'可領 50 元運動幣', home):
    check(home.startswith('，每季限量，發完為止', m.end()), '首頁有 50 元運動幣沒有註明每季限量')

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
    check(DEADLINE in text, f'{rel} 缺少加碼券期限')
    check(CAMPAIGN['couponReminder'] in text, f'{rel} 缺少加碼券使用提醒')
    check(CAMPAIGN['nextListStatus'] in text, f'{rel} 缺少 2027 清單狀態')
for s in stores:
    title = re.search(r'<title>(.*?)</title>', read(f'{s}/index.html')).group(1)
    check(CAMPAIGN['listLabel'] in title, f'{s} 標題沒有標明清單年份')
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

data = json.loads(read('assets/data.js')[len('window.SPORT_DATA='):-1])
check(data.get('campaign') == CAMPAIGN, '掃碼結果使用的活動文字和 campaign.json 不一致')

# 沒有年份的舊說法：1/1 之後會誤導，任何頁面都不應再出現。
STALE = ['加碼券 12/31', '加碼券須於', '完整官方清單', '將於 115 年 12 月 31 日前', '運動幣發放時間與適用範圍將', '領用完畢', '許可資格的外籍', '全聯兌換清單｜', '{verifiedAt}', '{rewardSummary}']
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
