function styleView(next){
  tab=next;pressed("text",tab);
  editor.hidden=tab!=="clean";raw.hidden=tab!=="raw";$("diff").hidden=tab!=="diff";
  if(tab!=="clean")$("search").hidden=true;
  if(tab==="diff")showDiff();
  count();
}
function showDiff(){
  const parts=t=>t.match(/[\p{L}\d_]+|\s+|[^\s]/gu)||[];
  const a=parts(raw.value),b=parts(editor.value);
  const out=document.createDocumentFragment();
  function put(tag,words){
    if(!words)return;
    if(!tag)out.append(words);
    else out.append(el(tag,words));
  }
  let i=0,j=0;
  // Bounded lookahead avoids a quadratic allocation for long dictations.
  while(i<a.length||j<b.length){
    if(a[i]===b[j]){put("",a[i]);i++;j++;continue}
    let da=Math.min(30,a.length-i),db=Math.min(30,b.length-j),score=Infinity;
    for(let x=0;x<30&&i+x<a.length;x++){
      if(!a[i+x].trim())continue;
      for(let y=0;y<30&&j+y<b.length&&x+y<score;y++){
        if(a[i+x]===b[j+y]){da=x;db=y;score=x+y;break}
      }
    }
    put("del",a.slice(i,i+da).join(""));put("ins",b.slice(j,j+db).join(""));
    i+=da;j+=db;
  }
  $("diff").replaceChildren(out);
}
function count(){
  const text=(tab==="raw"?raw:editor).value;
  $("count").textContent=(text.match(/[\p{L}\d_]+/gu)||[]).length+" сл. · "+Array.from(text).length+" зн.";
  $("undo").disabled=editor.readOnly||!historyBack.length;$("redo").disabled=editor.readOnly||!historyNext.length;
}
function remember(text){
  if(historyBack.at(-1)!==text)historyBack.push(text);
  if(historyBack.length>80)historyBack.shift();
  historyNext=[];
}
function edit(text,save=true){
  if(editor.readOnly)return;
  if(save)remember(editor.value);
  editor.value=text;before=text;send("edit",text,{revision});styleView("clean");
}
editor.oninput=e=>{
  if(!e.isComposing)remember(before);
  before=editor.value;send("edit",before,{revision});count();
};
function undo(redo=false){
  if(editor.readOnly)return;
  const src=redo?historyNext:historyBack;
  if(!src.length)return;
  (redo?historyBack:historyNext).push(editor.value);
  edit(src.pop(),false);editor.focus();
}
$("undo").onclick=()=>undo();$("redo").onclick=()=>undo(true);
function search(){
  styleView("clean");$("search").hidden=false;$("find").focus();$("find").select();
}
function find(replace=false){
  const q=$("find").value;if(!q)return;
  let i=editor.selectionStart,j=editor.selectionEnd;
  if(replace&&editor.value.slice(i,j)===q){
    const value=$("replacement").value;
    edit(editor.value.slice(0,i)+value+editor.value.slice(j));j=i+value.length;
  }
  let k=editor.value.indexOf(q,j);if(k<0)k=editor.value.indexOf(q);
  if(k<0)return toast("Совпадений нет");
  editor.focus();editor.setSelectionRange(k,k+q.length);
  editor.scrollTop=Math.max(0,editor.value.slice(0,k).split("\n").length*prefs.font_size*1.6-editor.clientHeight/2);
}
$("open-search").onclick=search;
$("quit-search").onclick=()=>$("search").hidden=true;
$("next").onclick=()=>find();$("replace").onclick=()=>find(true);
$("find").onkeydown=e=>{if(e.key==="Enter")find()};
$("all").onclick=()=>{
  const q=$("find").value;
  if(q&&editor.value.includes(q))edit(editor.value.replaceAll(q,()=>$("replacement").value));
  else toast("Совпадений нет");
};
document.addEventListener("keydown",e=>{
  if(current!=="dict"||dialog.open)return;
  if(e.ctrlKey&&e.code==="KeyF"){e.preventDefault();search()}
  if(e.key==="Escape")$("search").hidden=true;
  if(e.target===editor&&e.ctrlKey&&["KeyZ","KeyY"].includes(e.code)){
    e.preventDefault();undo(e.code==="KeyY"||e.shiftKey);
  }
});
$("more").onclick=()=>{const n=$("extras");n.hidden=!n.hidden;$("more").setAttribute("aria-expanded",!n.hidden)};
$("copy-btn").onpointerdown=()=>{
  if(tab==="diff")selection=window.getSelection().toString();
};
$("copy-btn").onclick=()=>{
  const n=tab==="raw"?raw:editor;
  send("copy",(tab==="diff"?selection:n.value.slice(n.selectionStart,n.selectionEnd))||n.value);selection="";
};
$("export").onclick=()=>send("export",tab==="raw"?raw.value:editor.value);
$("learn").onclick=()=>{
  let a=raw.value,b=editor.value,start=0,end=0;
  const left=a.split(/\s+/),right=b.split(/\s+/);
  while(start<left.length&&left[start]===right[start])start++;
  while(end<Math.min(left.length,right.length)-start&&left.at(-end-1)===right.at(-end-1))end++;
  const trim=t=>t.slice(start,t.length-end).join(" ").replace(/[,.!?]+$/,"");
  mapDialog("aliases",trim(left).slice(0,120),trim(right).slice(0,160));
};
for(const id of ["clear","restore","rewrite","ai"])$(id).onclick=()=>send(id);
