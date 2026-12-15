import * as T from './three.module.min.js';
import {RoundedBoxGeometry} from './RoundedBoxGeometry.js';
export function createScene(canvas,pick) {
  const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'low-power'});
  renderer.setPixelRatio(Math.min(1.7,devicePixelRatio));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(32,1,.1,100);
  const unit=new T.Group();scene.add(unit);
  const metal=(color,m=.35,r=.55)=>new T.MeshStandardMaterial({color,metalness:m,roughness:r});
  const plain=color=>new T.MeshBasicMaterial({color});
  const black=metal(0x101b22), shell=metal(0x425763),edge=metal(0x6a808b),steel=metal(0x9cadb5,.65,.3);
  const teal=plain(0x77ffe4),amber=plain(0xffac5c),dark=plain(0x06161a);
  const geometry=new Map();
  function add(g,m,x,y,z,parent=unit){
    const o=new T.Mesh(g,m);o.position.set(x,y,z);parent.add(o);return o;
  }
  function box(x,y,z,w,h,d,m,r=0,parent){
    const key=[w,h,d,r].join('/');
    if(!geometry.has(key))geometry.set(key,r?new RoundedBoxGeometry(w,h,d,3,r):new T.BoxGeometry(w,h,d));
    const o=add(geometry.get(key),m,x,y,z,parent);o.receiveShadow=true;o.castShadow=h>.07;return o;
  }
  function disk(x,y,z,r,h,m,parent){
    const o=add(new T.CylinderGeometry(r,r,h,32),m,x,y,z,parent);o.castShadow=h>.06;return o;
  }
  function label(x,y,z,w,d,str,color='#d6e5e8',parent=unit){
    const c=document.createElement('canvas');c.width=Math.round(110*w);c.height=Math.round(110*d);
    const ctx=c.getContext('2d'),texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace;
    texture.anisotropy=4;
    const o=add(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}),x,y,z,parent);
    o.rotation.x=-Math.PI/2;
    o.write=(s,ink=color)=>{
      ctx.clearRect(0,0,c.width,c.height);ctx.fillStyle=ink;ctx.font='bold '+Math.floor(c.height*.79)+'px monospace';
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(s,c.width/2,c.height*.54,c.width*.97);texture.needsUpdate=true;
    };o.write(str);return o;
  }
  const sky=new T.HemisphereLight(0xe4f6ff,0x59748b,1.8);scene.add(sky);
  const sun=new T.DirectionalLight(0xfff0da,2.4);sun.position.set(-5,12,4);scene.add(sun);sun.castShadow=true;
  Object.assign(sun.shadow.camera,{left:-10,right:10,top:10,bottom:-10,near:.1,far:35});sun.shadow.mapSize.set(1024,1024);sun.shadow.normalBias=.018;
  const rim=new T.DirectionalLight(0x79dfff,2.7);rim.position.set(1,3,-7);scene.add(rim);
  const shadow=add(new T.PlaneGeometry(30,26),new T.ShadowMaterial({opacity:.34}),0,-1.03,0);shadow.rotation.x=-Math.PI/2;shadow.receiveShadow=true;
  box(0,-.55,0,12.05,.82,8.05,black,.33);
  box(0,-.19,0,12.1,.12,8.1,steel,.05);
  box(0,.01,0,12.08,.41,8.08,shell,.19);
  box(0,.23,0,11.55,.09,7.62,black,.04);
  box(0,.29,0,11.39,.11,7.48,shell,.05);
  for(const s of [-1,1]){
    box(5.96*s,-.14,0,.34,1.15,7.95,edge,.15);
    for(const z of [-3.65,3.65]){
      disk(s*5.94,.436,z,.11,.025,black);
      disk(s*5.94,.45,z,.081,.017,steel);
      box(s*5.94,.461,z,.126,.012,.021,black).rotation.y=s*.67;
    }
    for(let i=0;i<14;i++)box(s*5.34,.353,-2.9+i*.195,.36,.025,.092,black,.012);
  }
  box(0,.44,-1.58,9.81,.32,3.48,black,.16);
  box(0,.6,-1.58,9.42,.09,3.14,edge,.045);
  box(0,.66,-1.58,9.28,.08,3.02,dark,.04);
  for(let i=0;i<32;i++)box(0,.706,-2.98+i*.09,9.12,.006,.009,plain(0x123037));
  const title=label(0,.73,-2.61,7.6,.38,'POWER','#8ef8da');
  const formula=label(0,.735,-1.55,8.4,1.35,'','#8effd9');
  const sub=label(0,.73,-.55,8.2,.39,'','#ffb76a');
  const glow=new T.PointLight(0x36ffcd,3,6);glow.position.set(0,1.55,-1.55);unit.add(glow);
  const lights=[];
  for(let i=0;i<7;i++){
    box(-4.3+i*.33,.36,3.42,.26,.04,.11,black);
    lights.push(box(-4.3+i*.33,.39,3.42,.2,.025,.065,teal));
  }
  label(0,.36,3.43,3.1,.33,'PY  /  01');
  label(3.55,.36,3.43,2.4,.32,'INDEX  →');
  for(const s of [-1,1]){
    disk(5.3*s,.4,3.13,.27,.12,black);disk(5.3*s,.48,3.13,.2,.075,steel);
    box(5.3*s,.53,3.13,.045,.02,.28,black).rotation.y=.8;
    for(let i=0;i<5;i++)box(5.3*s,.366,.46+i*.4,.12,.02,.26,i<3?teal:amber);
  }
  const keys=[];
  for(let i=0;i<5;i++){
    const group=new T.Group();unit.add(group);
    box(0,.42,0,1.77,.16,2.46,black,.08,group);
    const movable=new T.Group();group.add(movable);
    box(0,.68,0,1.59,.48,2.26,black,.14,movable);
    const material=metal(0xdce9e5,.1,.44);
    const cap=box(0,.94,0,1.53,.39,2.16,material,.16,movable);
    const number=label(0,1.15,0,1.38,.84,'','#0a2834',movable);
    const index=label(0,1.15,-.71,1.29,.37,'','#284750',movable);
    const neg=label(0,1.15,.72,1.29,.37,'','#284750',movable);
    const led=box(0,.372,-1.33,.75,.03,.066,black,0,group);
    group.traverse(o=>o.userData.key=i);
    keys.push({group,movable,material,cap,number,index,neg,led});
  }
  const packet=new T.Group();unit.add(packet);packet.visible=false;
  const chip=box(0,0,0,1.52,.11,.91,teal,.05,packet);
  const value=label(0,.068,0,1.4,.74,'','#0c2330',packet);
  let flight=null,oldStep=0;
  let yaw=.16, pitch=.93, pointer=null, frame, lastTime=0;
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  function render(now){
    const k=reduce?1:1-Math.exp(-Math.min((now-lastTime)/1000,.05)*18);lastTime=now;
    let more=false;
    for(const key of keys){
      const o=key.movable;
      const diff=(key.target||0)-o.position.y;
      o.position.y+=diff*k;
      if(Math.abs(diff)>.002)more=true;
    }
    if(flight){
      const t=Math.max(0,Math.min(1,(now-flight.start)/630));
      const u=t*t*(3-2*t);
      packet.position.set(flight.x*(1-u)+flight.dest*u,1.25+1.15*Math.sin(t*Math.PI)-.45*u,1.78-3.33*u);
      packet.visible=t<1;
      if(t===1){formula.write(flight.line);flight=null;}
      else more=true;
    }
    const distance=Math.max(23+Math.abs(yaw)*3,26.5/camera.aspect);
    camera.position.set(distance*Math.sin(yaw)*Math.cos(pitch),.35+distance*Math.sin(pitch),.6+distance*Math.cos(yaw)*Math.cos(pitch));
    camera.lookAt(0,.35,.6);
    renderer.render(scene,camera);
    frame=more?requestAnimationFrame(render):0;
  }
  function draw(){if(!frame)frame=requestAnimationFrame(render);}
  new ResizeObserver(()=>{
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w||!h)return;
    renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();draw();
  }).observe(canvas);
  const ray=new T.Raycaster();
  function hit(e){
    const b=canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2((e.clientX-b.left)/b.width*2-1,1-2*(e.clientY-b.top)/b.height),camera);
    return ray.intersectObjects(keys.filter(k=>k.group.visible).map(k=>k.group),true)[0]?.object.userData.key;
  }
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);pointer={x:e.clientX,y:e.clientY,yaw,pitch,id:e.pointerId};
  };
  canvas.onpointermove=e=>{
    if(!pointer){canvas.style.cursor=hit(e)==null?'grab':'pointer';return;}
    if(e.pointerId!==pointer.id)return;
    const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;
    if(Math.hypot(dx,dy)>6)pointer.drag=true;
    if(pointer.drag){
      yaw=T.MathUtils.clamp(pointer.yaw-dx*.006,-.73,.73);
      pitch=T.MathUtils.clamp(pointer.pitch+dy*.006,.48,1.56);draw();
    }
  };
  canvas.onpointercancel=()=>{pointer=null;};
  canvas.onpointerup=e=>{
    if(pointer&&!pointer.drag){const i=hit(e);if(i!=null)pick(i);}
    pointer=null;
  };
  return {
    camera(top){yaw=top?0:.16;pitch=top?1.56:.93;draw();},
    update(xs,step,line,caption){
      title.write(['POWER','VALUES [−1]','VALUES [−2]','CHANGE','RETURN','PRINT','OUTPUT'][step]);
      flight=null;packet.visible=false;
      if(!reduce && step===oldStep+1 && (step===2||step===3)){
        const i=xs.length+1-step;
        value.write(xs[i]);chip.material=step===2?teal:amber;
        flight={start:performance.now(),x:keys[i].group.position.x,dest:step===2?-1.5:1.5,line};
        formula.write(step===2?'? − ?':(xs.at(-1)<0?'('+xs.at(-1)+')':xs.at(-1))+' − ?');
      }else formula.write(line);
      oldStep=step;sub.write(caption);
      keys.forEach((key,i)=>{
        key.group.visible=i<xs.length;
        if(!key.group.visible)return;
        key.group.position.set((i-(xs.length-1)/2)*(xs.length===5?1.9:2.08),0,1.78);
        key.number.write(xs[i]);key.index.write('['+i+']');key.neg.write('['+(i-xs.length)+']');
        const left=step>=2&&i===xs.length-1,right=step>=3&&i===xs.length-2;
        key.material.color.set(left?0x58eccd:right?0xffab58:0xc2d5d9);
        key.led.material=left?teal:right?amber:black;
        key.target=left||right?-.17:0;
      });
      lights.forEach((l,i)=>l.material=i<=step?teal:black);draw();
    }
  };
}
