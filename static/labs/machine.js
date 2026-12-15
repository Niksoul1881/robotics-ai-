import * as T from '../python-lab/three.module.min.js';
import {RoundedBoxGeometry} from '../python-lab/RoundedBoxGeometry.js';
export function machine(canvas,positions){
 const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
 renderer.setPixelRatio(Math.min(1.7,devicePixelRatio));
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-15,15,10,-10,.1,120);
 scene.add(new T.HemisphereLight(0xcdeaff,0x35415c,1.7));
 const sun=new T.DirectionalLight(0xfff1de,2.4);sun.position.set(-6,10,6);scene.add(sun);
 const rim=new T.DirectionalLight(0x56baff,2);rim.position.set(6,4,-5);scene.add(rim);
 const colors={selected:0xffdd85,good:0x42ffcd,wrong:0xff8953,empty:0x98b4d7,idle:0x476779};
 const metal=c=>new T.MeshStandardMaterial({color:c,roughness:.48,metalness:.34});
 const lit=c=>new T.MeshBasicMaterial({color:c});
 const dark=metal(0x101f2d),edge=metal(0x57738b),body=metal(0x273c51),screen=metal(0x0a1926);
 const mats=Object.fromEntries(Object.entries(colors).map(([k,c])=>[k,lit(c)]));
 const geometries=new Map();
 function add(g,m,parent){
  const mesh=new T.Mesh(g,m);parent.add(mesh);return mesh;
 }
 function block(parent,x,y,z,w,h,d,m,r=.08){
  const id=[w,h,d,r].join();
  if(!geometries.has(id))geometries.set(id,new RoundedBoxGeometry(w,h,d,2,r));
  const o=add(geometries.get(id),m,parent);o.position.set(x,y,z);return o;
 }
 const modules=positions.map(()=>{
  const g=new T.Group();scene.add(g);
  block(g,0,-.8,0,7.52,.62,3.8,dark,.24);
  block(g,0,-.5,0,7.14,.6,3.64,edge,.24);
  block(g,0,-.22,0,6.98,.49,3.52,body,.18);
  block(g,0,.03,0,6.3,.16,2.93,screen);
  const strip=block(g,0,-.54,1.87,4.7,.12,.08,mats.idle);
  const lamp=block(g,-2.74,.16,-1.23,.56,.05,.12,mats.idle);
  for(const s of [-1,1]){
   block(g,s*3.59,-.41,0,.5,.5,1.2,dark);
   for(let j=0;j<5;j++)block(g,s*3.29,.04,j*.38-.76,.14,.08,.19,dark);
   for(const t of [-1,1])block(g,s*3.23,.045,t*1.48,.13,.09,.13,edge);
  }
  return {g,strip,lamp};
 });
 const grid=new T.GridHelper(80,80,0x24465c,0x1b3447);grid.position.y=-1.38;scene.add(grid);
 const sphere=new T.SphereGeometry(.21,12,10);
 let routes=[],current=[],links=[],top=false,raf=0,base=0;
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const draw=()=>renderer.render(scene,camera);
 function animate(t){
  if(!base)base=t;
  const phase=(t-base)/1550;
  routes.forEach(({curve,packet,delay})=>{
   const f=(phase-delay)%1.6;
   packet.visible=f>=0&&f<=1;
   if(packet.visible)packet.position.copy(curve.getPoint(f));
  });
  draw();
  if(phase<5&&!reduced.matches)raf=requestAnimationFrame(animate);
 }
 function clear(){
  cancelAnimationFrame(raf);
  for(const {pipe,packet} of routes){scene.remove(pipe,packet);pipe.geometry.dispose()}
  routes=[];
 }
 function render(nodes,lines,overhead){
  current=nodes;links=lines;top=overhead;clear();
  const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;
  renderer.setSize(w,h,false);
  const pitch=top?1.569:1.04,s=Math.sin(pitch),c=Math.cos(pitch);
  camera.position.set(0,50*s,50*c);camera.lookAt(0,0,0);camera.updateProjectionMatrix();
  const point=([x,y])=>new T.Vector3((x-50)*.3,0,(y-50)*.2/s);
  modules.forEach(({g})=>g.visible=false);
  for(const [i,color] of nodes){
   const {g,strip,lamp}=modules[i];g.visible=true;g.position.copy(point(positions[i]));
   g.scale.z=.87/s;strip.material=lamp.material=mats[color];
  }
  for(const [a,b,color] of lines){
   const start=point(positions[a]),end=point(positions[b]);
   start.x+=3.62;end.x-=3.62;start.y=end.y=-.4;
   const mid=(start.x+end.x)/2;
   let curve=new T.CubicBezierCurve3(start,new T.Vector3(mid,-.4,start.z),new T.Vector3(mid,-.4,end.z),end);
   if(color==='empty'){
    const bypass=new T.Vector3(-3.85,-.4,0);
    curve=new T.CurvePath();
    curve.add(new T.CubicBezierCurve3(start,new T.Vector3(-5.3,-.4,start.z),new T.Vector3(-5.6,-.4,0),bypass));
    curve.add(new T.LineCurve3(bypass,end));
   }
   const pipe=add(new T.TubeGeometry(curve,48,.078,8,false),mats[color],scene);
   const packet=add(sphere,litWhite,scene);packet.visible=false;
   routes.push({pipe,packet,curve,delay:a<3?0:.62});
  }
  base=0;draw();
  if(routes.length&&!reduced.matches)raf=requestAnimationFrame(animate);
 }
 const litWhite=lit(0xffffff);
 const resize=new ResizeObserver(()=>render(current,links,top));resize.observe(canvas);
 return {render,dispose(){
  resize.disconnect();clear();grid.dispose();sphere.dispose();
  for(const g of geometries.values())g.dispose();
  for(const m of [dark,edge,body,screen,litWhite,...Object.values(mats)])m.dispose();
  renderer.dispose();
 }};
}
