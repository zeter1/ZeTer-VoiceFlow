"use strict";
const $=id=>document.getElementById("vf-"+id), all=selector=>[...document.querySelectorAll(selector)];
const bridge=window.chrome.webview;
const send=(action,value,extra={})=>bridge.postMessage({action,value,...extra});
const set=(key,value)=>send("set",{[key]:value});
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
for(const n of all("[data-view]"))n.onclick=()=>view(n.dataset.view);
for(const n of all("[data-text]"))n.onclick=()=>styleView(n.dataset.text);
for(const n of all("[data-quality]"))n.onclick=()=>send("preset",Number(n.dataset.quality));
$("mode").onchange=e=>set("mode",e.target.value);
$("back").onclick=()=>view("dict");
$("control").onclick=()=>send("record");
$("draft").onclick=()=>send("draft");
$("collapse").onclick=()=>send("panel");
$("lang").onchange=e=>set("language",e.target.value);
$("mic-choice").onchange=e=>set("microphone_label",e.target.value);
$("theme-btn").onclick=()=>{
  const dark=prefs.theme==="dark"||prefs.theme==="auto"&&matchMedia("(prefers-color-scheme: dark)").matches;
  set("theme",dark?"light":"dark");
};
const bars=Array.from({length:110},(_,i)=>{
  const n=el("i");n.style.background="color-mix(in srgb,var(--vf-lit),var(--vf-ice) "+(i/1.1)+"%)";
  $("big-wave").append(n);return n;
});
let samples=bars.map(()=>0);
function drawState(){
  if(!live.clock)return;
  const {recording,testing,busy,finalizing,paused,clock,target,level,problem,signal,mode}=live;
  const active=recording||testing;
  $("design").dataset.on=String(active);
  $("design").toggleAttribute("data-failed",!!(problem||failed.length||paused));
  const title=busy||(finalizing?"Завершаю":testing?"Проверка":recording?"Слушаю":problem?"Ошибка":"Готово");
  $("state").textContent=title;
  $("draft").hidden=!live.external;
  $("target").textContent=target.replace(/\.exe$/i,"");
  $("target").title=target+" · "+mode;
  $("mode").value=mode;
  $("return").hidden=current==="dict"||!recording;
  $("rec-label").textContent=title+" · "+clock+" · "+target;
  $("level").textContent=active?signal:"";
  document.querySelector(".vf-time").textContent=clock;
  const ctrl=$("control");
  const locked=!!(recording||busy||finalizing);
  if(editor.readOnly!==locked){
    editor.readOnly=locked;
    $("replace").disabled=$("all").disabled=locked;
    count();
  }
  ctrl.disabled=!!(busy||finalizing||testing);
  ctrl.querySelector(".vf-square").hidden=!recording;
  ctrl.querySelector("svg").toggleAttribute("hidden",recording);
  ctrl.lastElementChild.textContent=recording?"Стоп":"Запись";
  editor.placeholder=recording?"Говорите…":finalizing?"Распознаю последние слова…":"Здесь появится черновик. Для ввода в другое окно поставьте в нём курсор и "+(prefs.trigger==="hold"?"удерживайте ":"нажмите ")+(info.key||"горячую клавишу")+".";
  for(const id of ["mode","mic-choice","lang","clear","rewrite","ai","restore"]){
    $(id).disabled=!!(active||busy||finalizing)||(id==="restore"&&!canRestore)||(id==="lang"&&isGiga(info.planned));
  }
  if(active){
    samples.shift();samples.push(Math.min(1,Math.sqrt(level)*1.5));
    bars.forEach((b,i)=>b.style.height=(3+samples[i]*92)+"%");
  }else samples.fill(0);
  const stats=live.engine&&live.model===info.planned?[modelTitle(live.model),live.engine.toUpperCase(),live.latency?live.latency+" мс":""].filter(Boolean):
    [modelTitle(info.planned),info.cpu?"CPU":"авто",info.installed&&!info.installed.includes(info.planned)?"Установить":"Модели"];
  $("engine").textContent=live.warming?"Подготовка "+modelTitle(live.warming)+"…":
    stats.join(" · ")+(live.fallback&&live.model===info.planned?" · резервный CPU":live.compatible&&live.model===info.planned?" · совместимый режим":"");
  if($("engine-detail"))$("engine-detail").textContent=$("engine").textContent;
  for(const n of all(".test-button"))n.textContent=testing?"Остановить тест":"Проверить звук";
  for(const n of all(".test-result"))if(testing){n.textContent=signal;n.style.setProperty("--level",Math.round(level*100)+"%")}
}
let canRestore=false;
function failures(){
  $("problem").hidden=!failed.length;
  $("fragment").replaceChildren(...failed.map(([i,text])=>{
    const line=row(el("span",text),button("Скопировать фразу",e=>{e.currentTarget.disabled=true;send("recover",i)}));return line;
  }));
}


function mapDialog(key,from="",to="",original=""){
  const app=key==="app_modes",snippet=key==="snippets";
  const a=input(app?"Имя приложения, например telegram.exe":"Как произношу",from);
  const b=app?fill(el("select"),info.profiles,to||prefs.mode):input(snippet?"Полный текст":"Как писать",to,snippet?"textarea":"input");
  a.maxLength=120;b.maxLength=snippet?4000:160;
  const error=el("p","","hint");
  modal(app?"Стиль приложения":snippet?"Голосовой шаблон":"Словарная замена",a,b,error,row(button("Сохранить",()=>{
    const k=a.value.trim().toLowerCase().replace(/\s+/g," "),v=b.value.trim();
    if(!k||!v||app&&!/^[^\\/:*?"<>|]+\.exe$/i.test(k)){error.textContent="Заполните оба поля"+(app?" и укажите имя с .exe":"");return}
    const map={...prefs[key]};delete map[original];
    if(Object.hasOwn(map,k)){error.textContent="Такая фраза уже есть. Откройте её для редактирования.";return}
    set(key,{...map,[k]:v});dialog.close();
  },"main-action"),button("Отмена",()=>dialog.close())));
  a.focus();
}
function renderMap(){
  const snippet=group==="phrases";
  $("terms").hidden=snippet;pressed("group",group);
  for(const [key,id,label] of [[snippet?"snippets":"aliases","map",snippet?"Шаблоны":"Написание на слух"],["app_modes","apps","Стили приложений"]]){
    const target=$(id);target.replaceChildren();
    const app=key==="app_modes";
    target.append(row(el("h3",label),button(app?"Добавить приложение":key==="aliases"?"Добавить замену":"Добавить шаблон",()=>mapDialog(key))));
    target.append(el("p",app?"Укажите имя программы с расширением .exe. Стиль применяется при диктовке в её окно. Для браузера он общий для всех вкладок.":snippet?"Назовите короткую фразу, чтобы вставить заготовленный текст вместе с переносами строк.":"Слева укажите, что обычно слышит программа. Справа напишите, как это должно выглядеть в тексте.","hint"));
    if(!Object.keys(prefs[key]).length){
      const example=app?["telegram.exe","Общение"]:key==="snippets"?["вставь портфолио","Мои работы — https://dkoles.com/"]:["войс флоу","VoiceFlow"];
      target.append(el("p",example.join("  →  "),"hint"),button("Использовать пример",()=>mapDialog(key,...example)));
    }
    for(const [from,to] of Object.entries(prefs[key])){
      const remove=button("Удалить",()=>confirmAction("Удалить правило?",from,"Удалить",()=>{
        const map={...prefs[key]};delete map[from];set(key,map);
      }),"quiet");
      const entry=row(button(from+"  →  "+to,()=>mapDialog(key,from,to,from),"mapping"),remove);
      target.append(entry);
    }
  }
}
$("save-terms").onclick=()=>set("custom_terms",$("custom").value);
$("try").oninput=e=>send("tryWords",e.target.value);
for(const n of all("[data-group]"))n.onclick=()=>{group=n.dataset.group;renderMap()};
function commands(){
  $("guard").checked=prefs.guard_commands;$("enabled").checked=prefs.commands_enabled;
  const list=$("cmd-list");list.replaceChildren();
  for(const [phrase,action] of [["Новая строка","Перенос строки"],["Новый абзац","Пустая строка"],["Запятая","Знак ,"],
    ["Отправь сообщение","Enter"],["Удали слово","Ctrl + Backspace"],["Очисти поле","Выделить и удалить"],["Отмена","Ctrl + Z"]]){
    const text=prefs.guard_commands&&list.children.length>=3?"Команда, "+phrase.toLowerCase():phrase;
    const b=button(text,()=>{$("command").value=text;send("simulate",text)},"vf-pair");
    b.append(el("span",action));list.append(b);
  }
  send("simulate",$("command").value||"Отправь сообщение");
}
$("guard").onchange=e=>set("guard_commands",e.target.checked);
$("enabled").onchange=e=>set("commands_enabled",e.target.checked);
$("command").oninput=e=>send("simulate",e.target.value);
function fetchHistory(n){send("history",null,{query:$("query").value,offset:n})}
$("query").oninput=()=>fetchHistory(0);
$("prev").onclick=()=>fetchHistory(Math.max(0,offset-50));
$("forward").onclick=()=>fetchHistory(offset+50);
$("history-settings").onclick=()=>{view("settings");$("history").focus()};
function records(data){
  offset=data.offset;$("prev").disabled=!offset;$("forward").disabled=!data.more;
  const container=$("records");container.replaceChildren();
  for(const item of data.records){
    const stamp=new Date(item.created*1000).toLocaleString("ru-RU");
    const entry=el("article");
    entry.append(el("div",[stamp,item.app,item.duration+" с",item.mode].join(" · "),"hint"),el("p",item.preview),
      row(button("Открыть в редакторе",()=>{send("load",item.id);view("dict")}),
          button("Копировать",()=>send("copyRecord",item.id)),
          button("Удалить",()=>confirmAction("Удалить запись?",stamp,"Удалить",()=>{
            send("delete",item.id,{query:$("query").value,offset});
          }),"quiet")));
    container.append(entry);
  }
  if(!data.records.length)container.append(el("p",$("query").value?"Совпадений нет":"Здесь пока нет записей","hint"));
}
function setting(name,title,choices=null,desc="",value=prefs[name]){
  const n=el("label",undefined,"vf-setting"),label=el("span");label.append(el("strong",title));
  const hint=el("span",desc,"vf-help");
  hint.id="vf-help-"+name;
  if(desc)label.append(hint);
  let field;
  if(choices)field=fill(el("select"),choices,value);
  else if(typeof value==="boolean"){
    field=el("input");field.type="checkbox";field.checked=value;field.setAttribute("role","switch");
  }else if(typeof value==="number"){
    field=el("input");field.type="range";field.min=name==="font_size"?14:40;field.max=name==="font_size"?32:100;
    const unit=name==="font_size"?" пкс":"%";
    const readout=el("output",value+unit);
    label.firstChild.append(readout);
    field.value=value;field.oninput=()=>readout.textContent=field.value+unit;
  }else field=input(title,value);
  field.id="vf-"+(name==="history_days"?"history":name==="mode"?"default-mode":name);
  if(desc)field.setAttribute("aria-describedby",hint.id);
  field.setAttribute("aria-label",title);
  field.onchange=()=>{
    const v=typeof value==="boolean"?field.checked:typeof value==="number"?Number(field.value):field.value;
    if(name==="history_days"&&v>0&&(value<1||v<value)){
      confirmAction("Установить срок хранения?", "Записи старше выбранного срока будут удалены, включая ранее сохранённые бессрочно.",
        "Применить",()=>set(name,v),()=>field.value=value);
    }else if(name==="startup")send("startup",v);
    else if(name==="recognition_quality")send("set",{recognition_quality:v,realtime_fast_quality:false});
    else set(name,v);
  };
  n.append(label,field);return n;
}
function microphones(){
  const choices=[["","Системный микрофон"],...info.devices];
  if(prefs.microphone_label&&!info.devices.includes(prefs.microphone_label))choices.push([prefs.microphone_label,"Недоступен · "+prefs.microphone_label]);
  return choices;
}
function test(){
  const select=fill(el("select"),microphones(),prefs.microphone_label);select.setAttribute("aria-label","Выбор микрофона");
  select.onchange=()=>set("microphone_label",select.value);
  const n=row(select,button("Обновить",()=>send("refresh")),button("Проверить звук",()=>send("test"),"test-button vf-outline"));
  n.append(el("span","","test-result"));return n;
}
function hotkey(){
  const b=button(info.key,()=>{
    b.textContent="Нажмите сочетание…";send("capture",true);b.dataset.waiting="true";
  });
  b.classList.add("key-capture");
  b.onblur=()=>{if(b.dataset.waiting){delete b.dataset.waiting;send("capture",false);b.textContent=info.key}};
  b.onkeydown=e=>{
    if(!b.dataset.waiting)return;
    e.preventDefault();e.stopPropagation();
    if(e.key==="Escape"){b.blur();return}
    if(e.repeat||["Control","Shift","Alt","Meta"].includes(e.key))return;
    const code=e.code.replace(/^(Key|Digit|Arrow)/,"").toLowerCase();
    const parts=[e.ctrlKey&&"ctrl",e.shiftKey&&"shift",e.altKey&&"alt",e.metaKey&&"windows",code].filter(Boolean);
    b.blur();set("hotkey",parts.join("+"));
  };
  return b;
}
function openModels(){
  if(dialog.open)dialog.close();
  view("settings");$("models").open=true;$("models").scrollIntoView({block:"start"});
}
$("engine").onclick=openModels;
function catalog(){
  const n=$("catalog"),installed=info.installed||[];
  n.replaceChildren(el("p","Диктовка работает локально. Загрузки с Hugging Face начинаются по вашей команде. Общий кэш доступен и в других версиях программы.","hint"));
  const descriptions={
    [giga4]:"Русский и английский · знаки препинания · CPU, INT8",
    [giga3]:"Русский · знаки препинания · CPU, INT8",
    tiny:"Минимум памяти · для пробы",base:"Короткие фразы · слабый ПК",small:"На каждый день · русский и английский",medium:"Подробная диктовка · высокая нагрузка","large-v3-turbo":"Ускоренная большая модель","large-v3":"Для высокой точности · требуется больше памяти"};
  let group="";
  for(const name of info.choices.whisper_model){
    const next=isGiga(name)?"GigaAM · Сбер":"Whisper · OpenAI";
    if(group!==next){
      group=next;n.append(el("h3",group));
      if(isGiga(name))n.append(el("p","Для диктовки по паузам без видеокарты. Локальные версии E2E RNN-T в формате ONNX от istupakov. Начните с v4.","hint"));
    }
    const ready=installed.includes(name),chosen=name===prefs.whisper_model;
    const block=el("div",undefined,"vf-setting"),label=el("span");
    label.append(el("strong",modelTitle(name)+" · "+models[name]),el("span",descriptions[name]));
    const actions=row();
    if(ready&&info.installing!==name){
      actions.append(el("span","На компьютере","vf-colored"));
      const select=button(chosen?"Выбрана":"Выбрать",()=>set("whisper_model",name));
      select.disabled=chosen;actions.append(select);
      if(chosen&&isGiga(name)){
        const repair=button("Проверить",()=>confirmAction("Проверить файлы "+modelTitle(name)+"?",
          "Проверка контрольных сумм. При повреждении программа повторно загрузит нужные файлы с Hugging Face.",
          "Проверить",()=>send("install",name)));
        repair.disabled=!!info.installing;actions.append(repair);
      }
    }else if(info.installing===name){
      actions.append(el("span","Загрузка…","vf-colored"),button("Остановить",()=>send("cancelInstall")));
    }else{
      const get=button("Установить",()=>confirmAction("Установить "+modelTitle(name)+"?",
        "Загрузка с Hugging Face займёт около "+models[name]+". Вы сможете выбрать модель после проверки файлов.",
        "Загрузить",()=>send("install",name)));
      get.disabled=!!info.installing;actions.append(get);
    }
    block.append(label,actions);n.append(block);
  }
  n.append(row(button("Обновить список",()=>send("checkModels")),button("Измерить скорость выбранной модели",()=>send("benchmark"))));
}
function options(){
  const opened=new Set(all("#vf-options details[open]").map(n=>n.id));
  const box=$("options");box.replaceChildren();
  function details(id,label,...nodes){
    const d=el("details");d.id=id;d.open=opened.has(id);
    d.append(el("summary",label),...nodes);box.append(d);
  }
  catalog();
  const recommend=presets[info.preferred],giga=isGiga(info.planned);
  $("effective").textContent="Рекомендация для этого ПК — «"+recommend+"». "+info.threads+
    " потоков · "+(info.cpu?"CPU":"CUDA с проверкой")+" · "+modelTitle(info.planned)+(info.installed?.includes(info.planned)?" уже на компьютере":" · нужна загрузка "+models[info.planned]);
  if(giga)$("effective").textContent=modelTitle(info.planned)+" · "+gigaLanguage(info.planned)+" · CPU / INT8. Профили выше переключают на Whisper.";
  pressed("quality",giga?-1:info.choices.realtime_speed_profile.indexOf(prefs.realtime_speed_profile));
  const active=el("span","","hint");active.id="vf-engine-detail";
  const hold=prefs.trigger==="hold";
  const method=prefs.input_method==="type";
  const speed=prefs.realtime_speed_profile==="Быстрее";
  const cpu=prefs.inference_device==="cpu";
  const precision=[
    ["auto","Автоматически"],["int8_float32","INT8 + FP32"],["int8_float16","INT8 + FP16"],
    ["float16","FP16"],["int8","INT8"],["float32","FP32"]
  ].filter(([value])=>info.choices.compute_type.includes(value));
  const types={
    auto:"Сначала проверяет качество на тестовой записи. При сбое подбирает другой режим или использует CPU.",
    int8_float32:"Компактные веса и расчёты FP32. Попробуйте, если на NVIDIA вместо слов появляются повторы или пустые строки.",
    int8_float16:"Экономит видеопамять. Если тест речи не пройден, программа проверит INT8 + FP32.",
    float16:"Для совместимых NVIDIA. Требует больше памяти, чем INT8. При ошибках проверьте INT8 + FP32.",
    int8:"Подходит для CPU и слабых ПК. На NVIDIA библиотека может автоматически выбрать FP16.",
    float32:"Расчёты с полной точностью. Расход памяти выше. Для ежедневной работы обычно достаточно INT8."
  };
  box.append(el("h3","Микрофон и язык"),test(),
    el("p","Системный микрофон следует выбору Windows. Проверка длится до 5 секунд. Скажите обычную фразу и посмотрите на уровень. Звук не сохраняется.","hint"),
    giga?el("p",modelTitle(info.planned)+" · "+gigaLanguage(info.planned)+". Язык задаёт сама модель. Чтобы выбрать другой язык, переключитесь на Whisper.","hint"):
    setting("language","Язык речи",lang,"Для коротких русских фраз выберите «Русский». Используйте «Авто», если часто меняете язык."),
    el("h3","Ввод в другое окно"),
    row(el("strong","Горячая клавиша"),hotkey()),
    el("p","Нажмите кнопку с сочетанием и введите своё. Например, F9. Esc отменяет назначение. Избегайте сочетаний, занятых в ваших программах.","hint"),
    setting("trigger","Способ диктовки",[["toggle","Два нажатия"],["hold","Удерживать до конца фразы"]],
      hold?"Держите сочетание во время речи. После отпускания фраза будет обработана и вставлена целиком.":"Нажмите один раз для старта и ещё раз для остановки. Во время диктовки руки свободны."),
    setting("delivery","Когда вставлять",[["live","По паузам во время речи"],["phrase","Всю фразу после остановки"]],
      hold?"Этот выбор доступен в режиме «Два нажатия». При удержании вставка происходит после отпускания.":prefs.delivery==="live"?"Делайте короткие паузы между мыслями. Уже вставленные слова не переписываются.":"Подходит для коротких фраз с оговорками и списков. Дождитесь окончания обработки перед сменой окна."),
    setting("focus_policy","При смене окна или поля",[["pause","Пауза до возврата"],["follow","Следовать за курсором"],["draft","Продолжить в черновике"]],
      {pause:"Ввод приостановится, пока вы не вернётесь в исходное поле. Невставленные фразы можно скопировать вручную.",
       follow:"Новые фразы пойдут в выбранное поле. Переключайтесь во время паузы, чтобы предыдущая фраза успела вставиться.",
       draft:"После смены окна запись продолжится только в черновик. Для ввода в другое поле начните новую диктовку."}[prefs.focus_policy]),
    setting("input_method","Способ вставки",[["paste","Обычный · Ctrl + V"],["type","Печатать без буфера"]],
      method?"Для коротких строк. Не меняет буфер обмена. Если приложение игнорирует ввод или нужны переносы, выберите Ctrl + V.":"В стандартных полях Windows текст вводится напрямую. В остальных поле получает Ctrl + V, а фраза остаётся в буфере обмена Windows."),
    setting("history_days","История диктовок",storage,"Сохраняет на компьютере исходный и готовый текст без звука. Выключение прекращает добавление записей. Существующие можно удалить в «Истории»."));
  $("delivery").disabled=hold;
  details("advanced","Распознавание и скорость",
    row(button("Выбрать модель",openModels),el("span",modelTitle(info.planned),"hint")),
    ...(giga?[el("p","GigaAM использует процессор и INT8. Параметры CUDA, точности и быстрого декодирования сохранены для Whisper. Словарь замен работает после распознавания.","hint")]:[
    setting("inference_device","Устройство",[["auto","Автоматически"],["cpu","Процессор · CPU"],["cuda","Видеокарта · NVIDIA CUDA"]],
      cpu?"Распознавание на процессоре. Если текст отстаёт, выберите «Быстрее» и модель base.":"CUDA ускоряет распознавание на совместимых видеокартах NVIDIA. При неудачной проверке программа перейдёт на CPU. Фактический режим показан внизу окна."),
    setting("compute_type","Тип вычислений",precision,cpu&&prefs.compute_type!=="float32"?"На процессоре используется INT8. Режимы FP16 работают только на видеокарте.":types[prefs.compute_type]),
    setting("recognition_quality","Точность",info.choices.recognition_quality,"Модель сравнивает больше вариантов при высокой точности. Это дольше. Ручной выбор выключает быстрое декодирование.")]),
    setting("realtime_chunk_seconds","Интервал обработки",info.choices.realtime_chunk_seconds.map(v=>[v,v+" с"]),"Влияет на длину фрагментов в потоковом режиме. Меньше — чаще обновления. Больше — больше контекста. Фактическая граница зависит от пауз и профиля."),
    ...(giga?[]:[setting("realtime_fast_quality","Быстрое декодирование",null,"Проверяет один вариант фразы. Снижает нагрузку на слабом ПК, но может ошибаться в окончаниях. При включении имеет приоритет над точностью.")]),
    setting("use_vad_filter","Фильтр тишины",null,speed?"Пропускает участки без речи и уменьшает число выдуманных слов. Если теряются тихие слова, проверьте уровень микрофона.":"Отсекает фоновый шум. В профилях «Баланс» и «Точнее» всегда включён."),
    row(button("Измерить скорость",()=>send("benchmark")),active),el("p","Программа дважды распознаёт одну запись. Замер второго прохода исключает время загрузки модели.","hint"));
  details("writing","Текст и локальная обработка",
    setting("mode","Стиль по умолчанию",[...new Set([...info.profiles,prefs.mode])],"«Чистый текст» убирает речевой мусор. «Дословно» сохраняет формулировки модели. Для разных программ можно задать свой стиль ниже."),
    setting("insert_edited_text","Вставлять обработанный текст",null,"Применяет выбранный стиль, замены и шаблоны. Выключите для вставки исходного распознавания."),
    setting("self_correct","Исправлять оговорки о времени",null,"В черновике и цельной фразе «в пять, нет, в шесть» превращается в «в шесть». Вставленные ранее слова остаются на месте."),
    setting("deep_grammar","Грамматика LanguageTool",null,"Дополнительная проверка по кнопке «Обработать». Требуется Java, при первом использовании возможна загрузка языковых файлов."),
    setting("local_ai","Предпросмотр с Ollama",null,"Отправляет текст локальной службе на 127.0.0.1 только по кнопке «Локальный ИИ». Изменения можно проверить перед применением."),
    setting("ai_model","Модель Ollama",null,"Укажите точное имя уже установленной текстовой модели, например qwen3:4b. Модель распознавания речи выбирается отдельно."));
  $("ai_model").disabled=!prefs.local_ai;
  details("visual","Внешний вид и мини-панель",
    setting("theme","Оформление",[["auto","Как в Windows"],["light","Светлое"],["dark","Тёмное"]],"Автоматическая тема следует настройкам Windows."),
    setting("font_size","Размер текста",null,"Меняет шрифт черновика и результата только в ZeTer VoiceFlow."),
    setting("show_notifications","Показывать панель при записи",null,"Показывает время, уровень микрофона и цель ввода поверх рабочего окна."),
    setting("panel_size","Мини-панель",[["mini","Мини"],["compact","Компактная"],["wide","С последней фразой"]],"Мини занимает меньше места. Широкая показывает распознанный текст, который могут увидеть окружающие."),
    setting("panel_opacity","Непрозрачность",null,"Чем выше значение, тем меньше просвечивает фон под панелью."),
    setting("pinned","Поверх окон",null,"Удерживает мини-панель над другими приложениями. Перетащите её мышью в удобное место."),
    row(button("Сбросить положение",()=>send("center")),button("Показать панель",()=>send("panel"))));
  if(prefs.realtime_speed_profile!=="Быстрее"){
    $("use_vad_filter").checked=true;$("use_vad_filter").disabled=true;
  }
  box.append(setting("startup","Запускать с Windows",null,"После входа в Windows программа будет ждать горячую клавишу в трее. Запись сама не начинается.",info.startup),
    row(button("Пройти настройку заново",guide),el("span","Диагностика без текста диктовок и звука","hint")));
}
function guide(){
  const message="Для вашего ПК рекомендуем «"+presets[info.preferred]+"». Модель "+modelTitle(info.planned)+
    (info.installed?.includes(info.planned)?" уже установлена.":" при загрузке займёт около "+models[info.planned]+".");
  const close=()=>{dialog.close();set("onboarded",true)};
  modal("Добро пожаловать в ZeTer VoiceFlow",el("h3","1. Проверьте микрофон"),test(),
    el("h3","2. Выберите скорость"),el("p",message),button("Применить рекомендацию",()=>send("preset",info.preferred)),
    el("h3","3. Настройте горячую клавишу"),row(hotkey(),el("span","для ввода в другое окно","hint")),
    el("p","Поставьте курсор в нужное поле. "+(prefs.trigger==="hold"?"Удерживайте сочетание, пока говорите. Отпустите для вставки.":"Нажмите сочетание и говорите. "+(prefs.delivery==="live"?"Текст появляется по паузам. Повторное нажатие остановит запись.":"Нажмите повторно для вставки всей фразы."))+" Кнопка «Запись» оставит текст в черновике. При обычной вставке может использоваться буфер обмена."),
    row(button(info.installed&&!info.installed.includes(info.planned)?"Выбрать модель":"Перейти к диктовке",()=>{close();if(info.installed&&!info.installed.includes(info.planned))openModels();else view("dict")},"main-action"),button("Пропустить",close)));
  dialog.dataset.guide="true";
  dialog.onclose=()=>{delete dialog.dataset.guide;dialog.onclose=null;send("capture",false)};
}
function configure(data){
  const keepDraft=$("custom").value!==prefs.custom_terms&&!loadFirst;
  if(info.settings&&["whisper_model","compute_type","inference_device","realtime_fast_quality","recognition_quality"].some(k=>prefs[k]!==data.settings[k]))$("speed-result").hidden=true;
  info=data;prefs=data.settings;
  document.documentElement.style.colorScheme=prefs.theme==="auto"?"light dark":prefs.theme;
  $("theme-btn").querySelector("use").setAttribute("href",prefs.theme==="dark"?"#vf-sun":"#vf-theme-icon");
  $("design").style.setProperty("--vf-type",prefs.font_size+"px");
  fill($("mode"),[...new Set([...data.profiles,prefs.mode])],prefs.mode);
  fill($("mic-choice"),microphones(),prefs.microphone_label);
  $("mic-choice").title=prefs.microphone_label||"Микрофон по умолчанию";
  const fixed=isGiga(info.planned);
  fill($("lang"),fixed?[["auto",gigaLanguage(info.planned)]]:lang,fixed?"auto":prefs.language);
  $("lang").disabled=fixed;
  if(fixed&&info.planned===giga4)$("lang").selectedOptions[0].textContent="RU + EN";
  $("lang").title=fixed?"Язык определяет выбранная модель GigaAM":"Язык речи";
  const key=document.querySelector(".vf-key");
  key.replaceChildren(el("span",prefs.trigger==="hold"?"Удерживать":"В другое окно"));
  for(const part of data.key.split(/\s*\+\s*/))key.append(el("kbd",part==="Space"?"Пробел":part));
  $("ai").hidden=!prefs.local_ai;
  if(!keepDraft)$("custom").value=prefs.custom_terms;
  $("privacy").textContent=prefs.history_days===0?"Сохранение выключено. Ранее сохранённые тексты остаются до истечения их срока.":
    "Только текст на этом компьютере · "+storage.find(([v])=>v===prefs.history_days)[1];
  renderMap();commands();options();
  if(loadFirst&&!prefs.onboarded||dialog.open&&dialog.dataset.guide)guide();
  loadFirst=false;
}
bridge.addEventListener("message",({data})=>{
  if(data.settings)configure(data);
  if(data.needModel){openModels();toast("Установите "+modelTitle(data.needModel)+" или выберите другую модель.",true)}
  if(data.state){live=data.state;drawState()}
  if(data.notice)toast(data.notice,data.error);
  if(data.failed){failed=data.failed;failures()}
  if(data.document){
    if(data.reset){historyBack=[];historyNext=[]}else remember(editor.value);
    [raw.value,editor.value]=data.document;before=editor.value;revision=data.revision;
    canRestore=data.restore;styleView("clean");drawState();
  }
  if(data.append&&data.revision===revision){
    raw.value+=data.append[0];
    const stick=editor.selectionEnd===editor.value.length||editor!==document.activeElement;
    editor.setRangeText(data.append[1],editor.value.length,editor.value.length,"preserve");
    before=editor.value;
    if(stick)editor.scrollTop=editor.scrollHeight;
    if(tab==="diff")showDiff();count();
  }
  if(data.records)records(data);
  if(data.micResult)for(const n of all(".test-result"))n.textContent=data.micResult;
  if(data.benchmark!==undefined){
    const value="Запись "+(isGiga(info.planned)?"7,1 с":"5,3 с")+" распознана за "+data.benchmark+" мс";
    const result=$("speed-result");
    result.hidden=false;
    const seconds=isGiga(info.planned)?7.055:5.299;
    const ratio=data.benchmark/(seconds*1000);
    result.textContent=modelTitle(info.planned)+" · "+value+". "+(ratio>=1?"Распознавание отстаёт от речи. Попробуйте «Быстрее» или выберите меньшую модель.":ratio>0.45?"Подходит для диктовки с паузами. Для более быстрого отклика попробуйте base.":"Есть запас скорости для ввода по паузам.");
    result.dataset.model=info.planned;toast(value);
  }
  if(data.simulation)$("cmd-test").textContent=data.simulation;
  if(data.example!==undefined)$("dict-test").textContent=data.example;
  if(data.preview)confirmAction("Предпросмотр правок",data.preview,"Применить",()=>edit(data.preview));
});
$("feedback").onclick=()=>{send("dismiss");$("feedback").hidden=true};
count();send("ready");
