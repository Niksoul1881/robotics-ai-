export const shifts=[
  {start:6, values:[80,84,88,92,96,92,88,84,86,94,100,98],lesson:'grid-linear',
    title:'Утренний подъём',hint:'Сравни последнее измерение с прогнозом прямой. Подготовь мощность к следующему часу.'},
  {start:12,values:[74,78,86,84,82,null,80,87,96,null,94,91],lesson:'grid-index',
    title:'Сигнал пропал',hint:'Если предыдущего измерения нет, выбери запасной способ. Пустой час не равен нулю.'},
  {start:16,values:[96,92,88,85,87,90,94,105,112,118,116,109],yesterday:[97,103,114,115,110,104],lesson:'grid-lags',
    title:'Вечерний пик',hint:'Попробуй прогноз по тому же часу вчера. Текущее значение датчик пришлёт только после решения.'},
  {start:17,values:[90,86,84,87,94,99,104,111,113,106,100,92],yesterday:[102,105,107,101,96,90],lesson:'grid-project',
    title:'Контрольная смена',hint:'Выбери одно правило на все шесть часов. Резерв можно менять каждый час. Сравнение откроется в конце.'}
];
export function train(values){
  const pairs=[];
  for(let i=1;i<6;i++)if(values[i]!=null&&values[i-1]!=null)pairs.push([values[i-1],values[i]]);
  const avg=j=>pairs.reduce((s,p)=>s+p[j],0)/pairs.length;
  const x=avg(0),y=avg(1);
  const a=pairs.reduce((s,p)=>s+(p[0]-x)*(p[1]-y),0)/pairs.reduce((s,p)=>s+(p[0]-x)**2,0);
  return {a,b:y-a*x,pairs};
}
export function choices(shift,i){
  const data=shift.values.slice(0,6+i),last=data.at(-1),m=train(shift.values);
  if(shift.start===12){
    const known=data.filter(v=>v!=null);
    return [['Последний доступный',known.at(-1)],['Среднее трёх',known.slice(-3).reduce((a,b)=>a+b)/3]];
  }
  return [['Повторить час',last],shift.yesterday?['Вчера в этот час',shift.yesterday[i]]:['Прямая',m.a*last+m.b]];
}
export function score(shift,i,method,reserve){
  const pred=choices(shift,i)[method][1],fact=shift.values[6+i];
  if(fact==null)return {pred,fact,reserve,method,cost:null,short:null,err:null};
  const err=pred-fact,need=Math.max(0,-err),used=Math.min(need,reserve);
  const short=need-used,free=reserve-used;
  return {pred,fact,reserve,method,short,used,free,err,cost:reserve+5*short+Math.max(0,err)};
}
export function stats(log){
  const valid=log.filter(r=>r.err!=null);
  return {n:valid.length,mae:valid.length?valid.reduce((s,r)=>s+Math.abs(r.err),0)/valid.length:null,
    cost:valid.reduce((s,r)=>s+r.cost,0),missing:valid.filter(r=>r.short>0).length};
}
