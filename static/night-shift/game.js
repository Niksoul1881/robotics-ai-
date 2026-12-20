(()=>{
'use strict'
const el=id=>document.getElementById(id),fmt=n=>n===null?'None':String(n),arr=list=>'['+list.map(fmt).join(', ')+']'
const time=i=>String(i).padStart(2,'0')+':00'
let mission=0,values,frames,pos,playing=true,quiz=false,speed=1,elapsed=0,prev=0,flight=null,missed,completed,audio,music=false,attempted=false
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
let best={}
try{best=JSON.parse(localStorage.getItem('night-v1'))||{}}catch{}
function tone(freq){
 if(!music||!audio)return
 const osc=audio.createOscillator(),gain=audio.createGain()
 osc.frequency.value=freq;osc.connect(gain);gain.connect(audio.destination)
 gain.gain.setValueAtTime(.055,audio.currentTime);gain.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.28)
 osc.start();osc.stop(audio.currentTime+.3)
}
el('sound').onclick=()=>{
 if(!audio&&window.AudioContext)audio=new AudioContext()
 if(!audio)return
 audio.resume();music=!music;el('sound').textContent=music?'Звук вкл.':'Звук выкл.';el('sound').setAttribute('aria-pressed',music);tone(510)
}
function make(){
 let memory=null,log=[]
 frames=[]
 values.forEach((v,i)=>{
  let old=memory
  function push(kind,line){frames.push({kind,line,i,v,old,memory,log:log.slice()})}
  push('read',6)
  push('ask',7)
  log.push(memory);push('write',7)
  push('test',8)
  if(v!==null)memory=v
  push('set',v===null?8:9)
 })
 frames.push({kind:'end',line:10,i:values.length-1,log,memory,v:values.at(-1)})
 el('scrub').max=frames.length-1
}
function init(fresh=true){
 mission=el('mission').selectedIndex
 if(fresh){
  const n=()=>Math.floor(10+Math.random()*80)
  values=[[80,84,null,92,88,96],[65,0,null,null,92],[null,n(),n(),null,0,n()]][mission]
 }
 make()
 pos=mission===0?15:0
 missed=new Set();completed=new Set();attempted=false
 const code=['power = '+arr(values),'','def forecast(values):','    predictions = []','    last = None','    for value in values:','        predictions.append(last)','        if value is not None:','            last = value','    return predictions','','result = forecast(power)','print(result)']
 el('code').innerHTML=code.map((s,i)=>'<div class="line"><i>'+(i+1)+'</i><span>'+s.replace(/\b(def|for|in|if|is|not|None|return|value|last)\b/g,m=>m==='value'||m==='last'?'<span class="'+m+'">'+m+'</span>':'<em>'+m+'</em>')+'</span></div>').join('')
 render()
}
function ctrl(){
 el('mode').setAttribute('aria-pressed',!quiz);el('quiz').setAttribute('aria-pressed',quiz)
 el('play').textContent=playing?'Ⅱ Пауза':pos===frames.length-1?'↻ Повтор':'▶ Пуск'
 el('play').disabled=quiz
 el('back').disabled=pos===(quiz&&mission===0?15:0);el('next').disabled=pos===frames.length-1||quiz&&['ask','test'].includes(frames[pos].kind)
 el('scrub').disabled=quiz
}
function btn(text,fn,cls=''){
 let b=document.createElement('button');b.textContent=text;b.className=cls;b.onclick=fn;el('answers').append(b);return b
}
function cancel(){if(flight){flight.chip.remove();flight.target.style.visibility='';flight=null}}
function fly(from,to,text,color){
 if(reduced)return
 const chip=document.createElement('div')
 chip.className='flying';chip.textContent=text;chip.style.color=color;chip.style.left='0';chip.style.top='0';document.body.append(chip)
 const target=to,origin=from
 if(target.id!=='old')target.style.visibility='hidden'
 flight={chip,origin,target}
 move(0)
}
function move(p){
 if(!flight)return
 const {chip,origin,target}=flight
 const a=origin.getBoundingClientRect(),b=target.getBoundingClientRect(),q=p*p*(3-2*p)
 let x=(a.left+a.width/2)*(1-q)+(b.left+b.width/2)*q
 let y=(a.top+a.height/2)*(1-q)+(b.top+b.height/2)*q
 chip.style.transform='translate('+x+'px,'+(y-28*Math.sin(Math.PI*q))+'px) translate(-50%,-50%) scale('+(1+.15*Math.sin(Math.PI*q))+')'
 if(p>=1){target.textContent=chip.textContent;cancel();target.animate([{filter:'brightness(2)'},{filter:'brightness(1)'}],{duration:380});tone(640)}
}
function advance(){if(pos<frames.length-1){pos++;render(true)}}
function attempt(label,ok,hint){
 btn(label,e=>{
  if(!ok){
   missed.add(pos);attempted=true;e.currentTarget.className='wrong'
   el('feedback').textContent=hint;el('feedback').className='bad';tone(145)
   return
  }
  if(!attempted&&!missed.has(pos))completed.add(pos)
  tone(480);advance()
 })
}
function render(animate=false){
 cancel();elapsed=0;prev=performance.now();attempted=false
 let {kind,line,i,v,old,memory,log}=frames[pos]
 let writing=animate&&kind==='write',updating=animate&&kind==='set'&&v!==null
 const done=kind==='end'
 if(done)playing=false
 ctrl()
 el('scrub').value=pos
 el('hour').textContent=time(i)
 el('old').textContent=fmt(updating&&!reduced?old:memory)
 el('now').textContent=fmt(v)
 el('bridge').textContent=kind==='set'?(v===null?'× стоп':'◀ запись'):kind==='test'?'if ?':kind==='write'?'↓ копия':'· · ·'
 el('progress').textContent=done?'Смена завершена':'Час '+(i+1)+' из '+values.length+' · строка '+line
 el('award').textContent=quiz?'★ '+completed.size+' верно сразу':best[mission]?'★ Рекорд '+best[mission]:'Обучение'
 el('meter').innerHTML=values.map((_,j)=>'<div class="'+(j<i||done||j===i&&kind==='set'?'lit':'')+'"></div>').join('')
 el('journal').innerHTML=values.map((_,j)=>'<div class="'+(i===j&&!done?'current':'')+'"><small>'+time(j)+'</small><b id="cell'+j+'">'+(j<log.length?fmt(log[j]):'·')+'</b></div>').join('')
 el('code').querySelectorAll('.line').forEach((row,j)=>row.classList.toggle('active',j===line-1))
 el('livecode').textContent='▶ '+el('code').querySelector('.active > span').textContent.trim()
 el('state').textContent=done?'Результат функции':'Состояние переменных'
 const trace=()=>{el('trace').innerHTML=(done?'result = '+arr(log):'<span class="last">last = '+fmt(memory)+'</span>　<span class="value">value = '+fmt(v)+'</span><br>predictions = '+arr(log))}
 trace()
 el('answers').replaceChildren()
 el('feedback').className=''
 let title='',info=''
 if(kind==='read'){
  title='Встречаем показание за '+time(i)
  info=(mission===0&&i===3?'Первые три часа уже в журнале. ':'')+'Цикл берёт power['+i+']. В value попадает '+fmt(v)+'. В памяти last пока '+fmt(memory)+'.'
  if(animate&&!reduced)el('now').animate([{opacity:0,transform:'translateY(-28px)'},{opacity:1,transform:'none'}],{duration:500/speed})
  if(animate)tone(370)
 }else if(kind==='ask'){
  title='Что запишет append в '+time(i)+'?'
  info=quiz?'Выбери одно значение. Смотри, что стоит внутри скобок в строке 7.':'Сначала читаем last. Показание value уже пришло, но строка last = value ещё впереди.'
  if(quiz){
   const opts=[...new Set([old,v,null,0,values[i-1]??null,1])].slice(0,3).sort((a,b)=>(a??-1)-(b??-1))
   for(const opt of opts)attempt(fmt(opt),opt===old,'Загляни в левый прибор. append берёт то, что хранится в last прямо сейчас. Попробуй ещё раз.')
  }
 }else if(kind==='write'){
  title='В журнал уходит '+fmt(old)
  info='predictions.append('+fmt(old)+'). В ячейке '+time(i)+' останется это значение, даже когда память обновится.'
  if(writing){fly(el('old'),el('cell'+i),fmt(old),'#70f5da')}
 }else if(kind==='test'){
  title='value is not None'
  info=quiz?'Показание датчика — '+fmt(v)+'. Выполнится ли строка last = value?':v===null?'Условие ложно. Датчик молчит, строку 9 пропускаем.':'Условие истинно. '+fmt(v)+' — известное показание. Теперь его можно запомнить.'
  if(quiz){
   attempt('Обновить last',v!==null,'None означает, что измерения нет. Что делать с прошлой записью в памяти?')
   attempt('Оставить last',v===null,'Даже 0 — полноценное измерение. Строку 9 пропускаем только при None.')
  }
 }else if(kind==='set'){
  title=v===null?'Сигнал пропущен. Память сохранена':'Обновление памяти для следующего часа'
  info='last: '+fmt(old)+' → '+fmt(memory)+'. В журнале за '+time(i)+' по-прежнему '+fmt(log[i])+'.'
  if(updating)fly(el('now'),el('old'),fmt(v),'#ffc47a')
 }else{
  title=quiz?'Смена принята!':'Готово. Цикл вернул список'
  const total=(values.length-(mission===0?3:0))*2
  if(quiz){
   const correct=[...completed].filter(n=>mission!==0||n>=15).length
   info='С первой попытки — '+correct+' из '+total+'. Каждый прогноз записан до обновления памяти.'
   best[mission]=Math.max(best[mission]||0,correct)
   try{localStorage.setItem('night-v1',JSON.stringify(best))}catch{}
   tone(880)
  }else info='Проверь себя в режиме игры. Для каждого часа выбери запись в журнал и действие с памятью.'
  btn(quiz?(mission===2?'Новая смена':'Следующая смена'):'Играть самому',()=>{const fresh=quiz;if(quiz)el('mission').selectedIndex=Math.min(2,mission+1);quiz=true;pause();init(fresh)},'go')
  btn('Повторить',()=>{playing=!quiz;init(false)})
 }
 el('question').textContent=title;el('feedback').textContent=info
 if(!el('answers').children.length)btn(quiz?'Дальше →':playing?'Ⅱ Остановить здесь':'Следующая строка →',()=>{if(playing){el('play').click()}else{pause();advance()}},'go')
 if(flight){
  flight.finish=trace
  el('trace').innerHTML='<span class="last">last = '+fmt(old)+'</span>　<span class="value">value = '+fmt(v)+'</span><br>predictions = '+arr(writing?log.slice(0,-1):log)
 }
}
let frozen=false
function tick(t){
 let delta=Math.min(100,t-prev)*speed;prev=t
 if(!frozen){
  elapsed+=delta
  if(flight){const finish=flight.finish;move(Math.min(1,elapsed/1100));if(!flight)finish()}
  if(playing&&elapsed>({read:2900,ask:3100,write:3300,test:2800,set:3900}[frames[pos].kind]||Infinity))advance()
 }
 requestAnimationFrame(tick)
}
function pause(){playing=false;frozen=false}
el('speed').onchange=()=>speed=+el('speed').value
el('mission').onchange=()=>{frozen=false;playing=!quiz;init()}
el('mode').onclick=()=>{quiz=false;playing=true;frozen=false;init(false)}
el('quiz').onclick=()=>{quiz=true;pause();init(false)}
el('play').onclick=()=>{
 if(pos===frames.length-1){playing=true;frozen=false;init(false);return}
 playing=!playing;frozen=!playing;ctrl()
 el('answers').firstChild.textContent=playing?'Ⅱ Остановить здесь':'Следующая строка →'
}
el('reset').onclick=()=>{frozen=false;playing=!quiz;init(false)}
el('next').onclick=()=>{pause();advance()}
el('back').onclick=()=>{pause();pos=Math.max(0,pos-1);render()}
el('scrub').oninput=()=>{pause();pos=+el('scrub').value;render()}
init();requestAnimationFrame(tick)
})();
