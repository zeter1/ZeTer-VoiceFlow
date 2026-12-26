const el=(tag,text,cls)=>{
  const n=document.createElement(tag);
  if(text!==undefined)n.textContent=text;
  if(cls)n.className=cls;
  return n;
};
function button(title,fn,cls="vf-outline"){
  const b=el("button",title,cls);b.onclick=fn;return b;
}
function input(label,value="",tag="input"){
  const n=el(tag);n.placeholder=label;n.setAttribute("aria-label",label);n.value=value;return n;
}
function fill(n,choices,value){
  n.replaceChildren(...choices.map(x=>Array.isArray(x)?new Option(x[1],x[0]):new Option(x,x)));
  n.value=String(value);return n;
}
function pressed(key,val){
  for(const n of all("[data-"+key+"]"))n.setAttribute("aria-pressed",n.dataset[key]===String(val));
}
function view(id){
  pressed("view",id);
  for(const pane of all("[data-pane]"))pane.hidden=pane.dataset.pane!==id;
  current=id;window.scrollTo(0,0);
  if(id==="history")fetchHistory(0);
  drawState();
}
const editor=$("transcript"),raw=$("raw"),dialog=$("dialog");
let current="dict",tab="clean",prefs={},info={},live={},revision=0,group="terms";
let toastId,offset=0,loadFirst=true,selection="",before="",historyBack=[],historyNext=[],failed=[];
const storage=[[0,"Не сохранять"],[1,"На 24 часа"],[7,"На 7 дней"],[30,"На 30 дней"],[-1,"Бессрочно"]];
const presets=["Быстрее","Баланс","Точнее"], models={"gigaam-v4-e2e-rnnt":"253 МБ","gigaam-v3-e2e-rnnt":"226 МБ",tiny:"75 МБ",base:"145 МБ",small:"480 МБ",medium:"1,5 ГБ","large-v3":"3,1 ГБ","large-v3-turbo":"1,6 ГБ"};
const giga4="gigaam-v4-e2e-rnnt",giga3="gigaam-v3-e2e-rnnt";
const isGiga=name=>name===giga4||name===giga3;
const modelTitle=name=>name===giga4?"GigaAM v4":name===giga3?"GigaAM v3":"Whisper "+name;
const gigaLanguage=name=>name===giga3?"Русский":"Русский и английский";
const lang=[["auto","Авто"],["ru","Русский"],["en","English"],["es","Español"],["de","Deutsch"],["fr","Français"]];
function toast(text,err=false){
  clearTimeout(toastId);
  const n=$("feedback"); n.textContent=text;n.classList.toggle("warning",err);n.hidden=false;
  toastId=setTimeout(()=>n.hidden=true,err?6500:2400);
}
function modal(title,...children){
  dialog.replaceChildren(el("h2",title),...children);
  if(!dialog.open)dialog.showModal();
}
function row(...children){const n=el("div",undefined,"tools");n.append(...children);return n}
function confirmAction(title,text,yes,run,cancel=()=>{}){
  const close=()=>{dialog.close();cancel()};
  modal(title,el("p",text),row(button(yes,()=>{dialog.close();run()},"main-action"),button("Отмена",close)));
  dialog.oncancel=cancel;dialog.onclose=()=>{dialog.oncancel=null;dialog.onclose=null};
}
