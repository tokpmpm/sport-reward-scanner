// 檢查首頁搜尋：任何必要檔案載入失敗，都要顯示說明並停用搜尋框，不可沒反應或只給部分結果。
// 真瀏覽器的檢查（含關閉 JavaScript、慢網路）在 check_search_browser.py。
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const pub=path.join(__dirname,'..','public');
const page=fs.readFileSync(path.join(pub,'index.html'),'utf8');
const files=[...page.matchAll(/<script src="(\/assets\/[^"]+)"/g)].map(m=>m[1]).filter(f=>!/analytics|recommendations/.test(f));
const NOTE='搜尋暫時無法使用，請直接點下面的通路看清單。';
const failures=[];let passed=0;

function test(name,fn){try{fn();passed++;console.log(`✓ ${name}`)}catch(e){failures.push(name);console.log(`✗ ${name}：${e.message.split('\n')[0]}`)}}

// 依頁面順序執行搜尋相關程式；missing 是載入失敗的檔案。
function open({missing,query=''}={}){
  const listeners={},ready=[];
  const box={innerHTML:'',addEventListener(){}},status={textContent:''},note={hidden:true};
  const input={value:'',disabled:false,parentElement:{querySelector:()=>box},addEventListener:(t,fn)=>{listeners[t]=fn}};
  const find={'[data-product-search]':input,'[data-search-status]':status,'[data-search-off]':note,'#search':{scrollIntoView(){}}};
  const document={addEventListener(t,fn){if(t==='DOMContentLoaded')ready.push(fn)},querySelector:s=>find[s]||null,querySelectorAll:s=>find[s]?[find[s]]:[]};
  const context=vm.createContext({document,location:{search:query?`?q=${encodeURIComponent(query)}`:''},URLSearchParams,setTimeout(){}});
  context.window=context;
  const inline=[...page.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.includes('data-search-off'));
  inline.forEach(s=>vm.runInContext(s,context));
  const early=note.hidden&&!input.disabled;
  for(const f of files)if(f!==missing)vm.runInContext(fs.readFileSync(path.join(pub,f),'utf8'),context);
  ready.forEach(fn=>fn());
  return {box,note,input,early,type(q){input.value=q;listeners.input?.()}};
}

test('首頁載入的搜尋檔案都在檢查範圍',()=>assert.deepStrictEqual(files.map(f=>f.split('/').pop()),['data.js','official-data.js','manual-data.js','search-core.js','app.js']));
test('說明預設隱藏，關閉 JavaScript 時另外顯示',()=>{
  assert(new RegExp(`<p [^>]*data-search-off[^>]* hidden>${NOTE}</p>`).test(page),'沒有預設隱藏的說明');
  assert(new RegExp(`<noscript><p [^>]*>${NOTE}</p></noscript>`).test(page),'關閉 JavaScript 時沒有說明');
});
for(const f of files)for(const query of ['','拿鐵'])test(`${f} 載入失敗${query?'，帶 ?q='+query:''}`,()=>{
  const t=open({missing:f,query});
  t.type('拿鐵');
  assert.strictEqual(t.note.hidden,false,'沒有顯示說明');
  assert.strictEqual(t.input.disabled,true,'搜尋框還能輸入，會沒反應或送出 0 筆的事件');
  assert.strictEqual(t.box.innerHTML,'','資料不完整卻顯示結果');
});
for(const query of ['','拿鐵'])test(`正常搜尋拿鐵${query?'（?q=）':''}`,()=>{
  const t=open({query});
  assert(t.early,'載入中就顯示失敗說明');
  if(!query)t.type('拿鐵');
  assert(t.box.innerHTML.includes('找到 80 筆'),'筆數不對');
  assert(t.note.hidden&&!t.input.disabled,'正常時不可顯示失敗說明');
});
console.log(`HOME SEARCH QA 通過 ${passed}、失敗 ${failures.length}、略過 0`);
if(failures.length)process.exit(1);
