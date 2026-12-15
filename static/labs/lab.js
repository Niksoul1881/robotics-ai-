import {openJoin} from './join.js?v=studio1';
const $=id=>document.getElementById(id);
const labs=[
 ['fit','Регрессия',1,'grid-linear','Научи прямую'],
 ['join','SQL JOIN',2,'grid-sql','Внутри JOIN'],
 ['pandas','pandas',2,'grid-index','Пропавший час'],
 ['numpy','NumPy',2,'grid-index','Внутри MAE'],
 ['chart','Графики',2,'grid-charts','Где ошиблась модель?'],
 ['time','Утечка данных',3,'grid-audit','Что знал прогнозист?'],
 ['loop','Цикл Python',5,'station-pairs','Внутри цикла for']
];
const lessonURL=s=>'../applied-ml/engineer/'+s+'/';
const origin=new URLSearchParams(location.search).get('lesson');
if(origin&&/^[a-z0-9-]+$/.test(origin)){$('back').href=lessonURL(origin);$('back').textContent='← К занятию'}
const mint='#68f3d0',blue='#99cfff',dim='#adc2d4',gold='#ffda85',coral='#ff9869';
const fmt=x=>x==null?'—':Number(x.toFixed(3)).toLocaleString('ru-RU');
const hour=x=>String(x).padStart(2,'0')+':00';
const xs=(n,i)=>10+80*i/(n-1);
const button=(id,label,primary=false)=>`<button data-action="${id}" class="${primary?'primary':''}">${label}</button>`;
const slider=(id,title,min,max,step,v)=>`<label>${title}<output id="${id}Val">${fmt(v)}</output><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${v}"></label>`;
const check=(id,title,yes)=>`<label class="switch"><input type="checkbox" id="${id}" ${yes?'checked':''}>${title}</label>`;
let objects,html,svg,scene,top=false,clean,draw,act,drag,held,mode;
function key(x,y,w,h,c,main,sub='',id='',bar=false){
 objects.push([x,y,w,h,c,bar]);
 const tag=id?'button':'div';
 html+=`<${tag} class="key ${bar?'rod':''}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%;--ink:${c}" ${id?'data-action="'+id+'"':''}>${main}${sub!==''?'<em>'+sub+'</em>':''}</${tag}>`;
}
function text(x,y,t,c=dim){html+=`<div class="caption" style="left:${x}%;top:${y}%;--ink:${c}">${t}</div>`}
function path(d,c,flow=false,width=.38){
 svg+=`<path d="${d}" stroke="${c}" stroke-width="${width}" fill="none" stroke-linecap="round"/>`;
 if(flow)svg+=`<path class="pulse" d="${d}" stroke="white" stroke-width=".58" fill="none"/>`;
}
const line=(x,y,u,v,c,flow,w)=>path('M'+x+' '+y+' L'+u+' '+v,c,flow,w);
function dot(x,y,c){svg+=`<ellipse cx="${x}" cy="${y}" rx=".85" ry="1.2" fill="${c}"/>`}
function guide(i,n,title,desc,message,ok,summary,code){
 $('progress').innerHTML=Array.from({length:n},(_,j)=>'<i class="'+(j<=i?'lit':'')+'"></i>').join('');
 $('guide').innerHTML='<h2>'+(i===n-1?'Свободный режим':title)+'</h2><p>'+desc+'</p>';
 $('readout').className='message'+(ok?' ok':'');$('readout').textContent=message;
 $('summary').innerHTML=summary;
 const imports=['np.','pd.','plt.'].map((token,j)=>code.includes(token)?['import numpy as np','import pandas as pd','import matplotlib.pyplot as plt'][j]+'\n':'').join('');
 $('program').textContent=imports+code;
}
function controls(content){
 if($('handsOn').innerHTML!==content)$('handsOn').innerHTML=content;
}
function paint(){
 objects=[];html='';svg='';
 draw();
 $('overlay').innerHTML=html;$('traces').innerHTML=svg;
 scene?.render(objects,top);
}
function fit(){
 let a=.9,b=10,step=0,selected=3;
 const x=[80,84,88,92,96],y=[84,88,92,96,92];
 const snap=(v,max,k)=>Math.max(0,Math.min(max,Math.round(v*k)/k));
 const sync=()=>{$('a').value=a;$('b').value=b};
 controls(slider('a','Наклон a',0,1.2,.05,a)+slider('b','Сдвиг b',0,80,.2,b)+button('advance','Дальше →',true)+button('best','Показать минимум'));
 let fixed;
 drag=(id,v,first)=>{
  if(first){fixed={a,b};return}
  if(id==='move')b=snap(v-fixed.a*88,80,5);
  else{
   const center=fixed.b+fixed.a*88;
   a=snap((v-center)/8,1.2,20);b=snap(center-a*88,80,5);
  }
  sync();
 };
 act=id=>{
  if(id==='a'||id==='b'){a=+$('a').value;b=+$('b').value}
  if(id==='advance')step=Math.min(3,step+1);
  if(id==='best'){a=.6;b=37.6;sync();step=3}
  if(id.startsWith('point'))selected=+id.at(-1);
 };
 draw=()=>{
  const pred=x.map(v=>v*a+b),errors=pred.map((p,i)=>(p-y[i])**2),mse=errors.reduce((s,v)=>s+v,0)/5;
  $('aVal').textContent=fmt(a);$('bVal').textContent=fmt(b);
  $('handsOn').querySelector('[data-action=advance]').hidden=step===3;
  const X=i=>12+19*i,Y=v=>74-(v-66)*1.25;
  text(27,5,'● Факт через час, МВт',gold);text(74,5,'○ Прогноз, МВт',mint);
  for(const v of [70,80,90,100,110]){line(9,Y(v),92,Y(v),'#385970',false,.18);text(5,Y(v),v)}
  const clip=v=>Math.max(11,Math.min(73,Y(v)));
  const start=a?Math.max(0,Math.min(4,(66-pred[0])/(4*a))):0,end=a?Math.max(0,Math.min(4,(116-pred[0])/(4*a))):4;
  if(pred[4]>=66&&pred[0]<=116)line(X(start),clip(pred[0]+4*a*start),X(end),clip(pred[0]+4*a*end),mint,false,.55);
  x.forEach((v,i)=>{
   line(X(i),Y(y[i]),X(i),clip(pred[i]),i===selected?coral:gold,false,i===selected?.85:.34);
   dot(X(i),Y(y[i]),gold);dot(X(i),clip(pred[i]),mint);
   key(X(i),85,15,12,i===selected?gold:dim,v,'x · МВт','point'+i);
  });
  for(const [i,id,t] of [[2,'move','Передвинуть прямую'],[4,'turn','Изменить наклон']]){
   html+=`<button class="key grip" aria-label="${t}" title="${t}" data-grip="${id}" style="--ink:${mint};left:${X(i)}%;top:${clip(pred[i])}%"></button>`;
  }
  text(50,97,'Выбери x, чтобы разобрать его ошибку');
  const i=selected;
  guide(step,4,['Подними прямую','Поверни прямую','Откуда берётся MSE?'][step],
   ['Потяни среднее кольцо вверх. Прибавка к b поднимает все прогнозы одинаково. Попробуй попасть в золотые точки.','Потяни правое кольцо вверх или вниз. Прямая вращается вокруг середины. Посмотри, как расходятся прогнозы на краях.','Нажми на 92 МВт. Длина отрезка — величина промаха. Возводим пять промахов в квадрат и делим сумму на пять.','Попробуй получить 5,12 МВт². Меняй коэффициенты и проверяй отдельные точки.'][step],
   x[i]+' → '+fmt(pred[i])+' при факте '+y[i]+'. Квадрат ошибки ('+fmt(pred[i])+' − '+y[i]+')² = '+fmt(errors[i])+'.'+(pred[0]<66||pred[4]>116?' Часть прогнозов за границей шкалы. Используй ползунки.':''),mse<5.120001,
   'ŷ = '+fmt(a)+'x + '+fmt(b)+'　·　<b>MSE '+fmt(mse)+' МВт²</b>',
   `x = np.array([${x}])
y = np.array([${y}])
pred = ${a} * x + ${b}
print((pred - y) ** 2)
print(np.mean((pred - y) ** 2))`);
 };
}
function pandas(){
 let stage=0,cal=false,zero=false,k=1;
 act=id=>{
  if(id==='restore'){cal=true;stage=1}
  if(id==='fill'){zero=true;stage=2}
  if(id==='undo'){zero=false;stage=3}
  if(stage===3&&['calendar','zero','lag'].includes(id)){cal=$('calendar').checked;zero=$('zero').checked;k=+$('lag').value}
 };
 draw=()=>{
  if(stage<3)controls(button(['restore','fill','undo'][stage],['Вставить 08:00','Что если поставить 0?','Вернуть пропуск'][stage],true));
  else if(!$('calendar'))controls(check('calendar','Восстановить календарь',cal)+check('zero','Заполнить пропуски нулём',zero)+slider('lag','Сдвиг по строкам',1,3,1,k));
  if($('lagVal'))$('lagVal').textContent=k;
  const raw=[82,86,null,94,96],times=cal?[0,1,2,3,4]:[0,1,3,4],value=t=>raw[t]??(zero?0:null);
  text(50,5,'Показания датчика · МВт');
  text(50,69,'Прогноз из предыдущих строк');
  for(let t=0;t<5;t++){
   const j=times.indexOf(t),p=times[j-k],v=value(t),bad=t===2||p===2||t-p>1;
   const shade=bad?coral:mint;
   key(xs(5,t),22,16,16,t===2?coral:blue,t===2&&!cal?'∅':fmt(v),hour(6+t),t===2&&stage===0?'restore':'');
   if(j<0){text(50,35,'Нет строки',coral);continue}
   if(p!=null){
    const from=xs(5,p),to=xs(5,t);
    path(`M${from} 31 C${from} 51 ${to} 45 ${to} 60`,shade,true);
    if(t===3)text(to+6,40,(t-p)+' ч',shade);
   }
   key(xs(5,t),83,16,14,p==null?dim:shade,p==null?'—':fmt(value(p)),hour(t+6));
   if(p!=null)line(xs(5,t),60,xs(5,t),66,shade);
  }
  const ok=cal&&!zero&&k===1;
  guide(stage,4,['Найди скачок во времени','Пустое место тоже важно','Можно ли подставить ноль?'][stage],
   ['Посмотри, откуда взялся прогноз на 09:00. Нажми на пустую ячейку 08:00, чтобы вставить недостающую строку.','Теперь перед 09:00 стоит 08:00. В этот час датчик молчал. Проверь, что произойдёт при заполнении нулём.','У нас появился прогноз 0 МВт. Но показания 0 никогда не было. Верни пропуск.','Меняй длину сдвига, убирай и возвращай часы. Добейся прогноза строго на час вперёд без выдуманных показаний.'][stage],
   !cal?'Без 08:00 одна соседняя строка может быть старше на два часа.':zero?'Ноль добавил в ряд вымышленное измерение.':k!==1?'Горизонт теперь '+k+' ч.':'Ошибку можно проверить в 07:00 и 10:00. Для 08:00 нет факта, для 09:00 нет прогноза.',ok,
   '09:00　←　<b>'+(()=>{const t=times[times.indexOf(3)-k];return t==null?'нет строки':hour(6+t)+' · '+fmt(value(t))+' МВт'})()+'</b>',
   's = pd.Series([82, 86, 94, 96], index=[6, 7, 9, 10])'+(cal?'\ns = s.reindex(range(6, 11))':'')+(zero?'\ns = s.fillna(0)':'')+'\npred = s.shift('+k+')\nprint(pd.concat([s, pred], axis=1))');
 };
}
function numpy(){
 let stage=0,abs=false,missing=0;
 act=id=>{
  if(id==='next'){stage++;if(stage===2)abs=true;if(stage===3)missing=2}
  if(id==='abs')abs=$('abs').checked;
  if(id==='nan')missing=+$('nan').value;
 };
 draw=()=>{
  if(stage<3)controls(button('next',['Вычесть факт','Взять модуль','Исключить неполную пару'][stage],true));
  else if(!$('abs'))controls(check('abs','Взять модуль',true)+'<label>Пропуск<select id="nan"><option value="2">Убрать пару</option><option value="1">Подставить 0</option><option value="0">Оставить NaN</option></select></label>');
  const p=[82,86,missing===1?0:null,94],f=[86,84,94,96],d=p.map((v,i)=>v==null?null:v-f[i]),r=d.map(v=>v==null?null:abs?Math.abs(v):v),valid=r.filter(v=>v!=null);
  const mean=missing?fmt(valid.reduce((s,v)=>s+v,0)/valid.length):'NaN';
  text(50,5,'По одной паре на каждый час · МВт');
  p.forEach((v,i)=>{
   const x=14+i*24,c=i===2?coral:mint;
   key(x,19,19,14,blue,v??'NaN','прогноз');
   line(x,27,x,33,dim);key(x,41,19,14,dim,f[i],'факт');
   if(stage){
    line(x,49,x,58,c,true);key(x,66,19,13,c,r[i]??(missing===2?'×':'NaN'),abs?'|разность|':'разность');
    if(stage>=2&&(v!=null||missing===0))line(x,73,50,86,c,true);
   }
  });
  if(stage>=2)key(50,92,28,12,missing===2?mint:coral,mean,'среднее');
  const ok=abs&&missing===2;
  guide(stage,4,['Сопоставь часы','Почему знаки мешают?','Куда исчез ответ?'][stage],
   ['В каждой колонке сверху прогноз и под ним факт. Во втором часу получилось 86 вместо 84. Какой знак даст прогноз минус факт?','В первом часу получили −4, во втором +2. Если их сложить, ошибки частично погасят друг друга. Преврати каждую в расстояние.','NaN обозначает отсутствующее число. Обычное среднее с NaN тоже даст NaN. Удали третью пару целиком.','Переключай обработку пропуска и модуль. Попробуй получить ошибку 94 МВт в одной колонке и объяснить её происхождение.'][stage],
   !stage?'Вычитание производится отдельно для каждой позиции массива.':missing===1?'Подстановка 0 дала лишнюю ошибку в 94 МВт.':!abs?'Со знаком видно направление промаха. Для MAE нужен его модуль.':!missing?'Одно отсутствующее значение блокирует вычисление среднего.':'Остались три пары. (4 + 2 + 2) / 3 ≈ 2,667 МВт.',ok,
   stage>=2?(abs?'Среднее модулей':'Среднее со знаком')+'　·　<b>'+mean+'</b>':'<b>4 пары</b> · одна без прогноза',
   'p = np.array([82, 86, np.nan, 94])\ny = np.array([86, 84, 94, 96])'+(missing===2?'\nmask = ~np.isnan(p)\np, y = p[mask], y[mask]':missing===1?'\np = np.nan_to_num(p)':'')+(stage?'\nd = p - y':'')+(abs?'\nd = np.abs(d)':'')+(stage>=2?'\nprint(d.mean())':stage?'\nprint(d)':'\nprint(p, y)'));
 };
}
function chart(){
 let stage=0,signed=false,bars=false,spike=94,pick=-1;
 const p=[92,88,84,86,94,100];
 act=id=>{
  if(id==='diff'){signed=true;stage=1}
  if(id==='bars'){bars=true;stage=2}
  if(id.startsWith('h'))pick=+id.slice(1);
  if(id==='metric')signed=$('metric').checked;
  if(id==='kind')bars=$('kind').checked;
  if(id==='spike')spike=+$('spike').value;
 };
 draw=()=>{
  const f=[88,84,86,spike,100,98],d=p.map((v,i)=>v-f[i]),max=Math.max(...d.map(Math.abs)),ok=Math.abs(d[pick])===max;
  if(stage===2&&ok)stage=3;
  if(stage<2)controls(button(stage?'bars':'diff',stage?'Развернуть в столбцы':'Вычесть факт из прогноза',true));
  if(stage===2)controls('');
  if(stage===3&&!$('metric'))controls(check('metric','Показывать разность',true)+check('kind','Столбцы',true)+slider('spike','Факт в 09:00',82,110,1,spike));
  if($('spikeVal'))$('spikeVal').textContent=spike;
  const X=i=>13+15*i,Y=v=>signed?34-v*1.6:74-v*.54;
  text(29,5,signed?'↑ Завысили':'● Факт, МВт',mint);text(72,5,signed?'↓ Занизили':'● Прогноз, МВт',coral);
  for(const v of signed?[-24,-16,-8,0,8]:[0,30,60,90,120]){
   line(8,Y(v),96,Y(v),v?'#38536b':dim,false,.22);text(4,Y(v),v);
  }
  (signed?[d]:[f,p]).forEach((a,j)=>a.forEach((v,i)=>{
   const x=X(i)+(bars&&!signed?(j?2.6:-2.6):0),y=Y(v),color=j||signed&&v<0?coral:mint;
   if(bars&&v)key(x,(y+Y(0))/2,signed?7:4,Math.abs(y-Y(0)),color,'','','',true);
   else{if(i&&!bars)line(X(i-1),Y(a[i-1]),x,y,color,true);dot(x,y,color)}
   if(signed)text(x,y+(v<0?4:-4),v,color);
  }));
  d.forEach((v,i)=>key(X(i),89,12,12,pick===i?gold:dim,hour(i+6),'','h'+i));
  guide(stage,4,['Две линии рядом','Посмотри на знак','Найди большой промах'][stage],
   ['Линии часто идут рядом. Построй для каждого часа разность между прогнозом и фактом.','Чем дальше от нуля, тем сильнее ошибка. Замени линию столбцами, чтобы сравнить расстояния.','Нажми на час с самой большой ошибкой по модулю. Проверь обе стороны от нуля.','Измени факт в 09:00. Попробуй сделать так, чтобы самый большой промах пришёлся на другой час.'][stage],
   pick<0?'Нажми на время под графиком для разбора одной точки.':hour(pick+6)+' · '+p[pick]+' − '+f[pick]+' = '+d[pick]+' МВт. '+(ok?'Это максимальный промах.':'Есть промах сильнее.'),ok,
   signed?'Высота от нуля = <b>модуль ошибки</b>':'Нагрузка · <b>МВт</b>　/　время UTC',
   'h = np.arange(6, 12)\ny = np.array(['+f+'])\np = np.array(['+p+'])\n'+(signed?'plt.'+(bars?'bar':'plot')+'(h, p - y)\nplt.axhline(0, color="gray")':bars?'plt.bar(h - .2, y, .4)\nplt.bar(h + .2, p, .4)':'plt.plot(h, y)\nplt.plot(h, p)')+'\nplt.show()');
 };
}
function time(){
 let stage=0,t=9,late=true,pick=-1;
 act=id=>{
  if(id.startsWith('use'))pick=+id.slice(3);
  if(id==='forward'){stage=2;t=10;pick=-1}
  if(id==='late')late=$('late').checked;
  if(id==='now')t=+$('now').value;
 };
 draw=()=>{
  const arrived=[6,7,late?10:8,9,10],v=[82,86,90,94,96],valid=i=>i+6<t&&arrived[i]<=t,best=arrived.findLastIndex((_,i)=>valid(i)),ok=pick===best;
  if(stage===0&&ok)stage=1;
  if(stage===2&&ok)stage=3;
  if(stage===1)controls(button('forward','Перейти к 10:00',true));
  else if(stage<3)controls('');
  else if(!$('now'))controls(slider('now','Час решения',8,11,1,t)+check('late','Задержать замер 08:00 до 10:00',late));
  if($('nowVal'))$('nowVal').textContent=hour(t);
  const X=h=>12+(h-6)*15;
  text(50,5,'Время измерения · нажми на час');
  for(const [a,b] of [[10,14],[31,46],[61,65],[79,88]])line(X(t),a,X(t),b,gold,false,.65);
  for(let h=6;h<=11;h++)text(X(h),92,hour(h),h===t?gold:dim);
  arrived.forEach((when,i)=>{
   const x=X(i+6),u=X(when),color=valid(i)?mint:coral;
   key(x,22,13,14,pick===i?gold:color,hour(6+i),valid(i)?v[i]+' МВт':'?','use'+i);
   const y=when===10&&i===2?54:72;
   path(`M${x} 30 V${y-11} H${u} V${y-6}`,color,valid(i));
   key(u,y,13,11,color,hour(when));
  });
  text(28,82,'Время получения');
  guide(stage,4,['Выбери доступный замер','Дождись следующего часа','Поздний пакет пришёл'][stage],
   ['В 09:00 берём только завершённые часы. Датчик за 08:00 опоздал до 10:00. Нажми на самый свежий доступный замер сверху.','В 09:00 доступны только 06:00 и 07:00. Переведи часы вперёд.','Теперь и 08:00, и 09:00 уже получены. Что свежее по времени измерения?','Перемещай линию решения, включай задержку и выбирай показание. Проверь, когда можно взять 08:00.'][stage],
   pick<0?'Проверь оба времени. Замер должен быть сделан раньше решения и получен не позже него.':!valid(pick)?pick+6>=t?'Этот час ещё не закончился.':'В этот момент запись ещё не пришла. Получится утечка из будущего.':ok?'Берём '+v[pick]+' МВт за '+hour(pick+6)+'.':'Запись доступна, но есть более свежая.',ok,
   'Решение <b>'+hour(t)+'</b>　→　прогноз на '+hour(t+1),
   'df = pd.DataFrame({\n "hour": [6,7,8,9,10],\n "received": ['+arrived+'],\n "mw": ['+v+']\n})\nknown = df[(df.hour < '+t+') & (df.received <= '+t+')]\nprint(known.sort_values("hour").iloc[-1].mw)');
 };
}
function loop(){
 const rows=[['north',6,-3],['south',6,14],['north',7,0],['south',8,11],['north',8,-2]];
 let stage=0,mode=0,index=0,trace=[],code;
 function build(){
  code=['points = []','for name, hour, x in rows:','    if '+['name == "north" and x != 0','name == "north"','True'][mode]+':','        points.append((hour, x))','print(points)'];
  trace=[];index=0;const points=[];
  const add=(i,line,t)=>trace.push({i,line,t,points:[...points]});
  add(-1,0,'Создан пустой список.');
  rows.forEach(([s,h,x],i)=>{
   add(i,1,'Взяли строку '+(i+1)+'. Переменные получили новые значения.');
   const yes=mode===2||s==='north'&&(mode===1||x!==0);
   add(i,2,yes?'True · переходим к append.':'False · пропускаем запись.'+(x===0?' Потеряли настоящий ноль.':''));
   if(yes){points.push('('+h+', '+x+')');add(i,3,'Пара добавлена в points.')}
  });
  add(4,4,['В списке нет 07:00. Условие x != 0 отбросило настоящий замер.','Все три измерения Севера на месте.','В список попали обе станции.'][mode]);
 }
 build();
 act=id=>{
  if(id==='step')index++;if(id==='prev')index--;
  if(id==='end')index=trace.length-1;
  if(id==='fix'){mode=1;stage=2;build()}
  if(id==='condition'){mode=+$('condition').value;build()}
  index=Math.max(0,Math.min(index,trace.length-1));
  if(index===trace.length-1&&stage===0)stage=1;
  if(index===trace.length-1&&stage===2)stage=3;
 };
 draw=()=>{
  const r=trace[index],vals=rows[r.i]||['—','—','—'],end=index===trace.length-1;
  const lines=code.map((s,i)=>i===r.line?'▶ '+s:'  '+s);

  controls('<div class="row">'+button('prev','← Назад')+button('step','Шаг →',true)+button('end','До конца')+'</div>'+(stage===1?button('fix','Убрать проверку x ≠ 0',true):stage===3?'<label>Условие<select id="condition"><option value="0">Север без нулей</option><option value="1">Только Север</option><option value="2">Все станции</option></select></label>':''));
  if($('condition'))$('condition').value=mode;
  $('handsOn').querySelector('[data-action=prev]').disabled=!index;
  $('handsOn').querySelector('[data-action=step]').disabled=end;
  $('handsOn').querySelector('[data-action=end]').disabled=end;
  text(50,5,'rows · строки на входе');
  rows.forEach(([s,h,x],i)=>key(xs(5,i),18,16,15,i===r.i?gold:dim,s,h+':00 · '+x+'°'));
  if(r.i>=0&&r.line!==4)line(xs(5,r.i),26,50,37,gold,true);
  vals.forEach((v,i)=>key(23+27*i,46,22,16,mint,v,['name','hour','x'][i]));
  if(r.line===3)line(50,55,xs(5,r.points.length-1),73,mint,true);
  text(50,66,'points · '+r.points.length+' из 5');
  for(let i=0;i<5;i++)key(xs(5,i),82,16,14,r.points[i]?mint:dim,r.points[i]??'·');
  guide(stage,4,['Выполни цикл','Куда пропал ноль?','Повтори с исправлением'][stage],
   ['Нажимай «Шаг» и следи за тремя переменными. В points должны попасть все показания north, включая ноль.','Третья строка содержит 0 °C. Разреши все значения северной станции.','Пройди цикл ещё раз. Проверь, попадёт ли (7, 0) в список.','Меняй условие и сравнивай, какие пары попадают в points.'][stage],
   r.t,mode===1&&end,'Шаг '+(index+1)+' / '+trace.length+'　·　<b>'+lines[r.line].slice(2).trim()+'</b>',
   'rows = '+JSON.stringify(rows)+'\n'+code.join('\n'));
  $('trace').hidden=false;
  $('trace').innerHTML=code.map((s,i)=>i===r.line?'<mark>'+s+'</mark>':s).join('\n');
 };
}
const modes={fit,pandas,numpy,chart,time,loop};
function start(){
 clean?.();clean=null;held=null;drag=null;top=false;
 const i=Math.max(0,labs.findIndex(a=>a[0]===location.hash.slice(1)));
 const [id,name,week,lesson,title]=labs[i];
 mode=id;
 if(id==='join'){clean=openJoin();return}
 document.title=name+' · ML Engineer';
 $('menu').value=id;
 $('week').textContent='НЕДЕЛЯ '+week+'　/　'+(i+1)+' ИЗ 7';
 $('title').textContent=title;
 $('lesson').href=lessonURL(lesson);
 $('next').href=i===6?'../applied-ml/':'#'+labs[i+1][0];$('next').textContent=(i===6?'К программе':labs[i+1][1])+' →';
 $('trace').hidden=true;$('handsOn').replaceChildren();$('view').textContent='Вид сверху';
 $('source').open=id!=='loop';
 modes[id]();paint();
}
$('menu').innerHTML=labs.map(([id,n],i)=>'<option value="'+id+'">0'+(i+1)+' · '+n+'</option>').join('');
$('menu').onchange=e=>location.hash=e.target.value;
$('restart').onclick=start;
$('view').onclick=()=>{top=!top;$('view').textContent=top?'Перспектива':'Вид сверху';scene?.render(objects,top)};
$('handsOn').oninput=e=>{act(e.target.id);paint()};
document.querySelector('main').onclick=e=>{
 const b=e.target.closest('[data-action]');if(!b)return;
 const id=b.dataset.action;act(id);paint();
 if(!b.isConnected)document.querySelector('[data-action="'+id+'"]')?.focus({preventScroll:true});
};
const board=$('overlay');
board.onpointerdown=e=>{
 const id=e.target.dataset.grip;if(!id||!drag)return;
 e.preventDefault();board.setPointerCapture(e.pointerId);held={id,p:e.pointerId};
 drag(id,0,true);
};
board.onpointermove=e=>{
 if(!held||held.p!==e.pointerId)return;
 const r=board.getBoundingClientRect();
 drag(held.id,66+(74-(e.clientY-r.top)*100/r.height)/1.25,false);paint();
};
board.onlostpointercapture=()=>{held=null};
board.onkeydown=e=>{
 const id=e.target.dataset.grip;
 if(!id||!['ArrowUp','ArrowDown'].includes(e.key))return;
 e.preventDefault();const input=$(id==='move'?'b':'a');
 if(e.key==='ArrowUp')input.stepUp();else input.stepDown();
 act(input.id);paint();board.querySelector('[data-grip="'+id+'"]').focus({preventScroll:true});
};
window.onhashchange=()=>{start();window.scrollTo(0,0)};
start();
import('./panel.js').then(({panel})=>{
 scene=panel($('desk'));$('board').classList.add('ready');
 if(mode!=='join')scene.render(objects,top);
}).catch(()=>{$('view').hidden=true});
