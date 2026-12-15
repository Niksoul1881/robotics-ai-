import {shifts,train,choices,score,stats} from './engine.js?v=2';
const $=id=>document.getElementById(id);
const query=new URLSearchParams(location.search);
const lesson=query.get('lesson');
if(lesson && /^[a-z0-9-]+$/.test(lesson)){
  const a=$('return');
  a.href='../applied-ml/engineer/'+lesson+'/';a.textContent='← К занятию';
  if(document.referrer && new URL(document.referrer).pathname===a.pathname && history.length>1){
    a.onclick=e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();history.back();}};
  }
}
let week=Number(query.get('week'))||1;
if(![1,2,3,4].includes(week))week=1;
let shift,log,method,reserve,result,city;
const fmt=v=>v==null?'—':Number(v.toFixed(2)).toLocaleString('ru-RU',{maximumFractionDigits:2});
const mw=v=>v==null?'—':fmt(v)+' МВт';
const time=h=>String(h).padStart(2,'0')+':00';
const key=()=> 'ml:bay:v1:'+week;
function load(reset=false){
  shift=shifts[week-1];log=[];result=false;reserve=2;method=0;
  try{
    const saved=JSON.parse(localStorage.getItem(key()));
    if(!reset && saved && Array.isArray(saved.moves) && saved.moves.length<=6){
      for(const [m,r] of saved.moves){
        if(![0,1].includes(m)||!Number.isInteger(r)||r<0||r>12||(week===4&&log.length&&m!==method))break;
        method=m;reserve=r;log.push(score(shift,log.length,m,r));
      }
      result=!!saved.result&&log.length>0;
    }
  }catch{}
  $('mission').value=week;$('slider').value=reserve;
  $('math').open=false;
  $('lesson').href='../applied-ml/engineer/'+shift.lesson+'/';
  draw();
}
function save(){
  try{localStorage.setItem(key(),JSON.stringify({result,moves:log.map(r=>[r.method,r.reserve])}));}
  catch{$('sceneNote').textContent='Хранилище недоступно · смена не сохраняется';}
}
function plot(i,pred,final){
  const n=6+i,values=shift.values.slice(0,6+log.length);
  const x=j=>18+28*j,y=v=>116-(v-60)*1.38;
  let g='';
  for(const v of [60,80,100,120])g+='<path d="M18 '+y(v)+'h308" stroke="#253749"/><text x="332" y="'+(y(v)+4)+'">'+v+'</text>';
  for(let j=0;j<12;j++)g+='<text x="'+x(j)+'" y="136" text-anchor="middle">'+(shift.start-6+j)+'</text>';
  if(!final)g+='<path d="M'+x(n)+' 9V119" stroke="#bce8ee" stroke-dasharray="3 4"/>';
  values.forEach((v,j)=>{
    if(v==null){g+='<text x="'+x(j)+'" y="73" text-anchor="middle" fill="#ffb579">?</text>';return;}
    if(j&&values[j-1]!=null)g+='<line x1="'+x(j-1)+'" y1="'+y(values[j-1])+'" x2="'+x(j)+'" y2="'+y(v)+'" stroke="#78efd5" stroke-width="2.6"/>';
    g+='<circle cx="'+x(j)+'" cy="'+y(v)+'" r="3.7" fill="#78efd5"/>';
  });
  const forecasts=log.map(r=>r.pred);
  if(!result&&!final)forecasts.push(pred);
  forecasts.forEach((v,j)=>{
    const t=j+6;
    if(values[t]!=null)g+='<line x1="'+x(t)+'" y1="'+y(v)+'" x2="'+x(t)+'" y2="'+y(values[t])+'" stroke="#ffb579" stroke-width="2"/>';
    g+='<rect x="'+(x(t)-4)+'" y="'+(y(v)-4)+'" width="8" height="8" fill="#ffb579"/>';
  });
  $('chart').innerHTML='<div><span style="color:#78efd5">● Факт</span>　<span style="color:#ffb579">■ Прогноз</span>　МВт · часы UTC</div><svg viewBox="0 0 360 142" role="img" aria-label="Известные измерения в МВт по часам: '+values.map(v=>v??'пропуск').join(', ')+'" fill="#a5bbcc" font-size="12">'+g+'</svg>';
}
function explain(i){
  const past=shift.values.slice(0,6+i),last=past.at(-1),available=past.filter(v=>v!=null).slice(-3);
  if(week===1){
    const {a,b,pairs}=train(shift.values);
    return 'На первых шести значениях обучили прямую методом наименьших квадратов. Пары «сейчас → через час» в МВт: '+pairs.map(p=>p.join(' → ')).join(', ')+'. Коэффициенты заморожены. Подставляем последнее значение: '+fmt(a)+' × '+last+' + '+fmt(b)+' = '+fmt(a*last+b)+' МВт. Правило повторения даёт '+last+' МВт.';
  }
  if(week===2)return 'Прошлый час: '+(last??'нет показания')+'. Последний известный факт — '+available.at(-1)+' МВт. Среднее по трём доступным измерениям: ('+available.join(' + ')+') / 3. Если нет факта, час не участвует в расчёте ошибки и баллов.';
  return 'Лаг 1 — факт за '+time(shift.start+i-1)+' сегодня ('+last+' МВт). Лаг 24 — за '+time(shift.start+i)+' вчера ('+shift.yesterday[i]+' МВт). Оба значения известны до начала прогнозируемого часа.';
}
function draw(){
  save();
  const final=log.length===6&&!result;
  const i=Math.min(5,log.length-(result?1:0)),hour=shift.start+i;
  const options=choices(shift,i);
  const r=result||final?log.at(-1):null;
  $('counter').hidden=!result||r?.fact==null;
  $('tryReserve').value=reserve;
  $('tryValue').textContent=mw(reserve);
  if(city)$('sceneNote').textContent='Синим показан резерв · потяни город, чтобы повернуть';
  const pred=r?r.pred:options[method][1],s=stats(log);
  $('clock').textContent=time(hour)+' UTC';
  $('count').textContent=final?'ИТОГ СМЕНЫ':'ЧАС '+(i+1)+' ИЗ 6';
  $('steps').innerHTML=Array.from({length:6},(_,j)=>'<i class="'+(j<log.length?'done':j===i?'now':'')+'"></i>').join('');
  $('title').textContent=final?'Смена завершена':result?'Факт за '+time(hour):shift.title;
  $('lead').textContent=final?'Сравни оба правила на одних и тех же часах. Чем меньше MAE, тем точнее прогноз.':result?options[method][0]+' · прогноз '+mw(pred)+' + резерв '+mw(reserve):shift.hint;
  $('math').hidden=final;$('explain').textContent=explain(i);
  $('decision').hidden=!!r;
  $('methods').replaceChildren();
  options.forEach(([name,v],j)=>{
    const b=document.createElement('button');b.innerHTML=name+'<b>'+mw(v)+'</b>';
    b.setAttribute('aria-pressed',j===method);b.disabled=week===4&&log.length>0&&j!==method;
    b.onclick=()=>{method=j;draw();$('methods').children[j].focus({preventScroll:true});};$('methods').append(b);
  });
  $('extra').textContent=mw(reserve);
  $('load').textContent=mw(r?.fact);$('plan').textContent=mw(pred);$('reserve').textContent=mw(reserve);$('short').textContent=mw(r?.short);
  $('state').textContent=r?(r.fact==null?'Датчик недоступен':r.short>0?'Дефицит · '+mw(r.short):'Нагрузка покрыта'):'Подготовлено · '+mw(pred+reserve);
  plot(i,pred,final);
  const out=$('feedback');out.replaceChildren();
  if(final){
    const comparison=options.map(([name],j)=>[name,stats(log.map((l,k)=>score(shift,k,j,l.reserve)))]);
    out.innerHTML='<b>Оценено '+s.n+' из 6 часов · дефицит в '+s.missing+'</b><table><tr><th>Метод</th><th>MAE, МВт</th><th>Баллы</th></tr>'+
    [...comparison,['Твоя смена',s]].map(([n,m])=>'<tr><td>'+n+'</td><td>'+fmt(m.mae)+'</td><td>'+fmt(m.cost)+'</td></tr>').join('')+'</table><p>Для сравнения в обоих вариантах оставили твой резерв каждого часа. Меньше баллов лучше.</p>'+
    '<details><summary>Журнал решений</summary><table><tr><th>Час</th><th>План</th><th>Факт</th><th>Резерв</th><th>Баллы</th></tr>'+log.map((l,k)=>'<tr><td>'+time(shift.start+k)+'</td><td>'+fmt(l.pred)+'</td><td>'+fmt(l.fact)+'</td><td>'+l.reserve+'</td><td>'+fmt(l.cost)+'</td></tr>').join('')+'</table></details>';
  }else if(r){
    out.innerHTML=r.fact==null?'Факт не пришёл. Нельзя оценить ошибку или дефицит. Этот час исключён из сравнения.':
      '<b>Ошибка '+fmt(pred)+' − '+fmt(r.fact)+' = '+mw(r.err)+'</b><p>'+(r.short>0?'Резерва не хватило. Не покрыто '+mw(r.short)+'.':r.err<0?'Резерв покрыл нехватку '+mw(-r.err)+'.':'Прогноз покрыл нагрузку. Резерв не понадобился.')+'</p>'+
      '<strong>Затраты · '+reserve+' + 5 × '+fmt(r.short)+' + '+fmt(Math.max(0,r.err))+' = '+fmt(r.cost)+'</strong><p>Резерв + штраф за дефицит + превышение прогноза. За смену — '+fmt(s.cost)+'.</p>';
  }
  $('action').textContent=final?(week===4?'Повторить смену ↻':'Следующий сценарий →'):result?(log.length===6?'Сравнить методы →':'Дальше · '+time(hour+1)+' →'):'Открыть факт за '+time(hour)+' →';
  $('prepared').textContent=fmt(pred)+' + '+reserve+' = '+mw(pred+reserve)+' доступно. Каждая синяя секция на набережной даёт 1 МВт резерва.';
  if(result && r.fact!=null){
    out.insertAdjacentHTML('afterbegin','<small>В ЖУРНАЛЕ · '+mw(reserve)+'</small><br>');
    const variants=Array.from({length:13},(_,v)=>score(shift,i,method,v));
    const max=Math.max(...variants.map(v=>v.cost));
    $('costs').replaceChildren(...variants.map(v=>{
      const b=document.createElement('button');
      b.title=mw(v.reserve)+' · затраты '+fmt(v.cost);
      b.setAttribute('aria-label',b.title);
      b.innerHTML='<i style="height:'+Math.max(2,54*v.cost/max)+'px;background:'+(v.short?'#ff746d':'#78efd5')+'"></i>'+v.reserve;
      b.onclick=()=>{$('tryReserve').value=v.reserve;preview();};
      return b;
    }));
    preview();
  }else city?.update(hour,r?.short||0,pred+reserve,reserve,r?.used??0);
}
$('action').onclick=()=>{
  if(result){result=false;draw();}
  else if(log.length===6){if(week===4)load(true);else{week++;load();}}
  else{log.push(score(shift,log.length,method,reserve));result=true;draw();}
  if(matchMedia('(max-width:900px)').matches)$(result?'feedback':'title').scrollIntoView({block:'start'});
};
function preview(){
  const i=log.length-1,original=log[i],extra=Number($('tryReserve').value);
  const trial=score(shift,i,original.method,extra);
  const diff=trial.cost-original.cost;
  $('tryValue').textContent=mw(extra);
  const balance='<span>В работе '+fmt(trial.used)+'</span> · <span>Свободно '+fmt(trial.free)+'</span> · <span>Дефицит '+mw(trial.short)+'</span>';
  $('impact').innerHTML=balance+'<br>Затраты <b>'+extra+' + 5 × '+fmt(trial.short)+' + '+fmt(Math.max(0,trial.err))+' = '+fmt(trial.cost)+'</b> '+(diff===0?'(как в журнале)':'('+(diff>0?'+':'')+fmt(diff)+' к записи)');
  Array.from($('costs').children).forEach((b,j)=>b.setAttribute('aria-pressed',j===extra));
  $('reserve').textContent=mw(extra);$('short').textContent=mw(trial.short);
  $('state').innerHTML=(extra===original.reserve?'':'Проба · ')+balance;
  if(city)$('sceneNote').textContent='Секция на набережной = 1 МВт · красное кольцо означает дефицит';
  city?.update(shift.start+i,trial.short,original.pred+extra,extra,trial.used);
}
$('tryReserve').oninput=preview;
$('mission').onchange=e=>{week=Number(e.target.value);load();};
$('reset').onclick=()=>load(true);
$('slider').oninput=e=>{reserve=Number(e.target.value);draw();};
load();
try{
  const {createCity}=await import('./city.js?v=2');
  city=createCity($('city'));
  if(result && log.at(-1)?.fact!=null)preview();else draw();
  $('view').onclick=()=>{$('view').textContent=city.toggle()?'Перспектива':'Вид сверху';};
}catch(e){
  console.warn(e);
  $('sceneNote').textContent='3D недоступно · расчёты и график работают';
  $('view').hidden=true;
  $('city').style.background='repeating-radial-gradient(ellipse at center,transparent 0 27px,#3ad4c735 28px 29px)';
}
