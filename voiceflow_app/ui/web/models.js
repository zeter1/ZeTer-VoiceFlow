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
