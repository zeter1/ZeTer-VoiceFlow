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
