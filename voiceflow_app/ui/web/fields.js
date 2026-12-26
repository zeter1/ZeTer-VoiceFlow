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
