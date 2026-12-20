// Original pixel landscape. Static terrain is painted once, water and lights move independently.
(()=>{
const screen=document.querySelector('canvas'),out=screen.getContext('2d'),layer=screen.cloneNode(),g=layer.getContext('2d')
let seed=129,rand=()=>((seed=seed*16807%2147483647)/2147483647)
function rect(x,y,w,h,c){g.fillStyle=c;g.fillRect(Math.floor(x),Math.floor(y),Math.ceil(w),Math.ceil(h))}
function line(x,y,a,b,c){let n=Math.ceil(Math.max(Math.abs(x-a),Math.abs(y-b),1));for(let i=0;i<=n;i++)rect(x+(a-x)*i/n,y+(b-y)*i/n,1,1,c)}
function light(x,y,r,c){let f=g.createRadialGradient(x,y,0,x,y,r);f.addColorStop(0,c);f.addColorStop(1,'transparent');g.fillStyle=f;g.fillRect(x-r,y-r,2*r,2*r)}
let sky=g.createLinearGradient(0,0,0,135)
;['#081136','#23306b','#63539a','#f1979b','#ffc18f'].forEach((s,i)=>sky.addColorStop(i/4,s))
rect(0,0,540,260,sky)
for(let i=0;i<420;i++){let x=rand()*540,y=rand()*80;rect(x,y,1,1,rand()<.25?'#fffbd9':'#bde7ff70')}
for(let x=45;x<540;x++){
 let base=33+Math.sin(x*.019)*13+Math.cos(x*.033)*5+Math.sin(x*.063)*2
 let h=40+rand()*9+13*Math.cos(x*.055)
 for(let j=0;j<h;j++){g.globalAlpha=(1-j/h)**2*(.33+.14*Math.sin(x*.042))*Math.min(1,(x-45)/95);rect(x,base-j,1,1,'#43ffd8')}
}
g.globalAlpha=1
light(370,49,60,'#fff6b965');light(370,49,30,'#fffae495')
for(let y=-18;y<=18;y++){let w=Math.sqrt(335-y*y);rect(370-w,49+y,w*2,1,'#fff4d0')}
for(let i=0;i<27;i++){
 let x=rand()*540,y=46+rand()*56
 for(let j=0;j<12;j++)rect(x+rand()*50,y-rand()*5,rand()*63,1+rand()*2,'#ffd7bc38')
}
function ridge(pts,base,snow){
 let jitter=0
 for(let i=1;i<pts.length;i++){
  let [x,y]=pts[i-1],[a,b]=pts[i]
  for(let n=x;n<a;n++){
   jitter=(jitter+rand()*3-1.5)*.8
   let top=y+(b-y)*(n-x)/(a-x)+jitter
   rect(n,top,1,165-top,base)
   if(top<90)rect(n,top,1,(90-top)*(.25+.16*Math.sin(n*.27))+rand()*3,b<y?snow:'#57568b')
   if(b<y&&rand()<.34)line(n,top,n-12,top+23,'#fff7dd15')
  }
 }
}
ridge([[0,94],[70,72],[120,90],[196,47],[212,62],[223,55],[286,99],[312,79],[330,85],[400,63],[422,82],[470,37],[501,69],[540,60]],'#414478','#e1b4c9')
ridge([[0,54],[55,69],[107,94],[150,70],[209,105],[251,91],[292,110],[382,89],[430,108],[512,65],[540,74]],'#222e57','#a783aa')
function pine(x,y,h,c){rect(x,y-h,1,h,c);for(let z=2;z<h;z++){let w=(z*.22)*(.5+rand()*.5);rect(x-w,y-h+z,w*2,1,c)}}
for(let x=0;x<540;x++){
 let y=98+Math.sin(x*.05)*5+26*Math.sin(x/540*Math.PI)
 rect(x,y,1,165-y,'#162446')
 if(rand()<.6)pine(x,y+3,rand()*16+4,'#162446')
}
function tower(x,y,h){
 let col='#0d1934'
 for(let sign of [-1,1]){
  for(let j=0;j<6;j++){
   let w=2+j*1.35,t=y+j*h/6
   line(x+sign*w,t,x+sign*(w+1.35),t+h/6,col)
   line(x-sign*w,t,x+sign*(w+1.35),t+h/6,col)
  }
  for(let j=0;j<3;j++){let t=y+6+j*10;line(x,t-6,x+sign*(13+j*2),t,col);rect(x-13-j*2,t,27+4*j,2,col)}
 }
 rect(x-1,y-2,3,2,'#ff896f')
}
for(let j=0;j<3;j++)for(let x=0;x<540;x++){
 let l=x<121?-55:x<451?121:451,r=x<121?121:x<451?451:600
 let t=(x-l)/(r-l);rect(x,53+j*10+4*t*(1-t)*(r-l)*.12,1,1,'#121831b0')
}
tower(121,47,83);tower(451,47,85)
for(let i=0;i<38;i++){
 let x=rand()*540,y=113+rand()*16
 rect(x,y,8+rand()*14,14,'#263452');rect(x,y,14,1,'#9b7892')
 for(let j=0;j<3;j++)rect(x+j*4+1,y+3,2,2,rand()<.6?'#ffcd85':'#5f7389')
}
// Dam, turbines, spillway and a control building.
rect(0,129,540,48,'#182642')
for(let i=0;i<14;i++){
 const x=6+i*39
 rect(x,129,35,49,'#0c1932');rect(x+2,138,31,37,'#285474')
 rect(x+1,133,33,3,'#567592');rect(x,130,35,1,'#e1a97b')
 rect(x-3,131,3,42,'#60738f');rect(x-4,171,8,7,'#131d31')
}
rect(0,126,540,3,'#657796');rect(0,123,540,2,'#202e48')
for(let x=5;x<540;x+=14)rect(x,119,1,8,'#202e48')
for(let x=15;x<540;x+=39){rect(x,113,1,14,'#17243c');rect(x-2,113,5,2,'#ffce87');light(x,114,10,'#ffc07988')}
for(let [x,w,y] of [[152,64,99],[207,25,91],[313,54,104]]){
 rect(x,y,w,126-y,'#1a283e');rect(x,y,w,2,'#687d9b');rect(x+w-6,y+3,6,123-y,'#324767')
 for(let j=x+3;j<x+w-7;j+=6)for(let k=y+5;k<123;k+=8)rect(j,k,4,5,rand()>.35?'#ffbc74':'#537593')
}
rect(222,69,1,22,'#1b243d');rect(221,69,3,2,'#ff855f')
let water=g.createLinearGradient(0,174,0,260);water.addColorStop(0,'#366688');water.addColorStop(1,'#0b1930');rect(0,175,540,85,water)
for(let i=0;i<70;i++){let side=i%2?1:-1;pine(side>0?rand()*56:540-rand()*53,191+rand()*65,31+rand()*109,'#0b1830')}
for(let x=0;x<540;x+=9){rect(x,217,2,18,'#061323');rect(x,217,2,2,'#b3cde5')}
rect(0,217,540,2,'#213d55');rect(0,233,540,27,'#0c1726')
for(let x=0;x<540;x+=32){rect(x,233,31,2,'#58809a');rect(x+2,240,26,14,'#152c42');for(let j=0;j<3;j++)rect(x+6,242+j*3,18,1,'#050e20')}
const calm=matchMedia('(prefers-reduced-motion: reduce)').matches
function render(ms){
 out.drawImage(layer,0,0);seed=72
 for(let x=47;x<490;x+=39)for(let j=0;j<34;j++){
  out.fillStyle=j%3?'#a1faff65':'#3e94bd';out.fillRect(x+rand()*29,138,2,37)
  let y=(ms*.068+rand()*49)%49
  out.fillStyle='#ccffff9c';out.fillRect(x+rand()*29,138+Math.min(36,y),1,Math.min(37-y,5)>0?Math.min(37-y,5):0)
  out.fillStyle='#caefff68';out.fillRect(x+rand()*33,173+rand()*4+Math.sin(ms*.004+j),3,2)
 }
 for(let i=0;i<500;i++){
  let y=rand()*54,x=rand()*540
  out.fillStyle=x%39<5?'#fcc17485':'#96daff4d';out.fillRect(x+Math.sin(y+ms*.002)*4,177+y,rand()*12,1)
 }
 for(let i=0;i<62;i++){let x=rand()*540,y=rand()*260;out.fillStyle='#d2f6ff99';out.fillRect((x+ms*.006)%540,(y+ms*.012)%260,1,1)}
 if(!calm)setTimeout(()=>requestAnimationFrame(render),65)
}
render(0)
})();
