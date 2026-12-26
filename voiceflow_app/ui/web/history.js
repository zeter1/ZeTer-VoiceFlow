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
