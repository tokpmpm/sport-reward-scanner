(function(){
  const data=window.SPORT_DATA,official=window.SPORT_OFFICIAL,manual=window.SPORT_MANUAL,engine=window.SPORT_SEARCH;
  // 缺任何一份資料就不提供搜尋，避免只給部分結果；頁面會顯示說明。
  if(!data||!official||!manual||!engine)return;
  const index=engine.buildIndex(data,official,manual);
  const esc=s=>String(s).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]));
  const FIRST=6;
  function render(input,showAll=false){
    const box=input.parentElement.querySelector('[data-search-results]');const q=input.value.trim();
    const status=document.querySelector('[data-search-status]');
    if(!q){box.innerHTML='';status.textContent='';return}
    const hits=engine.search(index,q);
    status.textContent=hits.length?`找到 ${hits.length} 筆`:'目前沒找到';
    const shown=showAll?hits:hits.slice(0,FIRST);
    const rows=shown.map(p=>`<a class="search-row" href="${p.href}"><span><b>${esc(p.name)}</b><small>${esc(p.category)}</small></span><em${String(p.tag||'').startsWith('2026')?' class="year"':''}>${esc(p.tag||'')}</em></a>`).join('');
    if(!hits.length){box.innerHTML='<div class="search-row"><span><b>目前沒找到</b><small>可改用較短的品牌或商品名稱，或查看各通路 2026 年清單。</small></span></div>';return}
    const more=!showAll&&hits.length>FIRST?`<button class="search-more" type="button" data-search-more>查看全部 ${hits.length} 筆</button>`:'';
    const collapse=showAll&&hits.length>FIRST?'<button class="search-more" type="button" data-search-less>收合搜尋結果</button>':'';
    box.innerHTML=`<div class="search-count">找到 ${hits.length} 筆（2026 清單，活動已截止）</div>${rows}${more}${collapse}`;
  }
  document.querySelectorAll('[data-product-search]').forEach(input=>{
    input.addEventListener('input',()=>render(input,false));
    const box=input.parentElement.querySelector('[data-search-results]');
    box.addEventListener('click',ev=>{
      if(ev.target.closest('[data-search-more]')){ev.preventDefault();render(input,true);box.querySelectorAll('a.search-row')[FIRST]?.focus()}
      if(ev.target.closest('[data-search-less]')){ev.preventDefault();render(input,false);box.querySelector('[data-search-more]')?.focus({preventScroll:true});input.scrollIntoView({block:'center'})}
    });
  });

  const initial=(new URLSearchParams(location.search).get('q')||'').trim();
  if(initial){
    const input=document.querySelector('[data-product-search]');
    if(input){input.value=initial;render(input,false);setTimeout(()=>document.querySelector('#search')?.scrollIntoView({block:'start'}),50)}
  }
  window.SPORT_SEARCH_READY=true;
})();
