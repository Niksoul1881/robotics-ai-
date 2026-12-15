import * as T from '../python-lab/three.module.min.js';
import {RoundedBoxGeometry} from '../python-lab/RoundedBoxGeometry.js';

// Project the centres of the raised keys onto the same percentage grid as their HTML labels.
export function panel(canvas){
 const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
 renderer.setPixelRatio(Math.min(1.7,devicePixelRatio));
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-50,50,35,-35,.1,360);
 scene.add(new T.HemisphereLight(0xd4efff,0x365276,1.8));
 const light=new T.DirectionalLight(0xfff0db,2.4);light.position.set(-5,9,6);scene.add(light);
 const grid=new T.GridHelper(200,60,0x36526c,0x233d52);
 grid.position.y=-3.3;scene.add(grid);
 const geo=new RoundedBoxGeometry(1,1,1,2,.095),materials=new Map(),pool=[];
 let count=0,last=[],top=false;
 function box(x,z,y,w,d,h,color,glow=false){
  const key=color+':'+glow;
  if(!materials.has(key))materials.set(key,glow?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color,roughness:.43,metalness:.29}));
  let mesh=pool[count];
  if(!mesh){mesh=new T.Mesh(geo,materials.get(key));pool.push(mesh);scene.add(mesh)}
  mesh.visible=true;mesh.material=materials.get(key);mesh.position.set(x,y,z);mesh.scale.set(w,h,d);count++;
 }
 function render(items,flat){
  last=items;top=flat;count=0;
  const pitch=flat?1.569:1.04,s=Math.sin(pitch);
  camera.position.set(0,125*s,125*Math.cos(pitch));camera.lookAt(0,0,0);
  for(const [a,b,w,h,color,bar] of items){
   const x=a-50,z=(b-50)*.7/s,d=h*.7/s;
   if(bar){
    box(x,z,-.2,w,d,.46,color,true);
    continue;
   }
   box(x,z,-1.62,w+.52,d+.4,1.7,0x101b2a);
   box(x,z,-.82,w,d,.99,0x536e87);
   box(x,z,-.3,w-.5,d-.43,.55,0x152737);
   box(x,z,.02,w-1.28,d-1,.17,0x091b2b);
   box(x,z+d/2,-.91,w*.62,.18,.24,color,true);
   box(x-w*.35,z-d*.36,.16,w*.11,.15,.13,color,true);
  }
  for(let i=count;i<pool.length;i++)pool[i].visible=false;
  renderer.render(scene,camera);
 }
 const ro=new ResizeObserver(()=>{renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);render(last,top)});
 ro.observe(canvas);
 return {render,dispose(){ro.disconnect();grid.dispose();geo.dispose();materials.forEach(m=>m.dispose());renderer.dispose()}};
}
