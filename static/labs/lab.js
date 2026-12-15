const labs=[
 ['fit','Регрессия',1,'grid-linear','Научи прямую предсказывать нагрузку','Подбери наклон и сдвиг по пяти парам из урока. Уменьши средний квадрат ошибки до 5,12 МВт². Вертикальные отрезки показывают промахи.'],
 ['join','SQL JOIN',2,'grid-sql','Откуда взялись лишние строки?','Соедини показания с погодой. Сохрани все три измерения, исключи чужую станцию и оставь пропуск там, где погода неизвестна. Нажми на строку слева, чтобы проследить её путь.'],
 ['pandas','pandas',2,'grid-index','Предыдущая строка или прошлый час?','Верни пропущенный час и получи прогноз ровно на час вперёд. Не подменяй отсутствие измерения нулём.'],
 ['numpy','NumPy',2,'grid-index','Как массив превращается в MAE','Пройди от двух массивов до средней абсолютной ошибки. Проверь, что изменится, если убрать модуль или заменить пропуск нулём.'],
 ['chart','Графики',2,'grid-charts','Где прогноз промахнулся сильнее всего?','Собери график ошибки со знаком. Выбери тип графика, затем нажми на час с самым большим промахом по модулю.'],
 ['time','Утечка данных',3,'grid-audit','Какие данные уже были у модели?','Прогноз выпускают в начале часа. У каждого показания есть время события и время получения. Найди самый свежий доступный факт. Затем сдвинь время решения.'],
 ['loop','Цикл Python',5,'station-pairs','Что меняется при каждом шаге for?','Выполняй программу по строкам. Найди условие, которое теряет нулевую температуру. Исправь его и собери все три показания северной станции.']
];
const $=id=>document.getElementById(id);
const fmt=x=>x==null?'—':Number(x.toFixed(3)).toLocaleString('ru-RU');
const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
const hour=h=>String(h).padStart(2,'0')+':00';
const mint='#77f2d5',orange='#ffb378';
const range=(id,title,min,max,value,step=1)=>`<label class="range">${title}<output id="${id}Val"></output><input aria-label="${title}" id="${id}" type="range" min="${min}" max="${max}" step="${step}" value="${value}"></label>`;
const slider=id=>{const v=+$(id).value;$(id+'Val').textContent=fmt(v);return v};
const select=(id,title,items)=>`<label>${title}<select id="${id}">${items.map(t=>'<option>'+t+'</option>').join('')}</select></label>`;
const check=(id,title,yes=false)=>`<label><input id="${id}" type="checkbox" ${yes?'checked':''}>${title}</label>`;
const btn=(id,t)=>`<button id="${id}">${t}</button>`;
const table=(heads,rows,cls=()=> '')=>'<table><thead><tr>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr class="'+cls(i)+'">'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const cells=(a,c=()=>'',labels=[])=>'<div class="cells">'+a.map((v,i)=>`<div class="${c(i)}"><small>${labels[i]??i}</small>${v??'—'}</div>`).join('')+'</div>';
function show(html,code,msg,ok){
 const imports=[];
 if(code.includes('np.'))imports.push('import numpy as np');
 if(code.includes('pd.'))imports.push('import pandas as pd');
 if(code.includes('plt.'))imports.push('import matplotlib.pyplot as plt');
 if(imports.length)code=imports.join('\n')+'\n\n'+code;
 $('scene').innerHTML=html;document.querySelector('pre').textContent=code;
 $('result').textContent=msg;$('result').className=ok?'ok':'';
}
const line=(x,y,u,v,c,w=2)=>`<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${c}" stroke-width="${w}"/>`;
const dot=(x,y,c)=>`<circle cx="${x}" cy="${y}" r="5" fill="${c}"/>`;
const label=(x,y,t)=>`<text x="${x}" y="${y}" text-anchor="middle" fill="#c1d6e5" font-size="16">${t}</text>`;
function graph(ticks,xs,X,Y,marks,desc){
 return `<svg viewBox="0 0 510 262" role="img" aria-label="${desc}">${ticks.map(v=>line(43,Y(v),485,Y(v),v===0?'#99afbd':'#365164',1)+label(21,Y(v)+5,v)).join('')}${xs.map((v,i)=>label(X(i),254,v)).join('')}${marks}</svg>`;
}
function fit(){
 $('controls').innerHTML=range('a','Наклон a',0,1.2,.9,.05)+range('b','Сдвиг b',0,80,10,.2)+btn('best','Показать минимум');
 $('best').onclick=()=>{$('a').value=.6;$('b').value=37.6;draw()};
 function draw(){
  const a=slider('a'),b=slider('b'),x=[80,84,88,92,96],y=[84,88,92,96,92],p=x.map(v=>a*v+b),loss=avg(p.map((v,i)=>(v-y[i])**2));
  const X=i=>54+i*105,lo=Math.min(76,Math.floor(p[0]/10)*10),hi=Math.max(104,Math.ceil(p[4]/10)*10),Y=v=>228-206*(v-lo)/(hi-lo);
  const marks=line(X(0),Y(p[0]),X(4),Y(p[4]),mint,3)+p.map((v,i)=>line(X(i),Y(v),X(i),Y(y[i]),orange,4)+dot(X(i),Y(v),mint)+dot(X(i),Y(y[i]),orange)).join('');
  show('<div class="between"><b>ŷ = '+fmt(a)+'x + '+fmt(b)+'</b><strong>MSE · '+fmt(loss)+' МВт²</strong></div>'+graph(Array.from({length:5},(_,i)=>+(lo+i*(hi-lo)/4).toFixed(1)),x,X,Y,marks,'Прогнозы '+p.map(fmt)+' и факты '+y)+'<span class="warn">● Факт через час</span>　<b>● Прогноз</b> · по горизонтали текущая мощность, МВт',
  `x = np.array([80, 84, 88, 92, 96])
y = np.array([84, 88, 92, 96, 92])
pred = ${a} * x + ${b}
mse = np.mean((pred - y) ** 2)`,
  'При 92 МВт получаем '+fmt(p[3])+' МВт. '+(loss<=5.120001?'Минимум найден. Последняя точка всё равно ниже прямой. Проверь модель на новых часах.':'Квадраты ошибок — '+p.map((v,i)=>fmt((v-y[i])**2)).join(' + ')+'. Раздели сумму на 5.'),loss<=5.120001);
 }return draw;
}
function join(){
 $('controls').innerHTML=select('join','Соединение',['INNER JOIN','LEFT JOIN'])+check('station','Учитывать станцию');
 let pick=0;
 const a=[['N',6,80],['S',6,94],['N',7,84]],b=[['N',6,-2],['S',6,4]];
 function draw(){
  const both=$('station').checked,left=$('join').selectedIndex,match=(r,s)=>r[1]===s[1]&&(!both||r[0]===s[0]);
  const out=a.flatMap((r,i)=>{const pairs=b.filter(s=>match(r,s));return (pairs.length?pairs:left?[null]:[]).map(s=>[i,...r,s?.[0]??'NULL',s?.[2]??'NULL'])});
  const inputs=table(['ID','Ст.','Час','МВт'],a.map((r,i)=>[btn('pick'+i,i+1),...r]),i=>i===pick?'on':'');
  show('<div class="cols"><div>Мощность · p'+inputs+'</div><div>Погода · w'+table(['Ст.','Час','°C'],b,i=>match(a[pick],b[i])?'on':'')+'</div></div><b>3 → '+out.length+' строк</b> · из выбранной строки вышло '+out.filter(r=>r[0]===pick).length+table(['ID','Ст. p','Час','МВт','Ст. w','°C'],out.map(([i,...r])=>[i+1,...r]),i=>out[i][4]!=='NULL'&&out[i][1]!==out[i][4]?'hot':out[i][0]===pick?'on':''),
  `WITH power(id, station, hour, mw) AS (
  VALUES (1,'N',6,80), (2,'S',6,94), (3,'N',7,84)
), weather(station, hour, temp) AS (
  VALUES ('N',6,-2), ('S',6,4)
)
SELECT p.id, p.station, p.hour, p.mw, w.station, w.temp
FROM power p ${$('join').value} weather w
ON p.hour = w.hour${both?' AND p.station = w.station':''}
ORDER BY p.id, w.station;`,
  !both?'В 06:00 две станции. Один час даёт четыре пары, две из них чужие.':!left?'Чужих пар нет, но пропала строка 3. Для неё нет погоды.':'У каждого измерения одна строка. NULL означает, что температуру не прислали.',both&&left);
  a.forEach((_,i)=>$('pick'+i).onclick=()=>{pick=i;draw();$('pick'+i).focus({preventScroll:true})});
 }return draw;
}
function pandas(){
 $('controls').innerHTML=check('calendar','Восстановить часы')+check('zero','Заполнить пустоты нулём')+range('lag','Сдвиг в строках',1,3,1);
 return ()=>{
  const cal=$('calendar').checked,z=$('zero').checked,k=slider('lag');
  const times=cal?[6,7,8,9,10]:[6,7,9,10],raw=[82,86,null,94,96],v=times.map(h=>raw[h-6]??(z?0:null));
  const rows=times.map((h,i)=>[hour(h),fmt(v[i]),i<k?'—':hour(times[i-k]),fmt(v[i-k]),v[i-k]==null||v[i]==null?'—':fmt(Math.abs(v[i]-v[i-k]))]);
  const ok=cal&&!z&&k===1;
  show('Показания по времени · МВт'+cells(raw,i=>i===2?'hot':'',[6,7,8,9,10].map(hour))+'<b>После обработки</b>'+table(['Час','Факт','Откуда','Прогноз','|Δ|'],rows,i=>times[i]===9?(ok?'on':'hot'):''),
  's = pd.Series([82, 86, 94, 96], index=[6, 7, 9, 10])'+(cal?'\ns = s.reindex(range(6, 11))':'')+(z?'\ns = s.fillna(0)':'')+'\npred = s.shift('+k+')\nerror = (pred - s).abs()',
  !cal?'Без 08:00 сдвиг на одну строку перескакивает с 07:00 на 09:00.':z?'Датчик молчал. Ноль создаёт вымышленное падение и скачок.':k!==1?'Теперь строки идут по часам. Нужен горизонт в один час.':'В 09:00 прогноз отсутствует. Оценить можно только 07:00 и 10:00. Их ошибки равны 4 и 2 МВт.',ok);
 };
}
function numpy(){
 $('controls').innerHTML=check('abs','Взять модуль')+select('nan','Пропуск',['Оставить NaN','Заменить нулём','Исключить пару'])+range('step','Шаг вычисления',1,3,1);
 return ()=>{
  const abs=$('abs').checked,n=$('nan').selectedIndex,step=slider('step'),pred=[82,86,null,94],fact=[86,84,94,96];
  const d=pred.map((p,i)=>p==null&&n!==1?null:(p??0)-fact[i]),v=d.map(x=>x!=null&&abs?Math.abs(x):x),valid=v.filter(x=>x!=null);
  const mean=n?fmt(avg(valid)):'NaN',ok=step===3&&abs&&n===2;
  const shade=i=>i===2?'hot':'',arr=a=>cells(a.map(x=>x??(n===2?'×':'NaN')),shade);
  show('Прогноз · МВт'+arr(pred.map(x=>x??(n===1?0:null)))+'Факт · МВт'+arr(fact)+'① Прогноз − факт'+arr(d)+(step>=2?(abs?'② Модуль':'② Оставили знак')+arr(v):'')+(step===3?'<b>③ Среднее · '+(n?'('+valid.join(' + ')+') / '+valid.length+' = ':'')+mean+'</b>':''),
  'p = np.array([82, 86, np.nan, 94])\ny = np.array([86, 84, 94, 96])'+(n===1?'\np = np.nan_to_num(p)':n===2?'\nmask = ~np.isnan(p)\np, y = p[mask], y[mask]':'')+'\nd = p - y'+(step>=2&&abs?'\nd = np.abs(d)':'')+(step===3?'\nprint(d.mean())':''),
  step<3?'Продвинь шаг вычисления. Каждая колонка соответствует одной паре.':!n?'Один NaN делает результат обычного mean неопределённым.':n===1?'Вместо пропуска возникла ошибка в 94 МВт.':!abs?'Ошибки с разными знаками компенсируют друг друга.':'MAE равна 8 / 3 ≈ 2,667 МВт. В расчёте три пары из четырёх.',ok);
 };
}
function chart(){
 $('controls').innerHTML=select('metric','Показать',['Факт и прогноз','Прогноз − факт'])+select('kind','Форма',['Линии','Столбцы'])+range('spike','Факт в 09:00',82,110,94);
 let pick=-1;
 function draw(){
  const signed=$('metric').selectedIndex,bars=$('kind').selectedIndex,f=[88,84,86,slider('spike'),100,98],p=[92,88,84,86,94,100],d=p.map((v,i)=>v-f[i]),series=signed?[d]:[f,p];
  const X=i=>66+78*i,Y=v=>signed?103-v*5:230-v*1.85;
  const marks=series.map((arr,j)=>arr.map((v,i)=>{
   const x=X(i)+(bars&&!signed?(j?9:-9):0),y=Y(v),color=j||signed&&v<0?orange:mint;
   return bars?line(x,Y(0),x,y,color,signed?34:16):(i?line(X(i-1),Y(arr[i-1]),x,y,j?orange:mint):'')+dot(x,y,color);
  }).join('')).join('');
  const largest=Math.max(...d.map(Math.abs)),ok=signed&&Math.abs(d[pick])===largest;
  show((signed?'<b>Выше нуля · завысили</b>　<span class="warn">Ниже · занизили</span>':'<b>Факт</b>　<span class="warn">Прогноз</span>')+' · МВт'+graph(signed?[-24,-16,-8,0,8,16]:[0,30,60,90,120],d.map((_,i)=>hour(i+6)),X,Y,marks,'По часам '+series.map(s=>s.join(', ')).join(' и '))+'<div class="cells">'+d.map((v,i)=>`<button id="h${i}" aria-pressed="${pick===i}"><small>${hour(i+6)}</small>${signed?v:'?'}</button>`).join('')+'</div>',
  'h = np.arange(6, 12)\ny = np.array(['+f.join(', ')+'])\np = np.array(['+p.join(', ')+'])\n'+(signed?'plt.'+(bars?'bar':'plot')+'(h, p - y)\nplt.axhline(0, color="gray")':bars?'plt.bar(h - .2, y, .4)\nplt.bar(h + .2, p, .4)':'plt.plot(h, y)\nplt.plot(h, p)')+'\nplt.show()',
  !signed?'Переключись на разность. Две близкие линии могут скрыть большой промах.':pick<0?'Сравни расстояния до нуля в обе стороны.':hour(pick+6)+' · '+p[pick]+' − '+f[pick]+' = '+d[pick]+' МВт. '+(ok?'Это максимальный промах по модулю. Измени факт в 09:00 и проверь снова.':'Есть час с большим расстоянием до нуля.'),ok);
  d.forEach((_,i)=>$('h'+i).onclick=()=>{pick=i;draw();$('h'+i).focus({preventScroll:true})});
 }return draw;
}
function time(){
 $('controls').innerHTML=range('now','Час решения',8,11,9)+check('late','Задержать 08:00 до 10:00',true);
 let pick=2;
 function draw(){
  const t=slider('now'),arrival=[6,7,$('late').checked?10:8,9,10],values=[82,86,90,94,96];
  const valid=i=>arrival[i]<=t&&i+6<t,best=arrival.findLastIndex((_,i)=>valid(i));
  show('<b>Решение в '+hour(t)+' · прогноз на '+hour(t+1)+'</b>'+cells(values.map((v,i)=>valid(i)?v:'?'),i=>!valid(i)?'hot':i===pick?'on':'',values.map((_,i)=>hour(6+i)))+
  table(['Измерено','Получено','Доступно','Взять'],arrival.map((a,i)=>[hour(6+i),hour(a),valid(i)?'да':'нет',btn('use'+i,i===pick?'Выбрано':'Выбрать')]),i=>i===pick?valid(i)?'on':'hot':''),
  'df = pd.DataFrame({\n    "hour": [6, 7, 8, 9, 10],\n    "received": ['+arrival.join(', ')+'],\n    "mw": ['+values.join(', ')+']\n})\nknown = df[(df.hour < '+t+') & (df.received <= '+t+')]\nlatest = known.sort_values("hour").iloc[-1]\npred = latest.mw\nprint(pred)',
  !valid(pick)?(pick+6>=t?'Берём только завершённые часы.':'Замер уже был, но пришёл после решения. Использовать его сейчас — утечка.') :pick!==best?'Это значение доступно, но есть более позднее измерение.':'Можно повторить '+values[pick]+' МВт за '+hour(pick+6)+'. Важны и час измерения, и момент получения.',pick===best);
  arrival.forEach((_,i)=>$('use'+i).onclick=()=>{pick=i;draw();$('use'+i).focus({preventScroll:true})});
 }return draw;
}
function loop(){
 $('controls').innerHTML=select('condition','Условие',['north и x ≠ 0','Только north','Все станции'])+btn('prev','← Назад')+btn('step','Шаг →')+btn('end','До конца');
 $('step').className='primary';
 let cursor=0,last=-1;
 function draw(){
  const mode=$('condition').selectedIndex;
  if(mode!==last){last=mode;cursor=0}
  const rows=[['north',6,-3],['south',6,14],['north',7,0],['south',8,11],['north',8,-2]];
  const cond=['name == "north" and x != 0','name == "north"','True'][mode];
  const code=['points = []','for name, hour, x in rows:','    if '+cond+':','        points.append((hour, x))','print(points)'];
  const points=[],trace=[{i:-1,line:0,points:[],text:'Создали пустой список.'}];
  rows.forEach(([s,h,x],i)=>{
    const add=(line,text)=>trace.push({i,line,points:[...points],text});
    add(1,'Взяли строку '+(i+1)+' и присвоили три переменные.');
    const pass=mode===2||s==='north'&&(mode===1||x!==0);
    add(2,pass?'True · следующим выполнится append.':'False · переходим к следующей строке.'+(x===0?' Потеряли настоящий ноль.':''));
    if(pass){points.push('('+h+', '+x+')');add(3,'В список добавлена пара '+points.at(-1)+'.')}
  });
  trace.push({i:4,line:4,points,text:['Пропало значение за 07:00. Убери проверку x ≠ 0.','Собраны три измерения. Изменения равны +3 и −2 °C.','Смешались данные двух станций.'][mode]});
  const state=trace[cursor],r=rows[state.i]||['—','—','—'];
  $('prev').disabled=!cursor;$('step').disabled=$('end').disabled=cursor===trace.length-1;
  $('prev').onclick=()=>{cursor--;draw()};$('step').onclick=()=>{cursor++;draw()};$('end').onclick=()=>{cursor=trace.length-1;draw()};
  show('rows · входные строки'+cells(rows.map(r=>r[2]),i=>i===state.i?'on':'',rows.map(r=>r[0]+' '+r[1]))+
  '<pre>'+code.map((s,i)=>i===state.line?'<mark>'+s+'</mark>':s).join('\n')+'</pre>Переменные'+cells(r,()=>'', ['name','hour','x'])+'<b>points = ['+state.points.join(', ')+']</b>',
  'rows = '+JSON.stringify(rows)+'\n'+code.join('\n'),'Шаг '+(cursor+1)+' / '+trace.length+' · '+state.text,mode===1&&state.line===4);
 }return draw;
}
const render={fit,join,pandas,numpy,chart,time,loop};
const origin=new URLSearchParams(location.search).get('lesson');
const lessonURL=s=>'../applied-ml/engineer/'+s+'/';
if(origin&&/^[a-z0-9-]+$/.test(origin)){$('back').href=lessonURL(origin);$('back').textContent='← К занятию'}
function start(){
 const i=Math.max(0,labs.findIndex(l=>l[0]===location.hash.slice(1)));
 const [id,name,week,lesson,title,task]=labs[i];
 $('list').innerHTML=labs.map(([key,text],j)=>`<a href="#${key}" ${i===j?'aria-current="page"':''}><span>0${j+1}</span>${text}</a>`).join('');
 $('week').textContent='НЕДЕЛЯ '+week+' · '+(i+1)+' / 7';
 document.title=name+' · Тренажёры ML';document.querySelector('h1').textContent=title;$('task').textContent=task;
 $('lesson').href=lessonURL(lesson);$('lesson').textContent='Читать урок ↗';
 $('next').href=i===6?'../applied-ml/':'#'+labs[i+1][0];$('next').textContent=(i===6?'Обзор курса':labs[i+1][1])+' →';
 const draw=render[id]();
 $('controls').oninput=draw;draw();
}
window.onhashchange=()=>{start();window.scrollTo(0,0)};
$('restart').onclick=start;
start();
