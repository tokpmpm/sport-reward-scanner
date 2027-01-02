(function(){
  const data=window.SPORT_DATA,official=window.SPORT_OFFICIAL,barcodeDb=window.SPORT_BARCODES;
  // 資料不完整時不顯示結果，頁面會改成「查詢沒有完成」，避免誤說查無商品。
  if(!data||!official||!barcodeDb)return;
  const params=new URLSearchParams(location.search);
  const barcode=(params.get('barcode')||'').replace(/\D/g,'');
  const root=document.querySelector('[data-lookup-root]'),detail=document.querySelector('[data-lookup-detail]');
  const stores=data.stores;
  const campaign=data.campaign;
  const statusText={exact:[campaign.eligibleLabel,'2026 年官方清單有相符品項'],category:[campaign.eligibleCategoryLabel,'符合 2026 年官方開放類別'],unknown:['尚未確認','目前沒有足夠資料確認，不代表 2026 清單裡沒有']};
  const svg=path=>`<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
  const yes=svg('<path d="m4 12.5 5 5L20 6.5"/>');
  const again=`<p class="more-scan"><a class="scan inline" href="/scan/">${svg('<path d="M4 5v14M8 5v14M12 5v14M15 5v14M20 5v14"/>')}再掃一個</a></p>`;

  function esc(s){return String(s).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]))}
  function uniq(arr){return [...new Set(arr)]}
  function candidates(code){
    const out=[code];
    if(code.length===12)out.push('0'+code);
    if(code.length===13&&code.startsWith('0'))out.push(code.slice(1));
    return uniq(out.filter(Boolean));
  }
  function fold(s){return (s||'').toString().normalize('NFKC').toLowerCase()}
  function sizeOf(s){
    const t=fold(s);const nums=[...t.matchAll(/(\d{2,4})(?:\s*(?:ml|cc|g))?/g)].map(m=>Number(m[1])).filter(n=>n>=100&&n<=6000);
    return nums.length?nums[nums.length-1]:null;
  }
  function baseName(s){
    return fold(s)
      .replace(/pet|can|nbc/g,'').replace(/pe(?=\d)/g,'')
      .replace(/毫升|公克|公升|ml|cc|kg|g|l/g,'')
      .replace(/\d+(?:\.\d+)?%?/g,'')
      .replace(/[\s\-_/\\|·•・,，.。:：;；'"`~!！?？()（）\[\]【】{}<>《》]+/g,'');
  }
  function similarity(a,b){
    const x=baseName(a),y=baseName(b);if(!x||!y)return 0;
    if(x===y)return 1;
    if(x.includes(y)||y.includes(x))return .96;
    const A=new Set([...x]),B=new Set([...y]);let inter=0;A.forEach(c=>{if(B.has(c))inter++});
    return (2*inter)/(A.size+B.size);
  }
  function sizeCompatible(a,b){
    const x=sizeOf(a),y=sizeOf(b);if(x==null||y==null)return true;
    return Math.abs(x-y)<=1;
  }
  function fixedMatches(record,store){
    if(!store||store.mode==='category_rules')return [];
    const scored=[];
    const groups=[...(store.categories||[]),...(store.bonusCategories||[])];
    groups.forEach(cat=>(cat.items||[]).forEach(item=>{
      if(!sizeCompatible(record.name,item))return;
      const score=similarity(record.name,item);
      if(score>=.88)scored.push({item,score});
    }));
    if(!scored.length)return [];
    scored.sort((a,b)=>b.score-a.score);
    const best=scored[0].score;
    return uniq(scored.filter(x=>x.score>=Math.max(.88,best-.03)).map(x=>x.item));
  }
  function findCategory(storeKey,record){
    const store=official?.[storeKey];if(!store||store.mode!=='category_rules')return null;
    const cats=store.categories||[];const find=(fn)=>cats.find(c=>fn(fold(c.name)))?.name||null;
    if(record.category==='運動飲料')return find(n=>n.includes('運動飲料'));
    if(record.category==='鮮乳')return find(n=>n.includes('冷藏鮮乳')||n.includes('鮮乳、豆奶'));
    if(record.category==='豆漿／穀物飲')return find(n=>n.includes('豆漿')||n.includes('鮮乳、豆奶'));
    if(record.category==='無糖茶')return find(n=>n.includes('無糖茶'));
    if(record.category==='瓶裝水')return find(n=>n.includes('瓶裝水'));
    if(record.category==='優格／優酪乳／發酵乳'){
      if(storeKey==='pxmart'){
        const n=fold(record.name);
        if(n.includes('希臘')&&(n.includes('無糖')||n.includes('無加糖')))return find(x=>x.includes('希臘'));
        if(n.includes('優格')&&(n.includes('無糖')||n.includes('無加糖')))return find(x=>x.includes('無糖優格'));
        if(n.includes('優酪乳')&&(n.includes('無糖')||n.includes('無加糖')))return find(x=>x.includes('無糖優酪乳'));
        return null;
      }
      return find(n=>n.includes('發酵製品'));
    }
    if(record.category==='咖啡'){
      const n=fold(record.name);if(!(n.includes('無糖')||n.includes('黑咖啡')||n.includes('純黑')))return null;
      return find(x=>x.includes('無糖咖啡'));
    }
    return null;
  }
  function resolveRecord(record){
    const out={};
    Object.keys(stores).forEach(k=>{
      const store=official?.[k];
      if(store?.mode==='category_rules'){
        const cat=findCategory(k,record);out[k]=cat?{status:'category',items:[cat]}:{status:'unknown',items:[]};
      }else{
        const items=fixedMatches(record,store);out[k]=items.length?{status:'exact',items}:{status:'unknown',items:[]};
      }
    });
    return out;
  }
  function renderResolved(name,category,code,resolved){
    // 只算畫面上列出的通路，數字才會和下面的列數一致。
    const rows=Object.entries(stores).map(([key,store])=>{
      const rec=resolved[key]||{status:'unknown',items:[]};
      return {key,store,rec,known:rec.status==='exact'||rec.status==='category'};
    });
    const known=rows.filter(r=>r.known);
    const answers=rows.map(r=>{
      const label=`<b>${esc(r.store.name)}</b><em><span class="status-label">${(statusText[r.rec.status]||statusText.unknown)[0]}</span></em>`;
      return r.known?`<li><a href="#${r.key}">${yes}${label}</a></li>`:`<li><div class="maybe"><span class="ask" aria-hidden="true">?</span>${label}</div></li>`;
    }).join('');
    const note=known.length<rows.length?`<p class="fine">「尚未確認」是${statusText.unknown[1]}。</p>`:'';
    root.innerHTML=`<p class="kicker">${known.length?'2026 年清單中有這項商品（活動已截止）':'已辨識商品'}</p><h1>${esc(name)}</h1><p class="lead">${esc(category||'商品')}${code?' · '+esc(code):''}，<span class="nb">${known.length} 個通路可確認</span></p><ul class="answers">${answers}</ul>${note}${again}`;
    detail.innerHTML=known.map(r=>{
      const items=uniq(r.rec.items||[]).map(i=>`<li>${esc(i)}</li>`).join('');
      return `<section class="st" id="${r.key}"><div class="st-h"><h2>${esc(r.store.name)}</h2><p>${statusText[r.rec.status][1]}</p></div><ol class="items">${items}</ol><p class="src">資料來源：<a href="${esc(r.store.source)}" target="_blank" rel="noreferrer">運動部官方清單 ↗</a></p></section>`;
    }).join('')+'<p class="note tail"><strong>提醒</strong><br>以上是 2026 年清單，2027 年以官方公告為準。</p>';
  }
  function renderProduct(p){renderResolved(p.name,p.category,p.barcode,p.stores||{})}
  function renderBarcodeRecord(record){renderResolved(record.name,record.category,barcode,resolveRecord(record))}
  function renderUnknown(){
    root.innerHTML=`<p class="kicker">目前找不到</p><h1>這個條碼還沒有商品資料</h1><p class="lead">${esc(barcode||'未提供條碼')}</p><p class="lead">這不代表 2026 清單裡沒有。可以直接用商品名稱搜尋 2026 年清單。</p><label class="find-label" for="q">搜尋商品</label><form class="find" action="/" method="get" role="search"><input id="q" name="q" type="search" autocomplete="off" placeholder="例如：拿鐵"><button class="scan">搜尋商品</button></form>${again}`;
  }

  const codes=candidates(barcode);
  const mapped=(data.products||[]).find(x=>x.barcode&&codes.includes(x.barcode));
  if(mapped){renderProduct(mapped);return}
  const record=(barcodeDb?.items||[]).find(x=>codes.includes(x.barcode));
  if(record){renderBarcodeRecord(record);return}
  renderUnknown();
})();
