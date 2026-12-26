// 通路頁：在這份清單裡找商品，並展開網址 #cat-N、#bonus-N 指到的分類。
(function(){
  const engine=window.SPORT_SEARCH,input=document.querySelector('[data-list-filter]');
  const cats=[...document.querySelectorAll('.cat')];

  function mark(el,raw){
    const text=el.textContent,at=raw?text.toLowerCase().indexOf(raw.toLowerCase()):-1;
    if(at<0){el.textContent=text;return}
    const hit=document.createElement('mark');hit.textContent=text.slice(at,at+raw.length);
    el.replaceChildren(text.slice(0,at),hit,text.slice(at+raw.length));
  }

  if(input&&engine){
    const out=document.querySelector('[data-filter-count]');
    let opened=null;
    input.addEventListener('input',()=>{
      const raw=input.value.trim(),q=engine.compact(raw),found=new Set();
      if(q&&!opened)opened=cats.map(c=>c.open);
      cats.forEach((cat,i)=>{
        const title=cat.querySelector('b').textContent,whole=engine.compact(title).includes(q);
        const items=[...cat.querySelectorAll('li')];
        let shown=0;
        if(items.length){
          items.forEach(li=>{
            const hit=whole||engine.compact(li.textContent).includes(q);
            li.hidden=!hit;mark(li,q?raw:'');
            if(hit){shown++;found.add(li.textContent)}
          });
          if(q)cat.open=true;else if(opened)cat.open=opened[i];
        }else if(whole||engine.compact(cat.textContent).includes(q)){shown=1;found.add(title)}
        cat.hidden=!shown;
      });
      if(!q)opened=null;
      document.querySelectorAll('.group').forEach(g=>{g.hidden=!g.querySelector('.cat:not([hidden])')});
      out.textContent=!q?'':found.size?`2026 清單找到 ${found.size} ${input.dataset.unit}`:`這份 2026 清單沒有找到「${raw}」，可改用較短的名稱`;
    });
  }

  function openHash(){
    const el=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if(el&&el.tagName==='DETAILS'){el.open=true;el.scrollIntoView()}
  }
  addEventListener('hashchange',openHash);openHash();
})();
