// Run after generating the analytics asset. No network requests.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = fs.readFileSync(__dirname + '/../public/assets/analytics.js', 'utf8');
for (const [pathname, source] of [['/', 'home'], ['/7-eleven/', 'store'], ['/product/latte/', 'product']]) {
  const events = [], handlers = [];
  const context = {
    URL, location: {pathname, href: 'https://example.org' + pathname + '?private=1'},
    gtag: (...args) => events.push(args),
    document: {
      querySelectorAll: () => [],
      addEventListener(type, fn) {
        if (type === 'DOMContentLoaded') fn();
        if (type === 'click') handlers.push(fn);
      }
    }
  };
  context.window = context;
  vm.runInNewContext(script, context);
  const link = {
    classList: {contains: name => name === 'nycard'},
    getAttribute: () => 'https://card.meshthings.com/'
  };
  const click = () => handlers.forEach(fn => fn({target: {closest: () => link}}));
  click();
  assert.deepEqual(JSON.parse(JSON.stringify(events)), [
    ['event', 'newyear_card_click', {source_page: source, page_path: pathname}]
  ]);
  context.gtag = () => { throw Error('blocked'); };
  click();
  console.log('PASS', pathname);
}
