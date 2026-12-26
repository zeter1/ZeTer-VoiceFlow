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
