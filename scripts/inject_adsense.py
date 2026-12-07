import pathlib
import re

# Runs after static generation so every generated HTML page receives Google AdSense Auto ads.
ROOT = pathlib.Path(__file__).resolve().parents[1]
PUB = ROOT / 'public'
PUBLISHER_ID = 'ca-pub-9747455231872729'
ADS_TXT = 'google.com, pub-9747455231872729, DIRECT, f08c47fec0942fa0\n'

TAG = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={PUBLISHER_ID}" '
       'crossorigin="anonymous"></script>')

(PUB / 'ads.txt').write_text(ADS_TXT, encoding='utf-8')

# Skip pages without publisher content (redirect stubs, internal QA pages):
# serving ads there risks AdSense "no publisher content" policy issues.
def eligible(html):
    return 'http-equiv="refresh"' not in html and not re.search(r'<meta name="robots" content="[^"]*nofollow', html)

count = 0
for path in PUB.rglob('*.html'):
    html = path.read_text(encoding='utf-8')
    if not eligible(html) or 'adsbygoogle.js' in html:
        continue
    if '</head>' not in html:
        continue
    html = html.replace('</head>', TAG + '</head>', 1)
    path.write_text(html, encoding='utf-8')
    count += 1

missing = [str(p.relative_to(PUB)) for p in PUB.rglob('*.html') if eligible(p.read_text(encoding='utf-8')) and 'adsbygoogle.js' not in p.read_text(encoding='utf-8')]
if missing:
    raise SystemExit('ADSENSE INJECT FAILED: missing tag in ' + ', '.join(missing))
print(f'ADSENSE INJECTED: {PUBLISHER_ID} into {count} HTML files; ads.txt written')
