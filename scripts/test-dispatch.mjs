import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const {shifts,train,choices,score,stats}=await import('data:text/javascript;base64,'+Buffer.from(read('static/grid-lab/engine.js')).toString('base64'));
assert.deepEqual(shifts[0].values,JSON.parse(read('practice/grid-linear/forecast.py').match(/POWER = (\[.*\])/)[1]));
const {a,b,pairs}=train(shifts[0].values);
assert.equal(pairs.length,5);
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-8, x+' != '+y);
near(a,.6);near(b,37.6);
near(choices(shifts[0],0)[1][1],92.8);
for(const shift of shifts){
  for(let i=0;i<6;i++){
    const copy=structuredClone(shift);
    copy.values.fill(9999,i+6);
    assert.deepEqual(choices(copy,i),choices(shift,i));
    for(const method of [0,1]){
      const original=score(shift,i,method,0);
      assert.ok(Number.isFinite(original.pred));
      for(let reserve=0;reserve<=12;reserve++){
        const change=score(shift,i,method,reserve);
        assert.equal(change.err,original.err);
        assert.equal(change.pred,original.pred);
        if(original.fact!=null){
          near(change.used+change.free,reserve);
          near(change.used+change.short,Math.max(0,original.fact-original.pred));
          assert.ok(change.used>=0&&change.free>=0&&change.short>=0);
        }
        if(original.fact==null){
          assert.equal(change.short,null);assert.equal(change.cost,null);
        }else{
          near(change.short,Math.max(0,original.short-reserve));
          near(change.cost,Math.max(change.err,0)+reserve+5*change.short);
        }
      }
    }
  }
}
function compare(w,m){
  return stats(Array.from({length:6},(_,i)=>score(shifts[w-1],i,m,2)));
}
near(compare(1,0).mae,26/6);
near(compare(1,1).mae,24.4/6);
assert.equal(compare(2,0).n,5);
assert.equal(choices(shifts[1],0)[0][1],82);
assert.equal(choices(shifts[1],4)[0][1],96);
assert.equal(compare(3,1).mae,3.5);
assert.ok(compare(4,1).mae<compare(4,0).mae);
assert.ok(compare(4,1).cost>compare(4,0).cost);
console.log('Dispatch: 4 shifts, 624 decisions, missing values, holdout and MAE OK');
