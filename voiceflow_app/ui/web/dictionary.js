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
