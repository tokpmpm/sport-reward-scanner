// 檢查每頁開頭的放大字體程式：App 內網頁不可重複放大、倍率沒變不可動樣式、量測出錯要清乾淨。
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const page=fs.readFileSync(path.join(__dirname,'..','public','index.html'),'utf8');
const code=page.match(/<span id="fit"[^>]*>[^<]*<\/span><script>([\s\S]*?)<\/script>/)[1];

// short、long：瀏覽器把短字、長段落各放大幾倍。
function run({ua='Android',short=1,long=1,fail=false}){
  const state={short,long,fail,writes:0,left:0,visible:null,ready:null,resized:null};
  const classes=new Set();
  const style={};let size='';
  Object.defineProperty(style,'fontSize',{get:()=>size,set:v=>{size=v;state.writes++}});
  const html={clientWidth:412,style,classList:{toggle(name,on){on?classes.add(name):classes.delete(name)}}};
  const scale=()=>size?parseFloat(size)/100:1;
  const node=()=>({style:{},textContent:'',get firstChild(){return {length:this.textContent.length}},remove(){state.left--}});
  const document={
    documentElement:html,hidden:false,body:{appendChild(){state.left++}},createElement:node,
    getElementById:id=>id==='fit'?{getBoundingClientRect:()=>({width:5*18*scale()*state.short})}:null,
    createRange(){if(state.fail)throw Error('量測失敗');return {setStart(){},setEnd(){},getBoundingClientRect(){return {width:80*state.long}}}},
    addEventListener(type,fn){if(type==='visibilitychange')state.visible=fn;if(type==='DOMContentLoaded')state.ready=fn},
    querySelector:s=>s
  };
  function Observer(fn){this.observe=el=>{if(el==='.foot')state.resized=fn}}
  vm.runInNewContext(code,{document,navigator:{userAgent:ua},window:{ResizeObserver:Observer},ResizeObserver:Observer,addEventListener(){}});
  return {state,classes,back(){state.writes=0;state.visible()},size:()=>size};
}

let t=run({});
assert.strictEqual(t.size(),'','沒放大時不可改字級');
t=run({short:2,long:2});
assert.strictEqual(t.size(),'','瀏覽器已放大全部文字時不可再放大一次');
assert(!t.classes.has('even'));
t=run({short:1,long:2});
assert.strictEqual(t.size(),'200%','只放大長段落的瀏覽器要讓全頁一致');
assert(t.classes.has('even'));
t.back();
assert.strictEqual(t.state.writes,0,'切回頁面時倍率沒變，不可重設樣式');
t.state.long=1.3;t.back();
assert.strictEqual(t.size(),'130%','倍率變了要重算');
t.state.long=1;t.back();
assert.strictEqual(t.size(),'','改回預設字級要還原');
assert(!t.classes.has('even'));
t=run({});t.state.ready();t.state.long=1.3;t.state.resized();
assert.strictEqual(t.size(),'130%','倍率晚一點才生效時要補上');
t.state.writes=0;t.state.resized();
assert.strictEqual(t.state.writes,0,'補上之後不可一直重設');
t=run({short:1,long:2,ua:'iPhone'});
assert.strictEqual(t.size(),'','安卓以外不可改字級');
t=run({long:2,fail:true});
assert.strictEqual(t.size(),'','量測出錯時維持原樣');
assert(t.classes.has('fit-2'),'量測出錯時版面仍要排好');
assert.strictEqual(t.state.left,0,'量測出錯時要清掉暫時的段落');
t=run({long:2});t.state.fail=true;t.back();
assert.strictEqual(t.size(),'200%','切回頁面時出錯，要維持原本的倍率');
assert.strictEqual(t.state.left,0);
console.log('FIT QA PASSED');
