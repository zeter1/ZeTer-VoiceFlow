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
