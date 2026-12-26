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
