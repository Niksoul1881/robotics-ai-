const power=[['Север',6,80],['Юг',6,94],['Север',7,84]];
const weather=[['Север',6,'−2'],['Юг',6,'+4']];
const $=id=>document.getElementById(id);
const clock=h=>'0'+h+':00';
const tag=(name,h,v)=>`<strong>${name}</strong><span>${clock(h)} · ${v}</span>`;
const keys=(both,left)=>`SELECT p.mw, w.temp
FROM power p
${left?'LEFT':'INNER'} JOIN weather w
ON p.hour = w.hour${both?'\nAND p.station = w.station':''}`;
export function openJoin(){
 const main=document.querySelector('main');
 const el=document.createElement('div');
 el.className='joinLab';
 el.innerHTML=`<div class="bay">
 <div class="railTop"><a href="#fit">← Все тренажёры</a><button id="replay">↻ Повтор пути</button><button id="tilt">Вид сверху</button></div>
 <div class="machine"><canvas id="conveyor" aria-hidden="true"></canvas>
 <svg id="paths" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"></svg>
 <div id="parts"></div></div>
 <div class="railBottom"><div><i></i> Совпадение</div><div><i></i> Чужая станция</div><div><i></i> Нет погоды</div></div>
 </div>
 <aside><div class="between"><small>SQL　/　НЕДЕЛЯ 2</small><button id="resetJoin">↺ Заново</button></div>
 <h1>Внутри JOIN</h1>
 <div id="joinProgress"></div>
 <div id="joinGuide" aria-live="polite"></div>
 <div id="choices"></div>
 <div id="settings"><small>УСЛОВИЯ СОЕДИНЕНИЯ</small>
 <label><input id="station" type="checkbox"> Совпадают и час, и станция</label>
 <label><input id="left" type="checkbox"> Сохранить строки без пары</label></div>
 <pre id="query"></pre>
 <details><summary>Запустить у себя · SQLite</summary><pre id="fullSQL"></pre></details>
 <details><summary id="total"></summary><div id="allRows"></div></details>
 <footer class="between"><a href="../applied-ml/engineer/grid-sql/">Урок SQL ↗</a><a href="#pandas">Дальше · pandas →</a></footer>
 </aside>`;
 main.hidden=true;main.after(el);
 document.title='Внутри JOIN · ML Engineer';
 let step=0,pick=0,reveal=false,note='',view,closed=false,top=false;
 const positions=[[15,23],[15,50],[15,77],[50,35],[50,65],[85,35],[85,65],[85,50]];
 const node=(i,body,cls='',disabled=false)=>`<button data-node="${i}" style="left:${positions[i][0]}%;top:${positions[i][1]}%" class="token ${cls}" ${disabled?'disabled':''}>${body}</button>`;
 const action=(n,title)=>`<button data-act="${n}">${title}</button>`;
 function draw(){
  const both=$('station').checked,left=$('left').checked;
  const pairs=r=>weather.map((w,j)=>w[1]===r[1]&&(!both||w[0]===r[0])?j:-1).filter(j=>j>=0);
  const rows=power.flatMap((r,i)=>{
   const hits=pairs(r);
   return (hits.length?hits:left?[null]:[]).map(j=>({i,j}));
  });
  const a=power[pick],hits=pairs(a),current=rows.filter(r=>r.i===pick);
  const cls=j=>j==null?'empty':weather[j][0]===a[0]?'good':'wrong';
  const lines=[],nodes=[];
  let html=['Мощность','Погода','Результат'].map((v,i)=>`<div class="rack" style="left:${15+i*35}%">${v}</div>`).join('');
  power.forEach(([s,h,v],i)=>{
   html+=node(i,tag(s,h,v+' МВт'),i===pick?'selected':'');nodes.push([i,i===pick?'selected':'idle']);
  });
  weather.forEach(([s,h,v],j)=>{
   const color=reveal&&hits.includes(j)?cls(j):'idle';
   html+=node(j+3,tag(s,h,v+' °C'),color,true);nodes.push([j+3,color]);
  });
  if(reveal&&current.length){
   current.forEach(({j})=>{
    const dst=j==null?7:5+j,color=cls(j);
    const label=j==null?'NULL':weather[j][1]===a[1]?weather[j][2]+' °C':'';
    html+=node(dst,`<strong>${a[2]} МВт</strong><span>${label}</span>`,color,true);
    nodes.push([dst,color]);
    if(j==null)lines.push([pick,7,color]);
    else lines.push([pick,j+3,color],[j+3,dst,color]);
   });
  }else{
   html+=node(7,reveal?'<strong>0 строк</strong><span>Нет пары</span>':'<strong>?</strong><span>Сколько строк?</span>','empty',true);nodes.push([7,'empty']);
  }
  $('parts').innerHTML=html;
  $('paths').innerHTML=lines.map(([s,e,c])=>{
   const [x,y]=positions[s],[u,v]=positions[e],m=(x+u)/2;
   if(c==='empty')return '<path class="empty" d="M15,77 H27 C33,77 32,50 37,50 H85"/>';
   return `<path class="${c}" d="M${x},${y} C${m},${y} ${m},${v} ${u},${v}"/>`;
  }).join('');
  view?.render(nodes,lines,top);
  $('query').textContent=keys(both,left);
  $('replay').hidden=!view||!lines.length||matchMedia('(prefers-reduced-motion: reduce)').matches;
  $('fullSQL').textContent=`WITH power(id, station, hour, mw) AS (
  VALUES (1,'Север',6,80), (2,'Юг',6,94), (3,'Север',7,84)
), weather(station, hour, temp) AS (
  VALUES ('Север',6,-2), ('Юг',6,4)
)
${keys(both,left)}
ORDER BY p.id, w.station;`;
  $('total').textContent='Вся таблица · 3 → '+rows.length+' '+(rows.length===5?'строк':'строки');
  $('allRows').innerHTML='<table><tr><th>Откуда</th><th>МВт</th><th>Погода</th><th>°C</th></tr>'+rows.map(({i,j})=>`<tr class="${i===pick?'on':''}"><td>${power[i][0]} ${clock(power[i][1])}</td><td>${power[i][2]}</td><td>${weather[j]?.[0]??'—'}</td><td>${weather[j]?.[2]??'NULL'}</td></tr>`).join('')+'</table>';
  $('joinProgress').innerHTML=Array.from({length:5},(_,i)=>'<i class="'+(step>=i?'lit':'')+'"></i>').join('');
  const tasks=[
   ['Сколько строк получится?','На Севере в 06:00 измерили 80 МВт. В таблице погоды в этот час есть Север и Юг. SQL пока сравнивает только час.',[0,1,2].map(n=>action(n,n+' '+['строк','строка','строки'][n])).join('')],
   ['Одно показание раздвоилось','Обе записи подходят по времени. Так к северным 80 МВт попали и северные −2 °C, и южные +4 °C. Как убрать чужую погоду?',action('key','Сравнивать ещё и станцию')],
   ['Осталась одна пара','Час и станция совпали только у одной записи. Теперь проверь третье показание. Нажми «Север 07:00» на схеме.',action('third','Взять Север · 07:00')],
   ['Куда делись 84 МВт?','В 07:00 нет сводки погоды. INNER JOIN оставляет только совпавшие пары. Как сохранить измерение, не выдумывая температуру?',action('keep','Сохранить без пары · LEFT JOIN')],
   ['Проверь другие варианты','Выбирай показания слева и меняй условия ниже. Смотри, как меняется запрос и сколько строк выходит из одного измерения.','']
  ];
  const [title,text,buttons]=tasks[step];
  const verdict=current.length===0?'Строка пропала. INNER JOIN требует пару.':!hits.length?'84 МВт сохранены. NULL означает, что температура неизвестна.':hits.length===2?'Один час совпал дважды. Одна из температур чужая.':'Час и станция совпали. Получилась одна строка.';
  $('joinGuide').innerHTML='<h2>'+title+'</h2><p>'+text+'</p>'+(note||step===4?'<div class="message">'+(note||verdict)+'</div>':'');
  $('choices').innerHTML=buttons;
  $('settings').hidden=step!==4;
  $('total').parentElement.hidden=!reveal;
 }
 function reset(){step=0;pick=0;reveal=false;note='';$('station').checked=$('left').checked=false;draw()}
 $('resetJoin').onclick=reset;
 $('replay').onclick=draw;
 $('tilt').onclick=()=>{top=!top;$('tilt').textContent=top?'Перспектива':'Вид сверху';draw()};
 $('settings').onchange=()=>{note='';draw()};
 $('parts').onclick=e=>{
  const b=e.target.closest('button');if(!b)return;
  const i=+b.dataset.node;
  if(step===4){pick=i;note=''}
  else if(step===2&&i===2){pick=2;step=3;note=''}
  else note=['Сначала выбери число строк под вопросом.','Сначала добавь станцию к условию.','Выбери нижнее показание — 84 МВт.','Сначала сохрани показание без погоды.'][step];
  draw();$('parts').querySelector('[data-node="'+i+'"]').focus({preventScroll:true});
 };
 $('choices').onclick=e=>{
  const k=e.target.dataset.act;if(!k)return;
  note='';
  if(step===0){note=k==='2'?'Верно. Оба часа совпали.':'Получилось две строки. Проследи оба пути от 80 МВт.';reveal=true}
  else if(k==='key')$('station').checked=true;
  else if(k==='third')pick=2;
  else if(k==='keep')$('left').checked=true;
  step++;draw();
 };
 reset();
 import('./machine.js').then(({machine})=>{
  if(closed)return;
  view=machine($('conveyor'),positions);el.classList.add('ready');draw();
 }).catch(()=>{$('tilt').hidden=true});
 return ()=>{closed=true;view?.dispose();el.remove();main.hidden=false};
}
