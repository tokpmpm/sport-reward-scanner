import datetime, json, html, pathlib, unicodedata
from collections import OrderedDict
from site_text import load_campaign, load_guide

ROOT=pathlib.Path(__file__).resolve().parents[1]
PUB=ROOT/'public'
NEWYEAR=(ROOT/'scripts/newyear.html').read_text(encoding='utf-8').strip()
PRODUCT_NEWYEAR=NEWYEAR.replace('nycard on-ink','nycard on-ink in-product')
(PUB/'assets').mkdir(parents=True, exist_ok=True)
(PUB/'scan').mkdir(parents=True, exist_ok=True)
(PUB/'lookup').mkdir(parents=True, exist_ok=True)

CAT=json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8'))
MANIFEST=json.loads((ROOT/'data/official-catalog.json').read_text(encoding='utf-8'))
MANUAL=json.loads((ROOT/'data/manual-lookups.json').read_text(encoding='utf-8'))
BARCODES=json.loads((ROOT/'data/barcodes.json').read_text(encoding='utf-8'))
OFFICIAL={key:json.loads((ROOT/rel).read_text(encoding='utf-8')) for key,rel in MANIFEST['stores'].items()}
CAMPAIGN=load_campaign()
LIST_LABEL=CAMPAIGN['listLabel']
def sentence(text): return text+'。' if text else ''
# 搜尋說明會被截短，「已截止」放最前面，2027 清單狀態放最後。
CLOSED_LINE=sentence(CAMPAIGN['couponClosed'])
NEXT_LINE=sentence(CAMPAIGN['nextListStatus'])
BASE='https://sport.meshthings.com'
GOV='https://500.gov.tw/registrant/'
ALLOWANCE={x['store']:x for x in json.loads((ROOT/'data/recommendations.json').read_text(encoding='utf-8'))['allowances']}
# 萬家福、樂家康共用同一份官方清單，畫面上合併成一個通路。
if OFFICIAL['wanjiafu']['categories']!=OFFICIAL['lejiakang']['categories']: raise SystemExit('萬家福與樂家康的清單不同，不能合併顯示')
SHOWN={k:dict(v) for k,v in CAT['stores'].items() if k!='lejiakang'}
SHOWN['wanjiafu']['name']='萬家福／樂家康'
# 7-ELEVEN 分類較多，畫面上分成六組；分類編號（cat-N）維持官方順序。其他通路照官方順序列出。
SEVEN_GROUPS=[
    ('咖啡',['拿鐵','美式','濃萃拿鐵','濃萃美式','特選拿鐵','特選美式','厚乳拿鐵','精品咖啡','無糖咖啡']),
    ('茶',['現萃茶/不可思議茶bar(純茶)','無糖茶','無糖綠茶']),
    ('乳品、豆漿',['鮮乳','豆米漿','優酪乳','發酵乳']),
    ('水、飲料',['礦泉水/氣泡水','運動飲料','果菜汁']),
    ('蛋、雞胸、熟食',['茶葉蛋/黃金滷蛋/水煮蛋','冷藏熟食蛋','雞胸肉','輕食便當','沙拉']),
    ('水果、蔬菜',['香蕉','切片水果','現蒸烤地瓜/馬鈴薯','蒸玉米','蔬食']),
]


def e(value): return html.escape(str(value),quote=True)
def nfkc(value): return unicodedata.normalize('NFKC',str(value or '')).lower()
def uniq(values): return list(OrderedDict((x,None) for x in values).keys())

def head(title,desc,path='/',extra='',robots='index,follow,max-image-preview:large'):
    canonical=BASE.rstrip('/')+(path if path.startswith('/') else '/'+path)
    if not canonical.endswith('/') and '.' not in canonical.rsplit('/',1)[-1]: canonical+='/'
    return f'''<!doctype html><html lang="zh-Hant"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="text-scale" content="scale"><meta name="theme-color" content="#ffffff"><meta name="description" content="{e(desc)}"><meta name="robots" content="{e(robots)}"><link rel="canonical" href="{e(canonical)}"><meta property="og:type" content="website"><meta property="og:locale" content="zh_TW"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><title>{e(title)}</title><link rel="stylesheet" href="/assets/sport.css">{extra}</head><body>'''

def icon(path,size=20):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>'
I_BAR=icon('<path d="M4 5v14M8 5v14M12 5v14M15 5v14M20 5v14"/>',22)
I_NEXT=icon('<path d="m9 5 7 7-7 7"/>',18)
I_BACK=icon('<path d="m15 5-7 7 7 7"/>',18)
I_YES=icon('<path d="m4 12.5 5 5L20 6.5"/>',22)
CRUMB=f'<a class="crumb" href="/">{I_BACK}回到首頁</a>'
YEAR_TAG=f'<span class="year{" now" if CAMPAIGN["listYear"]=="2027" else ""}">{LIST_LABEL}</span>'
SCAN_LINK=f'<a class="scan" href="/scan/">{I_BAR}<span>掃條碼</span></a>'

# 量一行放得下幾個字，決定並排或上下排（.fit-2、.fit-3）。放在 <body> 開頭，畫面出現前就決定好。
# 較舊的安卓 Chrome 遇到系統字級放大時只放大長段落，按鈕和通路卡維持原大小。
# even() 處理這件事：先量出瀏覽器放大長段落的倍率，再改由 html 的字級統一放大（整站用 rem）。
# 短字（#fit，5 個 18px 的字）本來就大於 1 倍，代表瀏覽器已經自行放大全部文字（App 內的 WebView），就不動作，否則會放大兩次。
# 不用 text-size-adjust:100%：安卓 Chrome 113 的長段落設了之後仍會再放大，所以改用 .even 的 max-height 讓它停手。
# 短字要用獨立定位的 #fit，放在內文裡會和其他文字併在一起被放大。
# 量測用的段落放在頁尾，量完一定移除；倍率沒變就不碰樣式，切換 App 回來才不會跳位。
# 瀏覽器剛啟動時，倍率可能在整頁載入後才生效，所以監看頁尾的長段落，它的大小變了就重新量。
FIT='''<span id="fit" aria-hidden="true">一二三四五</span><script>(function(){
var h=document.documentElement,e=document.getElementById("fit"),now=1,w;
function even(){
if(!/Android/.test(navigator.userAgent))return;
var p=document.createElement("p"),r,z=now;
p.style.cssText="font:16px/1.5 sans-serif;visibility:hidden;max-height:none";
p.textContent=Array(301).join("字");
try{document.body.appendChild(p);r=document.createRange();r.setStart(p.firstChild,0);r.setEnd(p.firstChild,5);
z=e.getBoundingClientRect().width/90/now>1.02?1:r.getBoundingClientRect().width/80;if(!(z>1.02))z=1}
catch(x){z=now}finally{p.remove()}
if(Math.abs(z-now)<.02)return;now=z;
h.style.fontSize=z>1?z*100+"%":"";h.classList.toggle("even",z>1)}
function f(){var n=h.clientWidth/(e.getBoundingClientRect().width/5),t=document.getElementById("toc");
h.classList.toggle("fit-1",n>=9);h.classList.toggle("fit-2",n>=19);h.classList.toggle("fit-3",n>=44);if(t&&w!==n>=44){w=n>=44;t.open=w}}
even();f();document.addEventListener("visibilitychange",function(){if(!document.hidden)even()});
addEventListener("resize",f);document.addEventListener("DOMContentLoaded",function(){f();if(window.ResizeObserver)new ResizeObserver(even).observe(document.querySelector(".foot"))});
if(window.ResizeObserver)new ResizeObserver(f).observe(e)})()</script>'''

def header():
    return (FIT+'<a class="skip" href="#main">跳到主要內容</a><header class="bar"><div class="wrap">'
            '<a class="name" href="/">揮汗有禮商品查詢</a><span class="unofficial">非官方工具</span></div></header>')

def campaign_link(css=''):
    cls=f' class="{css}"' if css else ''
    return f'<a{cls} href="{CAMPAIGN["nextPath"]}">{e(CAMPAIGN["nextLinkLabel"])}</a>'

def home_hero():
    """首頁第一眼：2027 開跑和三個入口。日期直接寫出來，過了那天也不會變成錯的。"""
    head_text,sep,day=CAMPAIGN['nextTitle'].partition(' 1/')
    title=f'<span class="nb">{e(head_text)}</span> <br><span class="nb">1/{e(day)}</span>' if sep else e(head_text)
    doors=[(CAMPAIGN['nextPath'],'2027 怎麼參加',''),('/500/','抽中 500 元運動幣？','1/18 上午 10 點起領'),(CAMPAIGN['nextPath']+'#where','2027 哪裡可以換？','官方還沒公布')]
    links=''.join(f'<a class="entry{" main" if i==0 else ""}" href="{h}"><span><b>{e(t)}</b>{f"<small>{e(s)}</small>" if s else ""}</span>{I_NEXT}</a>' for i,(h,t,s) in enumerate(doors))
    return (f'<div class="hero high"><div class="wrap"><h1>{title}</h1><p class="lead">每週完成一項指定運動任務並上傳紀錄，<span class="nb">通過審查可領 50 元運動幣</span><span class="nb">（每季限量 200 萬份，發完為止）</span></p>'
            f'<div class="entries">{links}</div></div></div>')

def list_notice():
    closed,archive,status=CAMPAIGN['couponClosed'],CAMPAIGN['archiveNote'],CAMPAIGN['nextListStatus']
    lines=(f'<p><b>{e(closed)}。</b></p>' if closed else '')+(f'<p>{e(archive)}。{e(sentence(status))}</p>' if archive else '')
    if not lines: return ''
    return ('<aside class="expire" role="note" aria-label="2026 加碼券已截止"><div class="wrap">'
            f'<div>{lines}</div>{campaign_link()}</div></aside>')

def footer():
    links=''.join([
        f'<a href="{CAMPAIGN["nextPath"]}">2027 怎麼參加</a>',
        f'<a href="{GOV}" target="_blank" rel="noreferrer">運動部官方活動頁 ↗</a>',
        *[f'<a href="/{m["slug"]}/">{e(m["name"])}</a>' for m in SHOWN.values()],
    ])
    return f'''<footer class="foot"><div class="wrap"><strong>本站不是運動部官方網站。</strong><br>兌換資料依「揮汗有禮」活動公開資訊整理，{LIST_LABEL}最後整理：{CAT['updatedAt']}。清單僅供參考，活動規則與商品以官方公告為準。<nav aria-label="頁尾">{links}</nav></div></footer>'''

def jsonld(obj): return '<script type="application/ld+json">'+json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+'</script>'
def layout(title,desc,path,body,schema=None,scripts='',robots='index,follow,max-image-preview:large',foot=None):
    extra=jsonld(schema) if schema else ''
    return head(title,desc,path,extra,robots)+header()+body+(foot or footer())+scripts+'</body></html>'


def all_fixed_groups(store):
    return [('cat',i,c) for i,c in enumerate(store.get('categories',[]),1)]+[('bonus',i,c) for i,c in enumerate(store.get('bonusCategories',[]),1)]

def category_lookup(store,name):
    return [(prefix,idx,c) for prefix,idx,c in all_fixed_groups(store) if c['name']==name]

def item_matches(item,rule):
    text=nfkc(item); include=rule.get('includeAny',[]); exclude=rule.get('excludeAny',[])
    if include and not any(nfkc(x) in text for x in include): return False
    if exclude and any(nfkc(x) in text for x in exclude): return False
    return True

def resolve_manual_for_store(store_key,lookup):
    rules=lookup.get('stores',{}).get(store_key,[])
    if not rules: return {'status':'unknown','items':[],'examples':[],'categories':[],'rawCount':0,'uniqueCount':0}
    store=OFFICIAL[store_key]; errors=[]
    if store['mode']=='category_rules':
        cats=[]
        for rule in rules:
            target=rule.get('category'); matches=[c for c in store['categories'] if c['name']==target]
            if not matches: errors.append(f"{lookup['id']} / {store_key}: missing category {target}")
            cats.extend(matches)
        if errors: raise SystemExit('MANUAL LOOKUP QA FAILED:\n- '+'\n- '.join(errors))
        names=uniq([c['name'] for c in cats])
        return {'status':'category','items':names,'examples':[c.get('examples','') for c in cats],'categories':names,'rawCount':len(cats),'uniqueCount':len(names)}
    rows=[]; source_categories=[]
    for rule in rules:
        groups=all_fixed_groups(store) if rule.get('allCategories') else category_lookup(store,rule.get('category'))
        if not groups:
            errors.append(f"{lookup['id']} / {store_key}: missing category {rule.get('category')}"); continue
        for prefix,idx,cat in groups:
            selected=[item for item in cat.get('items',[]) if item_matches(item,rule)]
            if selected: source_categories.append(cat['name']); rows.extend(selected)
    if errors: raise SystemExit('MANUAL LOOKUP QA FAILED:\n- '+'\n- '.join(errors))
    unique=uniq(rows)
    return {'status':'exact' if rows else 'unknown','items':unique,'examples':[],'categories':uniq(source_categories),'rawCount':len(rows),'uniqueCount':len(unique)}

def resolve_manual(lookup): return {k:resolve_manual_for_store(k,lookup) for k in CAT['stores']}


def local_qa():
    errors=[]; qa={}
    seven=OFFICIAL['seven']; seven_rows=sum(len(c.get('items',[])) for c in seven['categories'])
    for c in seven['categories']:
        if len(c.get('items',[]))!=c['officialCount']: errors.append(f"7-ELEVEN {c['name']} count {len(c.get('items',[]))}/{c['officialCount']}")
    if seven_rows!=seven['officialTotal']: errors.append(f"7-ELEVEN total {seven_rows}/{seven['officialTotal']}")
    qa['seven']={'official':seven['officialTotal'],'stored':seven_rows,'unit':'官方列數','detail':'含官方重複列示'}

    family=OFFICIAL['family']; family_rows=sum(len(c.get('items',[])) for c in family['categories']); family_unique=len({x for c in family['categories'] for x in c.get('items',[])})
    for c in family['categories']:
        if len(c.get('items',[]))!=c['officialCount']: errors.append(f"全家 {c['name']} count {len(c.get('items',[]))}/{c['officialCount']}")
    if family_unique!=family['officialTotal']: errors.append(f"全家 unique {family_unique}/{family['officialTotal']}")
    qa['family']={'official':family['officialTotal'],'stored':family_unique,'unit':'不重複品項','detail':f'分類展開共 {family_rows} 列'}

    hi=OFFICIAL['hilife']; hi_rows=sum(len(c.get('items',[])) for c in hi['categories']); hi_bonus=sum(len(c.get('items',[])) for c in hi.get('bonusCategories',[]))
    for c in hi['categories']+hi.get('bonusCategories',[]):
        if len(c.get('items',[]))!=c['officialCount']: errors.append(f"萊爾富 {c['name']} count {len(c.get('items',[]))}/{c['officialCount']}")
    if hi_rows!=hi['officialTotal']: errors.append(f"萊爾富 main {hi_rows}/{hi['officialTotal']}")
    if hi_bonus!=hi['bonusTotal']: errors.append(f"萊爾富 bonus {hi_bonus}/{hi['bonusTotal']}")
    qa['hilife']={'official':f"{hi['officialTotal']} + {hi['bonusTotal']}",'stored':f"{hi_rows} + {hi_bonus}",'unit':'品項','detail':'一般與加碼分開'}

    for key in ('pxmart','wanjiafu','lejiakang'):
        st=OFFICIAL[key]; stored=len(st['categories'])
        if stored!=st['officialCategoryCount']: errors.append(f"{st['name']} categories {stored}/{st['officialCategoryCount']}")
        qa[key]={'official':st['officialCategoryCount'],'stored':stored,'unit':'官方類別','detail':'官方採類別制'}

    manual_report={}
    for lookup in MANUAL['lookups']:
        resolved=resolve_manual(lookup); eligible=[k for k,r in resolved.items() if r['status'] in ('exact','category')]
        if not eligible: errors.append(f"manual lookup {lookup['id']} resolves to zero stores")
        manual_report[lookup['id']]={'name':lookup['name'],'eligibleStores':eligible,'stores':{k:{'status':r['status'],'rawCount':r['rawCount'],'uniqueCount':r['uniqueCount'],'categories':r['categories']} for k,r in resolved.items()}}
    if errors: raise SystemExit('LOCAL DATA QA FAILED:\n- '+'\n- '.join(errors))
    return qa,manual_report

def gtin_ok(code):
    code=str(code)
    if len(code) not in (8,12,13,14) or not code.isdigit(): return False
    digits=[int(x) for x in code]; total=0
    for i,d in enumerate(reversed(digits[:-1])): total += d*(3 if i%2==0 else 1)
    return (10-total%10)%10==digits[-1]

def barcode_qa():
    items=BARCODES.get('items',[]); codes=[x.get('barcode','') for x in items]
    errors=[]
    if BARCODES.get('count')!=len(items): errors.append(f"barcode count field {BARCODES.get('count')}/{len(items)}")
    if len(items)!=133: errors.append(f"expected 133 barcodes, got {len(items)}")
    if len(set(codes))!=len(codes): errors.append('duplicate barcodes')
    bad=[c for c in codes if not gtin_ok(c)]
    if bad: errors.append('invalid GTIN: '+', '.join(bad))
    if errors: raise SystemExit('BARCODE QA FAILED:\n- '+'\n- '.join(errors))
    return {'count':len(items),'ean8':sum(len(c)==8 for c in codes),'ean12':sum(len(c)==12 for c in codes),'ean13':sum(len(c)==13 for c in codes)}

QA,MANUAL_QA=local_qa(); BARCODE_QA=barcode_qa()
(PUB/'assets/data.js').write_text('window.SPORT_DATA='+json.dumps({**CAT,'campaign':CAMPAIGN},ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
(PUB/'assets/official-data.js').write_text('window.SPORT_OFFICIAL='+json.dumps(OFFICIAL,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
(PUB/'assets/manual-data.js').write_text('window.SPORT_MANUAL='+json.dumps(MANUAL,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
(PUB/'assets/barcodes.js').write_text('window.SPORT_BARCODES='+json.dumps(BARCODES,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')

lookup_by_id={x['id']:x for x in MANUAL['lookups']}
group_html=[]
for group in MANUAL['groups']:
    links=''.join(f'<a class="chip" href="/product/{e(i)}/">{e(lookup_by_id[i]["name"])}</a>' for i in group['items'])
    group_html.append(f'<div><h3>{e(group["label"])}</h3><div class="chips">{links}</div></div>')
MANUAL_LINKS=f'<div class="sec-h"><h2>沒有條碼／不好掃，直接找</h2><p>現做、散裝、現調商品</p></div><div class="kinds">{"".join(group_html)}</div>'

def store_facts(key):
    """通路頁和通路卡共用同一組數字，避免兩邊不一致。"""
    store=OFFICIAL[key]
    if store['mode']=='category_rules':
        return {'count':f"{store['officialCategoryCount']} 個類別",'summary':f"2026 年官方開放 {store['officialCategoryCount']} 個商品類別。"}
    listed=sum(len(uniq(c['items'])) for c in store['categories'])
    names=len({x for c in store['categories'] for x in c['items']})
    if key=='family':
        return {'count':f"{store['officialTotal']} 個品項",'summary':f"2026 年官方列出 {store['officialTotal']} 個不重複品項，依分類整理如下。有些品項同時列在不同分類，所以各分類合計是 {listed} 項。"}
    merged=f'同分類的同名商品在畫面上只顯示一次，合併後是 {names} 個品項。'
    if key=='hilife':
        return {'count':f"{store['officialTotal']} + {store['bonusTotal']} 項官方列示",'summary':f"2026 年 60 元加碼券官方列示 {store['officialTotal']} 項，另有商品券超值加碼 {store['bonusTotal']} 項。{merged}"}
    return {'count':f"{store['officialTotal']} 項官方列示",'summary':f"2026 年官方清單共 {store['officialTotal']} 項列示；{merged}"}
FACTS={k:store_facts(k) for k in SHOWN}

def store_grid(skip=None,order=None,amounts=True):
    cards=''
    for k in order or SHOWN:
        if k==skip: continue
        m=SHOWN[k]; allow=ALLOWANCE[m['name']]
        amount=f'<span title="{e(allow["note"])}">2026 年可折 {allow["amount"]} 元（已截止）</span>' if amounts else ''
        cards+=f'<a class="store" href="/{m["slug"]}/"><b>{e(m["name"])}{I_NEXT}</b><span>{e(FACTS[k]["count"])}</span>{amount}</a>'
    return f'<div class="stores{"" if skip else " five"}">{cards}</div>'
# 首頁照瀏覽量排序。
HOME_ORDER=('hilife','seven','pxmart','family','wanjiafu')

SEO_LINKS=[('/2027/','2027 揮汗有禮怎麼參加？'),('/7-eleven/','2026 揮汗有禮 7-11 可換什麼？'),('/familymart/','2026 揮汗有禮全家可換什麼？'),('/hilife/','2026 揮汗有禮萊爾富兌換商品'),('/product/tea-egg/','2026 揮汗有禮茶葉蛋可以換嗎？')]
seo_links=''.join(f'<a href="{h}">{t}{I_NEXT}</a>' for h,t in SEO_LINKS)
HOME_FAQS=[
    ('2026 加碼券什麼時候到期？','使用期限到 2026/12/31 24:00，現在已經過期。當時逾期失效，不補發、不展延，也不能折換現金或更換其他商品。'),
    ('2026 加碼券當時可以分次或轉讓嗎？','不行。每張限本人使用，而且是一次抵用完畢，不能分次折抵，也不能轉讓他人。'),
    ('現在還能領 2026 加碼券嗎？','不行。2026 加碼券共 300 萬份，當時已全數發放完畢。2027 揮汗有禮 1/18 開跑，'+CAMPAIGN['rewardSummary']+'。'),
    ('2026 延續活動的 500 元運動幣怎麼領？','12/22 已抽出，中籤者 2027/1/18 上午 10 點起領取，6/30 前要完成領用，逾期失效。中籤結果和領用方式請到運動部活動官網查詢。'),
    ('2026 年的清單，2027 年還能用嗎？',f'截至 {CAMPAIGN["verifiedAt"]}，官方尚未公布，請先不要當成 2027 年清單。'),
    ('揮汗有禮可以換什麼？','2026 年各通路品項不同，可直接搜尋商品名稱或查看各通路的 2026 年清單。'+NEXT_LINE+'2027 年能換什麼以官方公告為準。'),
    ('家樂福當時可以用 2026 揮汗有禮加碼券嗎？','不行。2026 年官方公告的合作通路只有 7-ELEVEN、全家、萊爾富、全聯、萬家福、樂家康，家樂福不在名單內。'+f'截至 {CAMPAIGN["verifiedAt"]}，2027 年的合作通路尚未公布。'),
    ('運動幣和揮汗有禮有什麼不同？','「揮汗有禮」是運動部鼓勵民眾完成運動任務的活動。2026 年的獎勵是當時可在合作通路兌換健康商品的加碼券（部分通路公告稱為「運動幣加碼活動」）；2027 年'+CAMPAIGN['rewardSummary']+'。500 元運動幣則是從 2026 延續活動的金級證書得主中抽籤。本站整理的是 2026 加碼券當時在各通路的可兌換商品。'),
    ('掃條碼找不到怎麼辦？','部分商品條碼仍在補充中。掃不到不代表 2026 清單裡沒有，直接搜尋商品名稱即可。'),
    ('沒有條碼的茶葉蛋、地瓜、咖啡怎麼查？','可使用上方「沒有條碼／不好掃」的快速入口。'),
    ('這是官方網站嗎？','不是。本站是非官方查詢工具，活動規則以運動部官方公告為準。'),
]
FAQ_ANSWERS=CAMPAIGN.get('faqAnswers',{})
if set(FAQ_ANSWERS)-{q for q,_ in HOME_FAQS}: raise SystemExit('faqAnswers 的題目和常見問題對不上')
HOME_FAQS=[(q,FAQ_ANSWERS.get(q,a)) for q,a in HOME_FAQS]
faq_schema={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in HOME_FAQS]}
faq_html=''.join(f'<details{" open" if i==0 else ""}><summary>{e(q)}</summary><p>{e(a)}</p></details>' for i,(q,a) in enumerate(HOME_FAQS))
home_schema={"@context":"https://schema.org","@type":"WebApplication","name":"揮汗有禮商品查詢","url":BASE+'/',"applicationCategory":"UtilitiesApplication","operatingSystem":"Any"}

# app.js 只有在搜尋資料都齊全時才設定 SPORT_SEARCH_READY。沒設定就顯示說明並停用輸入框，避免沒反應，也避免統計程式送出 0 筆。
SEARCH_OFF_TEXT='搜尋暫時無法使用，請直接點上面的通路看清單。'
SEARCH_OFF=f'''<p class="off" data-search-off role="alert" hidden>{SEARCH_OFF_TEXT}</p><noscript><p class="off">{SEARCH_OFF_TEXT}</p></noscript><script>document.addEventListener("DOMContentLoaded",function(){{if(window.SPORT_SEARCH_READY)return;document.querySelector("[data-search-off]").hidden=false;document.querySelector("[data-product-search]").disabled=true}})</script>'''
home=f'''<main id="main">{home_hero()}
<section class="sec shelf first" id="stores"><div class="wrap"><div class="sec-h"><h2>2026 可兌換清單</h2><span class="year">已截止，留作備查</span><p>{e(CAMPAIGN["couponExpired"])}</p></div>{store_grid(order=HOME_ORDER,amounts=False)}
<div id="search"><label class="find-label" for="q">搜尋商品</label><div class="find" role="search"><input id="q" data-product-search type="search" autocomplete="off" placeholder="例如：拿鐵">{SCAN_LINK}<div class="results" data-search-results></div></div>{SEARCH_OFF}<p class="sr" role="status" data-search-status></p></div></div></section>
<section class="sec nycard-home"><div class="wrap">{NEWYEAR}</div></section>
<section class="sec shelf"><div class="wrap">{MANUAL_LINKS}</div></section>
<!--recommendations-->
<section class="sec shelf"><div class="wrap split"><div class="sec-h"><h2>大家可能在找</h2></div><nav class="links" aria-label="大家可能在找">{seo_links}</nav></div></section>
<section class="sec last" id="faq"><div class="wrap split"><div class="sec-h"><h2>常見問題</h2></div><div class="faq">{faq_html}</div></div></section></main>'''
scripts='<script src="/assets/data.js"></script><script src="/assets/official-data.js"></script><script src="/assets/manual-data.js"></script><script src="/assets/search-core.js"></script><script src="/assets/app.js" defer></script>'
(PUB/'index.html').write_text(layout(CAMPAIGN['homeTitle'],f"{CAMPAIGN['nextTitle']}，{CAMPAIGN['rewardSummary']}。{CLOSED_LINE}本站可搜尋 7-11、全家、萊爾富、全聯、萬家福／樂家康的 2026 年兌換清單，留作備查。",'/',home,[home_schema,faq_schema],scripts),encoding='utf-8')

scanner=f'''<main id="main"><div class="hero tight"><div class="wrap">{CRUMB}<h1>對準條碼，嗶一下</h1><p class="lead">可掃常見 8、12、13 碼商品條碼，查詢 2026 年清單。掃不到時也能直接搜尋商品名稱。</p></div></div>
<div class="wrap"><div class="camera-shell"><video muted playsinline></video><div class="camera-frame"><span></span></div><div class="camera-status" data-camera-status role="status">正在啟動相機…</div></div>
<div class="code-form"><label for="code">也可以手動輸入條碼 <span class="note">輸入 8、12 或 13 碼</span></label><form data-manual-form><input id="code" data-manual-input inputmode="numeric" maxlength="13" autocomplete="off" aria-describedby="code-error"><button class="btn">查詢</button></form><p class="error" id="code-error" data-manual-error role="alert"></p></div></div>{list_notice()}
<div class="wrap"><p class="note tail"><strong>掃不到也沒關係</strong><br>部分商品條碼仍在補充中，找不到時可直接改用商品名稱搜尋。</p></div></main>'''
(PUB/'scan/index.html').write_text(layout('揮汗有禮掃條碼查商品｜2026 清單（已截止）',CLOSED_LINE+'用手機相機掃常見商品條碼，查詢揮汗有禮 2026 年六大合作通路的清單。'+NEXT_LINE,'/scan/',scanner,None,'<script src="https://unpkg.com/@zxing/browser@0.2.1"></script><script src="/assets/scanner.js" defer></script>'),encoding='utf-8')

# 失敗說明直接寫在網頁裡，關閉 JavaScript 或檔案載入失敗時都看得到；程式能跑才先改成「正在查詢」。
# 查詢程式不論成功、失敗或沒載入，DOMContentLoaded 時沒有結果標題就算失敗。href="" 會重新開啟同一個網址，保留條碼。
LOOKUP_WAIT='''<script>(function(){var m=document.getElementById("main"),r=document.querySelector("[data-lookup-root]");
m.className="asking";r.innerHTML='<p class="lead">正在查詢商品…</p>';
setTimeout(function(){if(m.className=="asking"){m.className="slow";r.innerHTML='<p class="lead">網路比較慢，還在查詢。可以再等一下，或改用下面的方式。</p>'}},10000);
document.addEventListener("DOMContentLoaded",function(){var ok=r.querySelector("h1");m.className=ok?"found":"";if(!ok)r.innerHTML=""})})()</script>'''
lookup_body=f'''<main id="main"><div class="hero tight"><div class="wrap">{CRUMB}<div class="lookup"><div data-lookup-root></div>{LOOKUP_WAIT}<div class="failed"><h1>查詢沒有完成</h1><p class="lead">可能是網路不穩，商品資料沒有載入。這不代表 2026 清單裡沒有這項商品。</p><noscript><p class="lead">這個瀏覽器關閉了 JavaScript，請先開啟 JavaScript 再重新查詢。</p></noscript></div><p class="retry"><a class="scan" href="">重新查詢</a><a class="btn line" href="/#stores">直接看各通路清單</a></p></div></div></div>{list_notice()}<div class="wrap" data-lookup-detail></div></main>'''
lookup_scripts='<script src="/assets/data.js"></script><script src="/assets/official-data.js"></script><script src="/assets/barcodes.js"></script><script src="/assets/lookup.js" defer></script>'
(PUB/'lookup/index.html').write_text(layout(f'揮汗有禮商品掃碼結果｜{LIST_LABEL}（已截止）非官方查詢',CLOSED_LINE+'掃描商品條碼後顯示 2026 年揮汗有禮六大合作通路的清單。'+NEXT_LINE,'/lookup/',lookup_body,None,lookup_scripts,'noindex,follow'),encoding='utf-8')

def item_list(items):
    lis=[f'<li>{e(x)}</li>' for x in items]
    if len(items)<=10: return f'<ol class="items">{"".join(lis)}</ol>'
    return f'<ol class="items tight">{"".join(lis[:8])}</ol><details class="more"><summary>再看 {len(items)-8} 個品項</summary><ol class="items" start="9">{"".join(lis[8:])}</ol></details>'
def source_line(url): return f'<p class="src">資料來源：<a href="{e(url)}" target="_blank" rel="noreferrer">運動部官方清單 ↗</a></p>'

for item in MANUAL['lookups']:
    resolved=resolve_manual(item); eligible=sum(1 for k in SHOWN if resolved[k]['status'] in ('exact','category')); answers=[]; sections=[]; unknown_sources=''
    for key,meta in SHOWN.items():
        r=resolved[key]; st=r['status']; name=e(meta['name'])
        if st=='unknown':
            answers.append(f'<li><div class="maybe"><span class="ask" aria-hidden="true">?</span><b>{name}</b><em><span class="status-label">尚未確認</span></em></div></li>'); unknown_sources+=f'<li>{name}：<a href="{e(meta["source"])}" target="_blank" rel="noreferrer">運動部官方清單 ↗</a></li>'; continue
        if st=='exact': label=CAMPAIGN['eligibleLabel']; short=f"<br>{r['uniqueCount']} 個品項"; detail=f"2026 年官方清單有 {r['uniqueCount']} 個品項"; examples=''
        else: label=CAMPAIGN['eligibleCategoryLabel']; short=''; detail='2026 年官方開放此類商品'; examples=''.join(f'<p class="note">例如：{e(x)}</p>' for x in r['examples'] if x)
        answers.append(f'<li><a href="#{key}">{I_YES}<b>{name}</b><em><span class="status-label">{e(label)}</span>{short}</em></a></li>')
        sections.append(f'<section class="st" id="{key}"><div class="st-h"><h2>{name}</h2><p>{e(detail)}</p></div>{item_list(r["items"])}{examples}{source_line(meta["source"])}</section>')
    unknown_note='<p class="fine">「尚未確認」是目前沒有足夠資料確認，不代表 2026 清單裡沒有。</p>' if unknown_sources else ''
    if unknown_sources: sections.append(f'<section class="st"><h2>尚未確認的通路</h2><ul class="src-list">{unknown_sources}</ul></section>')
    title=f'揮汗有禮{item["name"]}可以換嗎？2026 清單（已截止），2027 待公布'
    desc=f'{CLOSED_LINE}查詢 2026 揮汗有禮清單裡的「{item["name"]}」品項，依官方清單整理，留作備查。{NEXT_LINE}'
    body=f'''<main id="main">{list_notice()}<div class="hero"><div class="wrap">{CRUMB}<h1>{e(item['name'])}<br>2026 <span class="nb">當時哪裡</span><span class="nb">可以換？</span></h1><p class="lead">查看合作通路 2026 年清單中可確認的兌換品項。<span class="nb">{eligible} 個通路可確認，</span><span class="nb">{LIST_LABEL}整理 {e(CAT['updatedAt'])}。</span></p><ul class="answers">{''.join(answers)}</ul>{unknown_note}</div></div>
<div class="wrap">{PRODUCT_NEWYEAR}{''.join(sections)}<p class="note"><strong>提醒</strong><br>以上是 2026 年清單，2027 年以官方公告為準。</p></div>
<section class="sec shelf gap"><div class="wrap">{MANUAL_LINKS}<p class="more-scan"><a class="btn line" href="/scan/">{I_BAR}掃商品條碼</a></p></div></section></main>'''
    out=PUB/'product'/item['id']/'index.html'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(layout(title,desc,f'/product/{item["id"]}/',body,{"@context":"https://schema.org","@type":"WebPage","name":title,"url":f'{BASE}/product/{item["id"]}/'}),encoding='utf-8')


def render_category(cat,idx,prefix='cat',opened=False):
    items=uniq(cat.get('items',[])); lis=''.join(f'<li>{e(x)}</li>' for x in items)
    return f'<details class="cat" id="{prefix}-{idx}"{" open" if opened else ""}><summary><b>{e(cat["name"])}</b><i>{len(items)} 項</i></summary><ol class="items">{lis}</ol></details>'
def catalog_head(title,text): return f'<div class="sec-h"><h2>{e(title)}</h2><p>{e(text)}</p></div>'
def render_seven(store,summary):
    index={c['name']:(i,c) for i,c in enumerate(store['categories'],1)}
    if sorted(n for _,names in SEVEN_GROUPS for n in names)!=sorted(index): raise SystemExit('7-ELEVEN 分組和官方分類對不上')
    jump=''; groups=''
    for g,(label,names) in enumerate(SEVEN_GROUPS,1):
        jump+=f'<a class="chip" href="#group-{g}">{e(label)}</a>'
        cats=''.join(render_category(index[n][1],index[n][0],opened=g==1 and n==names[0]) for n in names)
        groups+=f'<section class="group"><h3 id="group-{g}">{e(label)}</h3>{cats}</section>'
    return catalog_head('2026 年官方商品清單',summary)+f'<div class="cats"><nav class="jump" aria-label="商品分類">{jump}</nav><div>{NEWYEAR}{groups}</div></div>'
def render_fixed(store,summary):
    bonus=store.get('bonusCategories',[]); out=''
    if bonus:
        cats=''.join(render_category(c,i,'bonus',i==1) for i,c in enumerate(bonus,1))
        title=f"2026 年另外加碼 {store['bonusTotal']} 項"
        out+=f'<section class="group">{catalog_head(title,"商品券超值加碼")}{NEWYEAR}<div class="flat">{cats}</div></section>'
    cats=''.join(render_category(c,i,opened=i==1 and not bonus) for i,c in enumerate(store['categories'],1))
    return out+f'<section class="group">{catalog_head("2026 年官方商品清單",summary)}{"" if bonus else NEWYEAR}<div class="flat">{cats}</div></section>'
def render_rules(store,summary):
    rows=''
    for i,c in enumerate(store['categories'],1):
        examples=f'<small>例如：{e(c["examples"])}</small>' if c.get('examples') else ''
        rows+=f'<article class="cat rule" id="cat-{i}"><b>{e(c["name"])}</b>{examples}</article>'
    return f'<section class="group">{catalog_head("2026 年官方可兌換類別",summary)}{NEWYEAR}<div class="flat rules">{rows}</div></section>'

for key,meta in SHOWN.items():
    store=OFFICIAL[key]; d=PUB/meta['slug']; d.mkdir(parents=True,exist_ok=True); facts=FACTS[key]
    by_category=store['mode']=='category_rules'; unit='個類別' if by_category else '個品項'
    body_catalog=(render_rules if by_category else render_seven if key=='seven' else render_fixed)(store,facts['summary'])
    # 標題保留「揮汗有禮＋店名＋可以換什麼」；7-ELEVEN 用大家搜尋的「7-11」。
    name=' 7-11 ' if key=='seven' else meta['name']
    title=f'揮汗有禮{name}可以換什麼？2026 清單（已截止），2027 待公布'
    desc=f'揮汗有禮 {meta["name"]} {LIST_LABEL}，依官方清單整理的商品／類別，留作備查。'
    if key=='family':
        desc=f"揮汗有禮全家 {LIST_LABEL}共 {store['officialTotal']} 項：Let's Café 美式／拿鐵／厚奶拿鐵、Let's Tea、FMC 無糖茶與天然水、茶葉蛋、地瓜、雞胸肉餐盒等，依官方清單整理。"
    elif key=='pxmart':
        desc=f"揮汗有禮全聯 {LIST_LABEL}共 {store['officialCategoryCount']} 類：鮮乳、豆漿、洗選蛋、無糖優酪乳、希臘優格、燕麥片、成人奶粉、雞精、維他命、堅果等，依官方清單整理並附商品例子。"
    elif key=='hilife':
        desc=f"揮汗有禮萊爾富 {LIST_LABEL}共 {store['officialTotal']} 項，另有加碼 {store['bonusTotal']} 項：咖啡、果昔、鮮乳、豆漿、礦泉水、果蔬汁、雞胸肉、茶葉蛋等，依官方清單整理。"
    desc=CLOSED_LINE+desc+NEXT_LINE
    page=f'''<main id="main">{list_notice()}<div class="hero"><div class="wrap">{CRUMB}<p class="kicker">揮汗有禮可換什麼？</p><h1>{e(meta['name'])}<br>{LIST_LABEL}</h1><p class="lead"><strong>{e(facts['count'])}</strong>，2026 年可折 {ALLOWANCE[meta['name']]['amount']} 元（已截止）</p>
<label class="find-label" for="f">在這份清單裡找</label><div class="find" role="search"><input id="f" data-list-filter data-unit="{unit}" type="search" autocomplete="off" placeholder="例如：{'鮮乳' if by_category else '拿鐵'}">{SCAN_LINK}</div><p class="count-line" data-filter-count role="status"></p></div></div>
<div class="wrap list">{body_catalog}{source_line(store['source'])}</div>
<section class="sec shelf gap"><div class="wrap"><div class="sec-h"><h2>看其他通路</h2>{YEAR_TAG}</div>{store_grid(key)}</div></section></main>'''
    (d/'index.html').write_text(layout(title,desc,f'/{meta["slug"]}/',page,{"@context":"https://schema.org","@type":"WebPage","name":title,"url":f'{BASE}/{meta["slug"]}/'},'<script src="/assets/search-core.js"></script><script src="/assets/store.js" defer></script>'),encoding='utf-8')

# 2027 活動說明頁：數字、門檻與日期都以運動部 2026-12-22 新聞稿與官方簡報為準。
def paragraphs(items): return ''.join(f'<p>{e(x)}</p>' for x in items)
def dots(items): return '<ul class="dots">'+''.join(f'<li>{e(x)}</li>' for x in items)+'</ul>'
def view_tasks(s):
    body=''
    for name,*cells in s['rows']:
        value=dict(c.split('：',1) for c in cells); out=''
        for who in ('一般','65 歲以上'):
            num,unit=value[who].split(' ',1); low=' low' if value[who]!=value['一般'] else ''
            out+=f'<div class="each{low}"><span>{who}</span><strong>{e(num)}</strong> {e(unit)}</div>'
        body+=f'<li><b>{e(name)}</b>{out}</li>'
    return paragraphs(s['notes'])+f'<ul class="tasks">{body}</ul>'
def view_coin(s):
    limit=next(x for x in s['notes'] if x.startswith('每季限量'))
    return f'<div class="coin"><strong>50<small> 元</small></strong><span>{e(limit)}</span></div>'+paragraphs([x for x in s['notes'] if x!=limit])+f'<p class="cta"><a href="/#search">查 {LIST_LABEL}</a></p>'
def view_seasons(s):
    def day(text,include=0):
        m,d=map(int,text.split('/')); return ((datetime.date(2027,m,d)-datetime.date(2027,1,1)).days+include)/3.65
    out=''
    for name,span,until in s['rows']:
        first,last=span.split('–'); verb,limit=until.split(' '); a,b,c=day(first),day(last,1),day(limit,1)
        out+=(f'<div class="season"><dl><dt>{e(name)}</dt><dd>做任務 <b>{e(span)}</b></dd><dd>運動幣{e(verb)} <b>{e(limit)}</b></dd></dl><div class="track" aria-hidden="true">'
              f'<i class="do" style="left:{a:.2f}%;width:{b-a:.2f}%"></i><i class="use" style="left:{b:.2f}%;width:{c-b:.2f}%"></i></div></div>')
    axis=''.join(f'<span>{m} 月</span>' for m in (1,4,7,10))
    return paragraphs(s['notes'])+f'<div class="seasons"><div class="legend" aria-hidden="true"><span><i></i>做任務</span><span><i class="u"></i>季末後還能用</span></div>{out}<div class="axis" aria-hidden="true">{axis}</div></div>'
def view_certs(s):
    lis=''
    for name,_,weeks in s['rows']:
        n=int(weeks.split(' ')[0]); lis+=f'<li><b>{e(name)}　{e(weeks)}</b><div class="weeks" aria-hidden="true">{"<i class=on></i>"*n}{"<i></i>"*(12-n)}</div></li>'
    return f'<p>{e(s["rows"][0][1])}：</p><ul class="certs">{lis}</ul>'+dots(s['notes'])
def view_versus(s):
    return '<dl class="versus">'+''.join('<div><dt>{}</dt><dd>{}</dd></div>'.format(*map(e,x.split('：',1))) for x in s['notes'])+'</dl><p class="cta"><a href="/500/">500 元運動幣怎麼領、怎麼用？</a></p>'
def view_todo(s):
    return f'<p>{e(s["notes"][0])}</p><ul class="todo">'+''.join(f'<li>{e(x)}</li>' for x in s['notes'][1:])+'</ul>'
VIEWS={'text':lambda s:paragraphs(s['notes']),'dots':lambda s:dots(s['notes']),'tasks':view_tasks,'coin':view_coin,'seasons':view_seasons,'certs':view_certs,'versus':view_versus,'todo':view_todo}
GUIDE=load_guide()
guide_toc=''.join(f'<a href="#{s["id"]}">{e(s["title"])}</a>' for s in GUIDE['sections'])+'<a href="#docs">運動部原始文件</a>'
guide_html=''.join(f'<section class="part" id="{s["id"]}"><h2>{e(s["title"])}</h2>{VIEWS[s["view"]](s)}</section>' for s in GUIDE['sections'])
guide_sources=''.join(f'<a href="{e(x["url"])}" target="_blank" rel="noreferrer">{e(x["label"])} ↗</a>' for x in GUIDE['sources'])
guide=f'''<main id="main" class="y27"><div class="hero on-ink"><div class="wrap">{CRUMB}<h1>2027 <span class="nb">揮汗有禮</span><span class="nb">怎麼參加？</span></h1><p class="sub">{e(GUIDE['lead'])}</p><p class="meta">非官方整理｜更新日期 {e(CAMPAIGN['siteUpdatedAt'])}</p><a class="to-docs" href="#docs">看運動部原始文件</a></div></div>
<div class="wrap split guide"><details class="toc" id="toc"><summary>本頁內容</summary><nav aria-label="本頁內容">{guide_toc}</nav></details><div>{guide_html}
<section class="part docs" id="docs"><h2>運動部原始文件</h2>{guide_sources}<p class="note tail"><strong>非官方整理</strong><br>本頁依運動部 2026-12-22 公布的新聞稿與官方簡報整理，活動規則以運動部最新公告為準。</p></section></div></div></main>'''
guide_url=BASE+CAMPAIGN['nextPath']
guide_dir=PUB/'2027'; guide_dir.mkdir(parents=True,exist_ok=True)
(guide_dir/'index.html').write_text(layout(GUIDE['title'],GUIDE['description'],CAMPAIGN['nextPath'],guide,{"@context":"https://schema.org","@type":"WebPage","name":GUIDE['title'],"url":guide_url,"dateModified":CAMPAIGN['siteUpdatedAt']}),encoding='utf-8')

# 500 元運動幣頁：內容照運動部 2026-12-22 新聞稿與活動官網。官方沒公布的逐項列出。
# 頁尾不列 2026 通路，避免被看成 500 元幣可用的店家。
COIN_TITLE='揮汗有禮 500 元運動幣怎麼領、怎麼用？2027/1/18 起領取'
COIN_DESC=f'2026 延續活動拿到金級證書，且身分證末兩碼中籤的人，2027/1/18 上午 10 點起到活動官網領 500 元運動幣，6/30 前完成領用。截至 {CAMPAIGN["verifiedAt"]}，合作店家名單尚未公布。非官方整理。'
ids=''.join(f'<li>{n}</li>' for n in ('07','09','13','29','41','47','55','75','80'))
unknown=''.join(f'<li>{x}</li>' for x in ('能不能分次','能不能找零','能不能和 50 元幣一起用','6/30 前只要領到，還是也要花完'))
coin=f'''<main id="main" class="y27"><div class="hero on-ink"><div class="wrap">{CRUMB}<h1><span class="nb">500 元運動幣</span><br><span class="nb">怎麼領、</span><span class="nb">怎麼用？</span></h1></div></div>
<div class="wrap facts">
<section class="part"><h2>誰有</h2><p>2026 延續活動拿到金級證書，<span class="nb">而且身分證末兩碼是：</span></p><ul class="ids">{ids}</ul></section>
<section class="part"><h2>什麼時候領</h2><dl class="when"><div><dt>開始</dt><dd><b><span class="nb">2027/1/18（一）</span><span class="nb">上午 10 點起</span></b>到活動官網登入領取</dd></div><div class="due"><dt>期限</dt><dd><b><span class="nb">6/30 前</span><span class="nb">完成領用</span></b>逾期失效</dd></div></dl><a class="btn" href="{GOV}" target="_blank" rel="noreferrer">到活動官網 ↗</a></section>
<section class="part"><h2>用在哪裡</h2><p>官網只寫「合作店家」，<span class="nb">還沒公告店家名單。</span></p><div class="open"><h3>這些也還沒公布</h3><ul>{unknown}</ul></div></section>
<section class="part"><h2>和 50 元幣不同</h2><dl class="versus"><div><dt>500 元運動幣</dt><dd>2026 延續活動抽籤，抽中才有</dd></div><div><dt>50 元運動幣</dt><dd>2027 年每週做任務領的，<span class="nb">不用抽籤，每季限量</span></dd></div></dl><a class="btn line" href="{CAMPAIGN["nextPath"]}">2027 怎麼參加</a></section>
</div></main>'''
coin_foot=f'''<footer class="foot"><div class="wrap"><strong>本站不是運動部官方網站。</strong><br>資料來自運動部 2026/12/22 新聞稿和活動官網，{CAMPAIGN["verifiedAt"]} 查看。<nav aria-label="頁尾"><a href="{GOV}" target="_blank" rel="noreferrer">運動部官方活動頁 ↗</a></nav></div></footer>'''
(PUB/'500').mkdir(parents=True,exist_ok=True)
(PUB/'500/index.html').write_text(layout(COIN_TITLE,COIN_DESC,'/500/',coin,{"@context":"https://schema.org","@type":"WebPage","name":COIN_TITLE,"url":f'{BASE}/500/',"dateModified":CAMPAIGN['siteUpdatedAt']},foot=coin_foot),encoding='utf-8')

# Internal QA page: kept for maintenance, but hidden from navigation/search engines.
qa_names={'seven':'7-ELEVEN','family':'全家','hilife':'萊爾富','pxmart':'全聯','wanjiafu':'萬家福','lejiakang':'樂家康'}
qa_rows=[]
for key in ('seven','family','hilife','pxmart','wanjiafu','lejiakang'):
    r=QA[key]; qa_rows.append(f'<tr><th>{e(qa_names[key])}</th><td>{e(r["official"])} {e(r["unit"])}</td><td>{e(r["stored"])} {e(r["unit"])}</td><td>{e(r["detail"])}</td><td>PASS</td></tr>')
status=f'''<main id="main"><div class="wrap list">{CRUMB}<h1>內部資料驗證</h1><p>通路資料結構 6/6，已驗證條碼 {BARCODE_QA['count']}</p><div class="qa-scroll"><table class="tbl"><thead><tr><th>通路</th><th>官方宣告</th><th>本站保存</th><th>說明</th><th>結果</th></tr></thead><tbody>{''.join(qa_rows)}</tbody></table></div></div></main>'''
status_dir=PUB/'data-status'; status_dir.mkdir(parents=True,exist_ok=True); (status_dir/'index.html').write_text(layout('內部資料驗證','內部維護用資料驗證頁。','/data-status/',status,None,'','noindex,nofollow'),encoding='utf-8')

report={'updatedAt':CAT['updatedAt'],'stores':QA,'manualLookups':MANUAL_QA,'manualLookupCount':len(MANUAL['lookups']),'barcodes':BARCODE_QA}
(PUB/'qa-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
urls=['/',CAMPAIGN['nextPath'],'/500/','/scan/']+[f'/{s["slug"]}/' for s in SHOWN.values()]+[f'/product/{x["id"]}/' for x in MANUAL['lookups']]
(PUB/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n',encoding='utf-8')
(PUB/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{u}</loc><lastmod>{CAMPAIGN["siteUpdatedAt"]}</lastmod></url>' for u in urls)+'\n</urlset>',encoding='utf-8')
(PUB/'manifest.webmanifest').write_text(json.dumps({"name":"揮汗有禮商品查詢","short_name":"揮汗查詢","start_url":"/","display":"standalone","background_color":"#ffffff","theme_color":"#d6f24a"},ensure_ascii=False),encoding='utf-8')
print('LOCAL QA PASSED')
print('BARCODE QA PASSED',json.dumps(BARCODE_QA,ensure_ascii=False))
print('MANUAL LOOKUPS PASSED',len(MANUAL['lookups']))
print('built',len(urls),'indexable URLs')
