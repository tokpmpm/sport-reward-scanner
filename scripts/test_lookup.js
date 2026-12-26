// 檢查掃碼結果頁：任何檔案載入失敗都要改成失敗說明，不可停在查詢中，也不可誤說查無商品。
// 真瀏覽器的檢查（含關閉 JavaScript、慢網路）在 check_lookup_browser.py。
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const pub=path.join(__dirname,'..','public');
const page=fs.readFileSync(path.join(pub,'lookup/index.html'),'utf8');
const main=page.match(/<main[\s\S]*<\/main>/)[0];
const files=[...page.matchAll(/<script src="(\/assets\/[^"]+)"/g)].map(m=>m[1]).filter(f=>!f.includes('analytics'));
const KNOWN='4716426880619',UNKNOWN='4710000000004';
const failures=[];let passed=0;

function test(name,fn){try{fn();passed++;console.log(`✓ ${name}`)}catch(e){failures.push(name);console.log(`✗ ${name}：${e.message.split('\n')[0]}`)}}

// 依頁面順序執行程式；missing 是載入失敗的檔案。
function open(code,missing){
  const classes=new Set((main.match(/^<main[^>]*class="([^"]*)"/)||[,''])[1].split(' ').filter(Boolean));
  const mainEl={get className(){return [...classes].join(' ')},set className(v){classes.clear();v.split(' ').filter(Boolean).forEach(x=>classes.add(x))},classList:{remove:(...x)=>x.forEach(y=>classes.delete(y)),add:(...x)=>x.forEach(y=>classes.add(y)),contains:x=>classes.has(x)}};
  const node=html=>({innerHTML:html,querySelector(tag){return this.innerHTML.includes(`<${tag}`)?{textContent:''}:null}});
  const root=node(main.match(/<div data-lookup-root>([\s\S]*?)<\/div>/)[1]),detail=node('');
  let ready=[],timers=[];
  const document={getElementById:id=>id==='main'?mainEl:null,addEventListener(type,fn){if(type==='DOMContentLoaded')ready.push(fn)},
    querySelector:s=>s==='[data-lookup-root]'?root:s==='[data-lookup-detail]'?detail:s==='.wait'&&classes.has('wait')?mainEl:null};
  const context=vm.createContext({document,location:{search:code?`?barcode=${code}`:''},URLSearchParams,setTimeout:fn=>timers.push(fn),clearTimeout(){}});
  context.window=context;
  for(const m of main.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(m[1],context);
  const early=mainEl.className;
  for(const f of files)if(f!==missing)vm.runInContext(fs.readFileSync(path.join(pub,f),'utf8'),context);
  return {root,detail,early,wait(){timers.forEach(fn=>fn())},state:()=>mainEl.className,finish(){ready.forEach(fn=>fn());return this}};
}

test('網頁原始內容就有失敗說明和兩個連結',()=>{
  assert(main.includes('查詢沒有完成'),'沒有失敗說明');
  assert(main.includes('<noscript>'),'沒有說明要開啟 JavaScript');
  assert(/<a [^>]*href="">重新查詢<\/a>/.test(main),'「重新查詢」要是會保留條碼的普通連結');
  assert(/<a [^>]*href="\/#stores">直接看各通路清單<\/a>/.test(main),'沒有「直接看各通路清單」');
  assert(!main.replace(/<script>[\s\S]*?<\/script>/g,'').includes('正在查詢'),'關閉 JavaScript 時會停在正在查詢');
});
test('期限和頁尾不靠程式才顯示',()=>{
  const css=fs.readFileSync(path.join(pub,'assets/sport.css'),'utf8');
  assert(!/[^}]*\.(?:expire|foot)\b[^{}]*\{[^}]*(?:visibility:hidden|display:none)/.test(css),'樣式把期限或頁尾藏起來');
});
for(const f of files)test(`${f} 載入失敗`,()=>{
  const t=open(KNOWN,f).finish();
  assert(!t.root.innerHTML.includes('正在查詢'),'還停在正在查詢');
  assert(!t.root.innerHTML.includes('<h1'),'資料不完整卻顯示結果');
  assert.strictEqual(t.state(),'','失敗說明沒有顯示');
});
test('查詢中不顯示失敗說明',()=>{
  const t=open(KNOWN,'/assets/lookup.js');
  assert.strictEqual(t.early,'asking');
  assert(t.root.innerHTML.includes('正在查詢'));
  t.wait();assert.strictEqual(t.state(),'slow','等太久要提供連結');
});
for(const [name,code,heading] of [['查得到',KNOWN,'寶礦力水得 580ml'],['查不到',UNKNOWN,'這個條碼還沒有商品資料'],['沒有條碼參數','','這個條碼還沒有商品資料']])test(name,()=>{
  const t=open(code).finish();
  assert(t.root.innerHTML.includes(`<h1>${heading}</h1>`),'結果不對');
  assert.strictEqual(t.state(),'found','正常結果不可顯示失敗說明');
  t.wait();assert.strictEqual(t.state(),'found');
});
console.log(`LOOKUP QA 通過 ${passed}、失敗 ${failures.length}、略過 0`);
if(failures.length)process.exit(1);
