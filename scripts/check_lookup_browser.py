"""用真的瀏覽器檢查掃碼結果頁：載入失敗、關閉 JavaScript、慢網路和正常結果。

不在 npm run build 裡，因為需要 Python 的 playwright 和 Chromium。先建置再執行：
  npm run build && python3 scripts/check_lookup_browser.py
找不到瀏覽器時，用環境變數 CHROME_PATH 指定執行檔。
"""
import functools, http.server, json, os, pathlib, re, sys, threading, time
from playwright.sync_api import sync_playwright

PUB = pathlib.Path(__file__).resolve().parents[1] / 'public'
KNOWN, LISTED, UNKNOWN = '4716426880619', '4710626159018', '4710000000004'
SLOW_NOTICE = 10  # 秒，和 build_v2.py 相同
passed = failed = 0


delay = {}  # 路徑 → 晚幾秒才回應


class Quiet(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        time.sleep(delay.get(self.path, 0))
        super().do_GET()

    def log_message(self, *args):
        pass


def check(name, problems):
    global passed, failed
    if problems:
        failed += 1
        print(f'✗ {name}：' + '；'.join(problems))
    else:
        passed += 1
        print(f'✓ {name}')


def result_line():
    print(f'通過 {passed}、失敗 {failed}、略過 0')
    return 1 if failed else 0


def shown(page, selector):
    found = page.locator(selector)
    return found.count() > 0 and found.first.is_visible()


def scans(page):
    return page.evaluate("[...(window.dataLayer||[])].map(x=>[...x]).filter(x=>x[0]==='event').map(x=>[x[1],x[2]])")


def failure_problems(page):
    out = []
    if not shown(page, '.expire'): out.append('看不到期限提醒')
    if not shown(page, '.foot'): out.append('看不到頁尾')
    text = page.inner_text('main')
    if '正在查詢' in text: out.append('還停在「正在查詢」')
    if '查詢沒有完成' not in text: out.append('沒有失敗說明')
    if '還沒有商品資料' in text: out.append('把載入失敗說成查無商品')
    for name in ('重新查詢', '直接看各通路清單'):
        if not shown(page, f'main a:text-is("{name}")'): out.append(f'沒有「{name}」')
    return out


def result_problems(page, heading, events):
    out = []
    if page.locator('h1:visible').all_inner_texts() != [heading]: out.append(f'標題是 {page.locator("h1:visible").all_inner_texts()}')
    if not shown(page, '.expire') or not shown(page, '.foot'): out.append('看不到期限或頁尾')
    if '查詢沒有完成' in page.inner_text('main') or shown(page, 'main a:text-is("重新查詢")'): out.append('正常結果出現失敗說明')
    if heading.startswith('這個條碼還沒有') and not shown(page, 'main button:text-is("搜尋商品")'): out.append('查不到時沒有商品名稱搜尋')
    if scans(page) != events: out.append(f'事件是 {scans(page)}')
    return out


def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(PUB)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    url = lambda code: f'{base}/lookup/' + (f'?barcode={code}' if code else '')
    files = [f for f in re.findall(r'<script src="(/assets/[^"]+)"', (PUB / 'lookup/index.html').read_text(encoding='utf-8')) if 'analytics' not in f]
    listed = next(x['name'] for x in json.loads((PUB.parent / 'data/barcodes.json').read_text(encoding='utf-8'))['items'] if x['barcode'] == LISTED)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None)
        print('Chromium', browser.version, '載入的檔案', files)

        def tab(js=True, rule=None):
            context = browser.new_context(viewport={'width': 390, 'height': 844}, java_script_enabled=js)
            context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            if rule: context.route(rule[0], rule[1])
            return context.new_page()

        for file in files:
            for label, action in (('404', lambda r: r.fulfill(status=404, body='')), ('斷線', lambda r: r.abort())):
                page = tab(rule=('**' + file, action))
                page.goto(url(KNOWN))
                problems = failure_problems(page)
                if scans(page): problems.append(f'送出了事件 {scans(page)}')
                if not problems:
                    page.context.unroute('**' + file)
                    page.click('main a:text-is("重新查詢")')
                    page.wait_for_load_state()
                    if page.url != url(KNOWN): problems.append(f'重新查詢後網址變成 {page.url}')
                    if '寶礦力水得 580ml' not in page.inner_text('main'): problems.append('網路恢復後重新查詢仍沒有結果')
                check(f'{file} {label}', problems)
                page.context.close()

        page = tab(js=False)
        page.goto(url(KNOWN))
        problems = failure_problems(page)
        if '開啟 JavaScript' not in page.inner_text('main'): problems.append('沒說明要開啟 JavaScript')
        if not problems:
            with page.expect_request(url(KNOWN)): page.click('main a:text-is("重新查詢")')
            page.wait_for_load_state()
            if page.url != url(KNOWN): problems.append(f'重新查詢後網址變成 {page.url}')
            page.click('main a:text-is("直接看各通路清單")')
            page.wait_for_load_state()
            if page.url != base + '/#stores': problems.append(f'直接看各通路清單去了 {page.url}')
        check('關閉 JavaScript', problems)
        page.context.close()

        unknown = '這個條碼還沒有商品資料'
        for label, code, heading, events in (
            ('查得到', KNOWN, '寶礦力水得 580ml', [['scan_success', {'barcode': KNOWN, 'barcode_length': 13, 'product_name': '寶礦力水得 580ml'}]]),
            ('條碼資料庫查得到', LISTED, listed, [['scan_success', {'barcode': LISTED, 'barcode_length': 13, 'product_name': listed}]]),
            ('查不到', UNKNOWN, unknown, [['scan_unknown', {'barcode': UNKNOWN, 'barcode_length': 13}]]),
            ('沒有條碼參數', '', unknown, [['scan_unknown', {'barcode': '', 'barcode_length': 0}]]),
        ):
            page = tab()
            page.goto(url(code))
            check(label, result_problems(page, heading, events))
            page.context.close()

        # 逐格記錄，慢慢載入時不可閃出失敗說明。
        watch = "window.__seen=new Set();(function f(){const m=document.querySelector('main');if(m)__seen.add(m.innerText.includes('查詢沒有完成')?'失敗':m.innerText.includes('正在查詢')?'查詢中':m.innerText.includes('網路比較慢')?'比較慢':'其他');requestAnimationFrame(f)})()"
        for seconds, expected in ((3, {'查詢中', '其他'}), (SLOW_NOTICE + 2, {'查詢中', '比較慢', '其他'})):
            delay['/assets/data.js'] = seconds
            page = tab()
            page.add_init_script(watch)
            page.goto(url(KNOWN))
            problems = result_problems(page, '寶礦力水得 580ml', [['scan_success', {'barcode': KNOWN, 'barcode_length': 13, 'product_name': '寶礦力水得 580ml'}]])
            seen = set(page.evaluate('[...__seen]'))
            if seen != expected: problems.append(f'過程畫面是 {sorted(seen)}')
            check(f'data.js 晚 {seconds} 秒', problems)
            page.context.close()
            delay.clear()
        browser.close()
    server.shutdown()
    sys.exit(result_line())


if __name__ == '__main__':
    main()
