const $=id=>document.getElementById(id);
const fromLesson=new URLSearchParams(location.search).get('lesson');
if(fromLesson && /^[a-z0-9-]+$/.test(fromLesson)){
  const link=$('lesson-return');
  link.href='../applied-ml/engineer/'+fromLesson+'/';
  link.hidden=false;
  document.querySelector('.division').replaceWith(link);
  link.style.cssText='font-size:14px;font-weight:600';
  if(document.referrer && new URL(document.referrer).href.split(/[?#]/)[0]===link.href && history.length>1){
    link.onclick=e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();history.back();}};
  }
}
let xs=[80,84,92],step=0,scene,sound=false,audio,topView=false;
function beep(freq=520){
  if(!sound)return;
  audio??=new AudioContext();
  const o=audio.createOscillator(),g=audio.createGain();
  o.frequency.value=freq;g.gain.value=.055;
  g.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.14);
  o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+.15);
}
$('sound').onclick=()=>{
  sound=!sound;$('sound').textContent=sound?'Звук вкл.':'Звук выкл.';
  $('sound').setAttribute('aria-pressed',String(sound));beep();
};
$('camera').onclick=()=>{topView=!topView;scene?.camera(topView);$('camera').textContent=topView?'◈ Перспектива':'◎ Вид сверху';};
const fmt=v=>v<0?'('+v+')':String(v);
function pick(i){
  if(step!==1&&step!==2){$('feedback').textContent=step===0?'Сначала вызови функцию кнопкой под кодом.':'Ячейки уже выбраны. Продолжай под кодом.';return;}
  if(i!==xs.length-step){
    $('feedback').textContent='Выбрано '+xs[i]+' по индексу '+(i-xs.length)+'. Начни с правого края и отсчитай '+(step===1?'одну позицию.':'две позиции.');
    beep(180);return;
  }
  advance();
}
function advance(){beep(370+step*65);step++;render();}
function render(){
  const a=xs.at(-1),b=xs.at(-2),d=a-b;
  const title=['Вызови функцию','Найди values[-1]','Найди values[-2]','Вычти два показания','Верни результат','Выведи значение','Готово. Что изменилось?'];
  const desc=[
    'Список power уже создан. Передай его функции change. Внутри неё у списка появится имя values.',
    'Нажми на последнюю клавишу списка. Счёт справа начинается с −1.',
    'Слева от минуса уже стоит '+fmt(a)+'. Выбери предпоследнюю ячейку, чтобы заполнить правую часть.',
    'Посчитай '+fmt(a)+' − '+fmt(b)+'. Сохрани знак разности. Пока на экране Python ничего нет.',
    'Результат равен '+d+'. Команда return завершит вызов и передаст число туда, где написано change(power).',
    'На месте вызова теперь число '+d+'. Только команда print напечатает его в консоли.',
    'Python напечатал '+d+'. '+(d<0?'Последнее показание меньше предыдущего.':d>0?'Последнее показание больше предыдущего.':'Два последних показания равны.')+' Исходный список остался прежним.'
  ];
  const expression=(step>=2?fmt(a):'?')+' − '+(step>=3?fmt(b):'?');
  const line=['[ '+xs.join('  ')+' ]',expression,expression,expression,'return '+d,'print('+d+')',String(d)][step];
  const caption=['СПИСОК СОЗДАН','ВЫБЕРИ ПЕРВОЕ ЧИСЛО','ВЫБЕРИ ВТОРОЕ ЧИСЛО','ВВЕДИ РАЗНОСТЬ','ВНУТРИ ФУНКЦИИ','ВЫЗОВ ЗАВЕРШЁН','КОНСОЛЬ PYTHON'][step];
  scene?.update(xs,step,line,caption);
  $('flatDisplay').textContent=line;
  const mark=(n,s)=>step===n?'<mark>'+s+'</mark>':s;
  const code=['<b>def</b> <i>change</i>(values):','    '+mark(4,'return')+' '+mark(1,'values[-1]')+' - '+mark(2,'values[-2]'),' ','power = ['+xs.join(', ')+']',step<5?'print('+mark(0,'change(power)')+')':mark(5,'print('+d+')')];
  $('code').innerHTML=code.map((s,i)=>'<div class="line '+(i===[4,1,1,1,1,4,4][step]?'hot':'')+'"><span>'+(i+1)+'</span><div>'+s+'</div></div>').join('');
  $('task').textContent=title[step];$('instruction').textContent=desc[step];
  $('track').innerHTML=title.map((_,i)=>'<i class="'+(step>=i?'on':'')+'"></i>').join('');
  $('stage').textContent='ШАГ '+(step+1)+' / 7';
  $('keys').replaceChildren();$('flatKeys').replaceChildren();
  xs.forEach((x,i)=>{
    const el=document.createElement('button');
    el.innerHTML='<small>['+(i-xs.length)+']</small> '+x;
    el.classList.toggle('chosen',step>=2&&i===xs.length-1||step>=3&&i===xs.length-2);
    el.onclick=()=>pick(i);$('keys').append(el);
    const copy=el.cloneNode(true);copy.onclick=()=>pick(i);$('flatKeys').append(copy);
  });
  $('calc').hidden=step!==3;$('answer').value='';$('back').hidden=step===0;
  $('forward').hidden=[1,2,3].includes(step);
  $('forward').textContent=['Вызвать change(power) →','','','','Выполнить return →','Выполнить print →','Ещё пример →'][step];
  $('feedback').textContent='';
  if(step===3)$('answer').focus({preventScroll:true});
  if(step===1||step===2)$('keys').firstChild.focus({preventScroll:true});
}
$('calc').onsubmit=e=>{
  e.preventDefault();
  const n=$('answer').valueAsNumber;
  if(n!==xs.at(-1)-xs.at(-2)){
    $('feedback').textContent='Проверим сложением. '+fmt(xs.at(-2))+' + '+fmt(n)+' = '+(xs.at(-2)+n)+'. Должно получиться '+xs.at(-1)+'.';beep(180);return;
  }
  advance();
};
$('forward').onclick=()=>{
  if(step!==6)return advance();
  xs=xs.join()==='80,84,92'?[...xs,89]:xs.join()==='6,1,1'?[80,84,92]:[6,1,1];step=0;render();
};
$('back').onclick=()=>{step=Math.max(0,step-1);render();};
$('restart').onclick=()=>{step=0;$('editor').hidden=true;render();};
$('edit').onclick=()=>{$('editor').hidden=false;$('numbers').value=xs.join(' ');$('numbers').focus();$('problem').textContent='';};
$('cancel').onclick=()=>{$('editor').hidden=true;};
$('editor').onsubmit=e=>{
  e.preventDefault();
  const raw=$('numbers').value.trim().replaceAll('−','-').split(/\s+/);
  if(raw.length<2||raw.length>5||raw.some(v=>!/^[-+]?\d+$/.test(v)||Math.abs(+v)>99)){
    $('problem').textContent='Нужно 2–5 целых чисел от −99 до 99 через пробел.';return;
  }
  xs=raw.map(Number);step=0;$('editor').hidden=true;render();
};
render();
try{
  const {createScene}=await import('./scene.js');
  scene=createScene($('surface'),pick);render();
}catch(error){
  console.warn(error);$('surface').hidden=true;$('camera').hidden=true;$('flat').hidden=false;
  $('live').textContent='Плоский режим · 3D недоступно';$('help').textContent='Выбери ячейку по индексу';
}
