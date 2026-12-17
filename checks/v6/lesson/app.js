"use strict";
const records = __DATA__;
const copy = {
  en: {
    title:"Where did this method make more errors?",
    intro:"A method called TF-IDF compares letter patterns to find a parallel inscription. Each mark below represents one recorded decision after filtering. Switch groups and compare errors among answers.",
    question:"Where is the error rate higher?",
    dedication:"Dedicatory inscriptions",funerary:"Funerary inscriptions",tie:"The rates are equal",
    sample:"Decisions after filtering",all:"All",d:"Dedicatory",f:"Funerary",
    hit:"Correct",err:"Wrong",omit:"Withheld",rate:"Errors among answers",
    yes:"Correct.",no:"Check both denominators.",
    why:"31 of 52 answers were wrong for dedications, compared with 11 of 60 for funerary texts. The overall rate hides that difference.",
    more:"Why exclude withheld answers?",note:"A withheld answer is neither an error nor a correct answer. Report coverage too. The method answered 112 out of 120 cases. The symbols are grouped by outcome and do not identify individual inscriptions.",
    review:"Review question for a colleague — could similar words appear in both types of text? Check an edition and cite its identifier before proposing a reading.",
    status:"Private exercise · Recorded V3 aggregates from selected EDH texts. No live AI, upload or tracking. External sources require a connection.",source:"Study and controls"
  },
  ru: {
    title:"Где метод ошибался чаще?",
    intro:"Метод TF-IDF ищет похожую надпись по сочетаниям букв. Каждый знак на схеме обозначает одно решение после отбора. Переключайте группы и сравнивайте долю ошибок среди ответов.",
    question:"В какой группе доля ошибок выше?",
    dedication:"Посвятительные надписи",funerary:"Погребальные надписи",tie:"Доли одинаковы",
    sample:"Решения после отбора",all:"Все",d:"Посвятительные",f:"Погребальные",
    hit:"Верно",err:"Ошибки",omit:"Без ответа",rate:"Ошибки среди ответов",
    yes:"Верно.",no:"Сравните оба знаменателя.",
    why:"В посвящениях ошибочны 31 из 52 ответов, в погребальных текстах — 11 из 60. По общей доле ошибок эту разницу легко пропустить.",
    more:"Почему пропуски считаются отдельно?",note:"При пропуске нет ни правильного, ни ошибочного ответа. Важно указать и охват. Метод дал ответ в 112 случаях из 120. Знаки сгруппированы по результату и не обозначают конкретные надписи.",
    review:"Вопрос для обсуждения с коллегой — могут ли одинаковые слова встречаться в обеих группах? Проверьте научное издание и укажите номер надписи, прежде чем предложить чтение.",
    status:"Закрытое упражнение · Сводные результаты V3 по выборке EDH. Нет онлайн-анализа, загрузки или отслеживания. Для внешних ссылок нужен интернет.",source:"Исследование и контрольные примеры"
  },
  uz: {
    title:"Usul qayerda ko‘proq xato qildi?",
    intro:"TF-IDF usuli harf birikmalari orqali o‘xshash bitikni izlaydi. Har bir belgi saralashdan keyingi bitta qarorni bildiradi. Guruhlarni almashtiring va javoblardagi xatolar ulushini solishtiring.",
    question:"Qaysi guruhda xatolar ulushi yuqori?",
    dedication:"Bag‘ishlov bitiklari",funerary:"Qabr bitiklari",tie:"Ulushlar teng",
    sample:"Saralashdan keyingi qarorlar",all:"Barchasi",d:"Bag‘ishlov",f:"Qabr",
    hit:"To‘g‘ri",err:"Xato",omit:"Javobsiz",rate:"Javoblardagi xatolar",
    yes:"To‘g‘ri.",no:"Har ikki kasrning maxrajini tekshiring.",
    why:"Bag‘ishlovlarda 52 javobdan 31 tasi, qabr bitiklarida esa 60 javobdan 11 tasi xato. Umumiy ko‘rsatkich bu farqni yashiradi.",
    more:"Nega javobsiz holatlar alohida sanaladi?",note:"Javobsiz holat to‘g‘ri yoki xato javob hisoblanmaydi. Qamrovni ham ko‘rsating. Usul 120 holatdan 112 tasiga javob berdi. Belgilar natijaga qarab guruhlangan, ular alohida bitiklarni ifodalamaydi.",
    review:"Hamkasbingiz bilan muhokama qiling. Ikkala guruhda ham bir xil so‘zlar uchrashi mumkinmi? O‘qish variantini taklif qilishdan oldin ilmiy nashrni tekshiring va bitik raqamini keltiring.",
    status:"Yopiq mashq · EDH tanlanmasi bo‘yicha V3 natijalari. Jonli tahlil, fayl yuklash va kuzatuv yo‘q. Tashqi havolalar uchun internet kerak.",source:"Tadqiqot va nazorat misollari"
  }
};
const el=id=>document.getElementById(id);
let lang="ru",group="all",answer="";
function show(){
  const t=copy[lang], {n,answered,wrong}=records[group];
  document.documentElement.lang=lang;
  document.title=t.title+" · Script Evidence Lab";
  for(const [key,value] of Object.entries(t)){
    if(el(key) && key!=="rate") el(key).textContent=value;
  }
  for(const button of document.querySelectorAll("button")){
    button.setAttribute("aria-pressed",String(button.lang===lang || button.id===group || (answer!=="" && button.id===answer)));
  }
  el("correct").textContent=answered-wrong;
  el("wrong").textContent=wrong;
  el("skip").textContent=n-answered;
  const rate=new Intl.NumberFormat(lang,{style:"percent",maximumFractionDigits:1}).format(wrong/answered);
  el("rate").textContent=t.rate+" · "+wrong+" / "+answered+" ("+rate+")";
  el("dots").replaceChildren(...Array.from({length:n},(_,i)=>{
    const mark=document.createElement("i");
    mark.className=i>=answered?"empty":i>=answered-wrong?"bad":"good";
    return mark;
  }));
  el("feedback").textContent=answer?(answer==="dedication"?t.yes:t.no)+" "+t.why:"";
}
for(const b of document.querySelectorAll("button")){
  b.addEventListener("click",()=>{
    if(b.lang) lang=b.lang;
    else if(b.closest(".tabs")) group=b.id;
    else answer=b.id;
    show();
  });
}
show();
