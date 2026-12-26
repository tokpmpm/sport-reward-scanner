"""用真的瀏覽器檢查首頁搜尋與備用入口：檔案載入失敗、關閉 JavaScript、慢網路和正常結果。

執行方式和 check_lookup_browser.py 相同，外連一律擋掉：
  npm run build && python3 scripts/check_search_browser.py
"""
import functools, http.server, os, re, sys, threading
from playwright.sync_api import sync_playwright
from check_lookup_browser import KNOWN, PUB, Quiet, check, delay, result_line, scans, shown

NOTE = '搜尋暫時無法使用，請直接點下面的通路看清單。'
STORES = {'7-eleven': 442, 'familymart': 335, 'hilife': 248, 'pxmart': 24, 'wanjiafu': 25}  # 官方清單合併同分類同名後的列數
LATTE = [['search_product', {'search_term': '拿鐵', 'result_count': 80}]]


def off_problems(page, js=True):
    out = []
    if page.locator(f'#search p:visible:text-is("{NOTE}")').count() != 1: out.append('搜尋框旁沒有說明')
    if page.inner_text('[data-search-results]').strip(): out.append('資料不完整卻顯示結果：' + page.inner_text('[data-search-results]')[:12])
    if js and page.is_enabled('#q'): out.append('搜尋框還能輸入')
    if page.locator('.store:visible').count() != 5: out.append('看不到通路')
    return out


def type_latte(page):
    if page.is_enabled('#q'):
        page.fill('#q', '拿鐵')
    page.wait_for_timeout(900)  # 統計程式在停止輸入 0.7 秒後才送出


def search_events(page):
    return [x for x in scans(page) if not x[0].startswith('recommendation')]


def list_problems(page, slug):
    """通路清單：展開分類後，每一列都要看得到。"""
    for box in page.locator('details.cat').all():
        if box.get_attribute('open') is None: box.locator('summary').click()
    rows = page.locator('.cat li:visible').count() or page.locator('.cat:visible').count()
    return [] if rows == STORES[slug] else [f'{slug} 看得到 {rows} 列，應為 {STORES[slug]}']


def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(PUB)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    files = [f for f in re.findall(r'<script src="(/assets/[^"]+)"', (PUB / 'index.html').read_text(encoding='utf-8')) if not re.search('analytics|recommendations', f)]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None)
        print('Chromium', browser.version, '搜尋必要的檔案', files)

        def tab(js=True, broken=(), how='404'):
            context = browser.new_context(viewport={'width': 390, 'height': 844}, java_script_enabled=js)
            context.set_default_timeout(5000)
            context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            for file in broken:
                context.route('**' + file, lambda r: r.abort() if how == '斷線' else r.fulfill(status=404, body=''))
            return context.new_page()

        for file in files:
            for how in ('404', '斷線'):
                for path in ('/', '/?q=拿鐵'):
                    page = tab(broken=[file], how=how)
                    page.goto(base + path)
                    type_latte(page)
                    problems = off_problems(page)
                    if search_events(page): problems.append(f'送出了事件 {search_events(page)}')
                    check(f'首頁 {path} {file} {how}', problems)
                    page.context.close()

        for path in ('/', '/?q=拿鐵'):
            page = tab(js=False)
            page.goto(base + path)
            check(f'首頁 {path} 關閉 JavaScript', off_problems(page, js=False))
            page.context.close()

        # 從掃碼結果頁失敗，一路點到看得見的通路清單。
        for label, js, broken in (('data.js 一直失敗', True, ['/assets/data.js']), ('關閉 JavaScript', False, [])):
            page = tab(js=js, broken=broken)
            page.goto(f'{base}/lookup/?barcode={KNOWN}')
            problems = []
            link = page.locator('main a:visible:text-is("直接看各通路清單")')
            if link.count() != 1:
                problems.append('沒有「直接看各通路清單」')
            else:
                link.click()
                page.wait_for_load_state()
                page.wait_for_timeout(300)
                top = page.locator('.store').first.bounding_box()['y']
                if not 0 <= top <= 844: problems.append(f'通路不在畫面內（{top:.0f}）')
                problems += off_problems(page, js)
                page.locator('.store').first.click()
                page.wait_for_load_state()
                problems += list_problems(page, '7-eleven')
            check(f'掃碼失敗到通路清單：{label}', problems)
            page.context.close()

        for path in ('/', '/?q=拿鐵'):
            page = tab()
            page.goto(base + path)
            if path == '/': type_latte(page)
            else: page.wait_for_timeout(900)
            problems = []
            if '找到 80 筆' not in page.inner_text('[data-search-results]'): problems.append('筆數不對')
            if NOTE in page.inner_text('#search') or not page.is_enabled('#q'): problems.append('正常時出現失敗說明')
            if search_events(page) != (LATTE if path == '/' else []): problems.append(f'事件是 {search_events(page)}')
            check(f'正常搜尋 {path}', problems)
            page.context.close()

        # 逐格記錄，慢慢載入時不可閃出失敗說明。
        delay['/assets/official-data.js'] = 3
        page = tab()
        page.add_init_script("window.__bad=0;(function f(){const n=document.querySelector('#search');if(n&&(n.innerText.includes('暫時無法使用')||n.querySelector('input')?.disabled))__bad++;requestAnimationFrame(f)})()")
        page.goto(base + '/')
        type_latte(page)
        problems = [] if '找到 80 筆' in page.inner_text('[data-search-results]') else ['筆數不對']
        if page.evaluate('__bad'): problems.append('載入中閃出失敗說明')
        check('official-data.js 晚 3 秒', problems)
        page.context.close()
        delay.clear()

        # 通路頁的篩選程式失敗時，整份清單仍要看得到。
        for slug in STORES:
            for label, js, broken in (('search-core.js 失敗', True, ['/assets/search-core.js']), ('store.js 失敗', True, ['/assets/store.js']), ('關閉 JavaScript', False, [])):
                page = tab(js=js, broken=broken)
                page.goto(f'{base}/{slug}/')
                check(f'通路頁 {slug} {label}', list_problems(page, slug))
                page.context.close()
        browser.close()
    server.shutdown()
    sys.exit(result_line())


if __name__ == '__main__':
    main()
