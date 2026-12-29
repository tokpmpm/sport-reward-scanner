// 先顯示靜態圖，滑到附近才下載動圖，下載完再換上。沒有 JavaScript 或開了「減少動態效果」就維持靜態圖。
(function(){
  var calm=matchMedia('(prefers-reduced-motion: reduce)');
  document.querySelectorAll('.nycard img[data-move]').forEach(function(img){
    var still=img.getAttribute('src'),ready=false;
    function show(){img.src=ready&&!calm.matches?img.dataset.move:still}
    function load(){
      if(calm.matches||ready)return;
      var m=new Image();m.src=img.dataset.move;
      m.decode().then(function(){ready=true;show()}).catch(function(){});
    }
    if(!window.IntersectionObserver)return;
    var near=false;
    new IntersectionObserver(function(e,o){
      if(e.some(function(x){return x.isIntersecting})){near=true;o.disconnect();load()}
    },{rootMargin:'200px'}).observe(img);
    if(calm.addEventListener)calm.addEventListener('change',function(){show();if(near)load()});
  });
})();
