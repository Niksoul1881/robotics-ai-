import * as T from '../python-lab/three.module.min.js';
function mergeGeometries(parts){
  const out=new T.BufferGeometry();
  for(const name of ['position','normal']){
    const values=new Float32Array(parts.reduce((n,g)=>n+g.attributes[name].array.length,0));
    let offset=0;
    for(const g of parts){const data=g.attributes[name].array;values.set(data,offset);offset+=data.length;}
    out.setAttribute(name,new T.BufferAttribute(values,3));
  }
  return out;
}
export function createCity(canvas){
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'low-power'});
  renderer.setPixelRatio(Math.min(1.65,devicePixelRatio));
  const scene=new T.Scene(),camera=new T.OrthographicCamera(-16,16,12,-12,.1,140);
  let seed=3187;
  const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const solid=c=>new T.MeshStandardMaterial({color:c,roughness:.82});
  const lit=c=>new T.MeshBasicMaterial({color:c});
  const ground=solid(0x244853),road=solid(0x172b3b),concrete=solid(0x67818b),pale=solid(0xbdd4cf),roof=solid(0x3c5965),green=solid(0x187064),pine=solid(0x205d56),gold=solid(0xe2944e),coral=solid(0xbd624d);
  const aqua=lit(0x68ffe2),warm=lit(0xffc674),red=lit(0xff6548),white=lit(0xdffbff);
  const pieces=new Map();
  function batch(g,m,x,y,z,rz=0,ry=0){
    if(rz)g.rotateZ(rz);if(ry)g.rotateY(ry);g.translate(x,y,z);
    if(!pieces.has(m))pieces.set(m,[]);pieces.get(m).push(g);
  }
  const box=(x,y,z,w,h,d,m,rz=0,ry=0)=>batch(new T.BoxGeometry(w,h,d),m,x,y,z,rz,ry);
  const cyl=(x,y,z,rt,rb,h,m,n=12)=>batch(new T.CylinderGeometry(rt,rb,h,n),m,x,y,z);
  function mesh(g,m,parent=scene){const o=new T.Mesh(g,m);parent.add(o);return o;}
  function wire(points,r,m){
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
    batch(new T.TubeGeometry(curve,20,r,5,false).toNonIndexed(),m,0,0,0);
  }
  const sky=new T.HemisphereLight(0xc3deff,0x597696,1.35);
  const sun=new T.DirectionalLight(0xffdaba,2.1);sun.position.set(-14,14,7);
  const rim=new T.DirectionalLight(0x8de8ff,1.15);rim.position.set(6,5,-12);
  scene.add(sky,sun,rim);
  const sea=new T.ShaderMaterial({transparent:true,uniforms:{t:{value:0},day:{value:0}},
    vertexShader:'varying vec2 p; void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`varying vec2 p;uniform float t;uniform float day;
      void main(){
       float d=length(p);
       float wave=sin(p.x*3.+t+sin(11.*p.y+t*.7))*sin(p.y*18.-t*.6+sin(p.x*4.));
       float glint=smoothstep(.72,1.,wave);
       vec3 base=mix(vec3(.045,.17,.24),vec3(.11,.38,.45),day);
       vec3 c=base+vec3(.15,.43,.48)*glint*.65+vec3(.02,.08,.09)*wave;
       c+=vec3(.25,.55,.53)*smoothstep(.97,1.,sin(d*2.35-t*.36))*.19;
       gl_FragColor=vec4(c,1.-smoothstep(11.,20.,d));
      }`});
  const water=mesh(new T.PlaneGeometry(44,44),sea);water.rotation.x=-Math.PI/2;water.position.y=-.45;
  // Two quays, with a tidal channel between them.
  for(const [cx,w] of [[-5.8,9.3],[5.85,9.1]]){
    box(cx,-.34,0,w,.78,14.4,ground);
    box(cx,.055,0,w+.08,.13,14.46,concrete);
    box(cx,.14,0,w-.24,.08,14.14,road);
    for(let i=0;i<36;i++)box(cx-w/2+.18+i*(w-.36)/35,-.18,7.23,.08,.6,.1,roof);
    for(let i=0;i<20;i++)box(cx-w/2+.24+i*(w-.48)/19,.18,7.05,.14,.08,.09,i%4===0?aqua:concrete);
    for(const z of [-2.4,2.4]){
      for(let x=cx-w/2+.24;x<cx+w/2;x+=.64)box(x,.19,z,.34,.014,.038,warm);
    }
    for(const x of [cx,cx-4.1,cx+4.1]){
      for(let z=-6.8;z<6.9;z+=.6)box(x,.19,z,.035,.01,.26,concrete);
    }
    for(const x of [cx-2.04,cx+2.04])for(const z of [-4.78,0,4.78]){
      box(x,.19,z,3.54,.12,3.96,concrete);
      box(x,.26,z,3.36,.06,3.78,ground);
      for(const s of [-1,1])box(x+s*1.72,.27,z,.042,.032,3.86,roof);
    }
  }
  // Lit windows share one material per district so an uncovered load can dim them.
  const districts=Array.from({length:8},(_,i)=>lit(i%3===0?0x92e9ff:0xffd790));
  const windows=districts.map(m=>m.color.clone());
  const walls=[solid(0x7994a5),solid(0x456377),solid(0x4c7986),solid(0x8da3ab)];
  function tower(x,z,w,d,h,k){
    const facade=walls[Math.floor(rand()*walls.length)], light=districts[k];
    box(x,.29+h/2,z,w,h,d,facade);
    box(x,.3+h,z,w+.09,.12,d+.09,roof);
    box(x,.4+h,z,w*.63,.16,d*.55,concrete);
    if(h>3){box(x+.12,h+.82,z,.048,.96,.048,pale);box(x+.12,h+1.31,z,.09,.11,.09,red);}
    const floors=Math.floor(h/.38);
    for(let j=0;j<floors;j++){
      const y=.53+j*.38;
      for(const s of [-1,1]){
        box(x,y,z+s*d/2,w*.91,.2,.018,road);
        box(x+s*w/2,y,z,.018,.2,d*.91,road);
        for(let l=-1;l<=1;l++){
          if(rand()>.26)box(x+l*w*.28,y,z+s*(d/2+.016),w*.2,.125,.02,light);
          if(rand()>.36)box(x+s*(w/2+.016),y,z+l*d*.28,.02,.125,d*.2,light);
        }
      }
    }
  }
  for(const [k,x,z,height] of [[0,-3.76,-4.78,3],[1,-3.76,0,2.4],[2,3.81,-4.78,5],[3,7.89,-4.78,3],[4,3.81,0,4.6],[5,7.89,0,2.6],[6,7.89,4.78,1.4],[7,3.81,4.78,1.4]]){
    for(const dx of [-.8,.8])for(const dz of [-.89,.89]){
      if(k===7&&dx<0)continue;
      tower(x+dx,z+dz,1.17,1.26,.83+rand()*height,k);
    }
  }
  // Park, small trees and streetlights.
  for(let i=0;i<115;i++){
    const x=i<20?2.45+rand()*.84:(rand()<.5?-1.35:1.55)+rand()*.08;
    const z=i<20?3.2+rand()*3.05:rand()*13.7-6.85;
    if(Math.abs(Math.abs(z)-2.4)<.65)continue;
    const h=.28+rand()*.48;
    cyl(x,.3+h/2,z,.05,.05,h,roof,5);cyl(x,.42+h/2,z,.02,h*.38,h,i%2?pine:green,7);
  }
  for(let i=0;i<20;i++){
    const x=-9.5+i;
    if(Math.abs(x)<1.9)continue;
    for(const z of [-2.9,1.91]){
      box(x,.47,z,.027,.56,.027,concrete);
      box(x,.76,z,.15,.075,.09,warm);
    }
  }

  // Generation district, cooling stacks and transformer yard.
  for(const z of [-5.45,-4]){
    for(const x of [-8.65,-7.12]){
      cyl(x,.89,z,.43,.68,1.22,concrete,24);
      cyl(x,1.73,z,.51,.43,.52,pale,24);
      cyl(x,2,z,.54,.54,.1,coral,24);
      cyl(x,2.06,z,.445,.445,.03,road,24);
    }
  }
  box(-7.82,.94,-.44,2.84,1.31,2.05,roof);
  for(let i=0;i<6;i++)box(-8.99+.46*i,1.68,-.44,.44,.28,2.08,concrete,-.23);
  for(let i=0;i<10;i++)box(-9+i*.26,.98,.597,.15,.69,.03,warm);
  for(const x of [-8.85,-8.15]){
    cyl(x,2.12,-1,.16,.24,3.73,pale);
    for(let y=2;y<4;y+=.52)cyl(x,y,-1,.219,.23,.23,coral);
    cyl(x,4.03,-1,.16,.16,.08,red);
  }
  for(const x of [-8.9,-8,-7.1])for(const z of [1.01,1.46]){
    box(x,.47,z,.66,.35,.34,concrete);
    for(const dx of [-.19,0,.19])cyl(x+dx,.83,z,.044,.058,.44,roof);
  }
  const rotors=[];
  for(const [x,z] of [[-9,3.67],[-6.85,4.7],[-8.75,6.12],[-4.18,5.64]]){
    cyl(x,1.86,z,.065,.16,3.18,pale);
    const rotor=new T.Group();rotor.position.set(x,3.45,z+.14);scene.add(rotor);rotor.rotation.z=rand()*3;
    const hub=mesh(new T.SphereGeometry(.18,12,8),gold,rotor);
    for(let i=0;i<3;i++){
      const g=new T.Group();g.rotation.z=Math.PI*2*i/3;rotor.add(g);
      mesh(new T.CylinderGeometry(.025,.107,1.33,6),pale,g).position.y=.75;
      mesh(new T.CylinderGeometry(.014,.036,.16,6),coral,g).position.y=1.48;
    }
    rotors.push(rotor);
  }
  // Suspension bridges over the channel.
  for(const z of [-2.4,2.4]){
    box(.08,.14,z,3.8,.18,.89,road);
    for(const s of [-1,1]){
      const zz=z+s*.445;
      box(.08,.29,zz,3.8,.12,.08,concrete);
      for(const x of [-1.13,1.3]){
        box(x,.73,zz,.096,2.27,.1,coral);box(x,1.88,zz,.12,.13,.12,warm);
      }
      wire([[-1.95,.36,zz],[-1.13,1.78,zz],[.08,.88,zz],[1.3,1.78,zz],[2.04,.36,zz]],.033,pale);
      for(let j=-4;j<=4;j++){
        const h=.55+.8*(j/4)**2;box(.08+j*.24,.31+h/2,zz,.018,h,.02,concrete);
      }
    }
  }
  for(const x of [-5.7,-1.92,1.98,5.91]){
    for(const s of [-1,1])box(x+s*.18,1.64,1.68,.057,2.95,.07,concrete,s*.105);
    for(let i=0;i<5;i++)box(x,.62+i*.48,1.68,.72-i*.077,.038,.06,concrete);
    for(const y of [2.4,2.95])box(x,y,1.68,.89,.075,.09,pale);
  }
  const spans=[-5.7,-1.92,1.98,5.91];
  for(let i=1;i<spans.length;i++){
    const a=spans[i-1],b=spans[i];
    for(const z of [1.64,1.74])wire([[a,2.95,z],[(a+b)/2,2.53,z],[b,2.95,z]],.023,z===1.64?roof:aqua);
  }
  const packets=Array.from({length:7},()=>mesh(new T.SphereGeometry(.076,8,6),aqua));
  const cars=Array.from({length:18},(_,i)=>{
    const g=new T.Group();scene.add(g);
    mesh(new T.BoxGeometry(.37,.14,.165),[gold,pale,coral,roof][i%4],g);
    mesh(new T.BoxGeometry(.2,.07,.155),ground,g).position.y=.095;
    mesh(new T.BoxGeometry(.035,.06,.153),white,g).position.x=.19;
    return g;
  });
  const boat=new T.Group();scene.add(boat);
  mesh(new T.BoxGeometry(.54,.24,1.46),coral,boat);
  mesh(new T.BoxGeometry(.4,.25,.58),pale,boat).position.set(0,.24,.21);
  mesh(new T.BoxGeometry(.37,.06,.61),warm,boat).position.set(0,.31,.21);
  for(const [m,gs] of pieces){
    const all=gs.map(g=>g.index?g.toNonIndexed():g);
    mesh(mergeGeometries(all),m);
    gs.forEach(g=>g.dispose());all.forEach(g=>g.dispose());
  }
  pieces.clear();
  // Twelve one-MW slots along the west quay. A slot can be partly used.
  const spare=lit(0x64abff),missing=lit(0xff524e),idle=solid(0x344c60);
  const block=new T.BoxGeometry(1,1,1);
  const dock=mesh(block,road);
  dock.scale.set(1.7,.65,12.4);dock.position.set(-11.2,-.08,0);
  const cells=Array.from({length:12},(_,i)=>{
    const z=i-5.5,base=mesh(block,idle);
    base.position.set(-11.2,.34,z);base.scale.set(1.4,.21,.87);
    return [aqua,spare,missing].map(material=>{
      const bar=mesh(block,material);
      return (start,width,height)=>{
        bar.visible=width>1e-8;
        bar.scale.set(1.32,height,.85*width);
        bar.position.set(-11.2,.45+height/2,z+.85*(start+width/2-.5));
      };
    });
  });
  const warning=mesh(new T.RingGeometry(11.95,12.16,96),missing);
  warning.rotation.x=-Math.PI/2;warning.position.y=.12;
  let angle=.47,tilt=.68,drag=null,top=false,level=1,visible=true;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  function cameraFit(){
    const aspect=canvas.clientWidth/canvas.clientHeight;
    const span=Math.max(14.2,13.4/aspect);
    camera.top=span;camera.bottom=-span;camera.left=-span*aspect;camera.right=span*aspect;
    const a=top?0:angle,p=top?1.569:tilt;
    camera.position.set(45*Math.sin(a)*Math.cos(p),45*Math.sin(p),45*Math.cos(a)*Math.cos(p));
    camera.lookAt(0,.2,0);camera.updateProjectionMatrix();renderer.render(scene,camera);
  }
  new ResizeObserver(()=>{
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);cameraFit();
  }).observe(canvas);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;}).observe(canvas);
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,angle,tilt];};
  canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
  canvas.onpointermove=e=>{
    if(!drag||top)return;
    angle=drag[2]-(e.clientX-drag[0])*.008;
    tilt=T.MathUtils.clamp(drag[3]+(e.clientY-drag[1])*.007,.4,.98);
    cameraFit();
  };
  let last=-100;
  function animate(now){
    if(!reduced)requestAnimationFrame(animate);
    if(!visible||now-last<42||document.hidden)return;
    last=now;const t=now*.001;
    sea.uniforms.t.value=t;
    rotors.forEach((g,i)=>g.rotation.z=t*(.55+level*.38)+i*.78);
    cars.forEach((o,i)=>{
      const s=i%2?1:-1;
      o.position.set(s*((i*3.47+t*(.88+i%4*.25))%20-10),.317,(i%3?2.4:-2.4)+s*.19);
      o.rotation.y=s<0?Math.PI:0;
    });
    packets.forEach((o,i)=>{
      const f=(t*level*.5+i*3/packets.length)%3,j=Math.floor(f),p=f-j;
      o.position.set(spans[j]+(spans[j+1]-spans[j])*p,2.99-.42*(1-(p*2-1)**2),1.75);
    });
    boat.position.set(.13,-.32,(t*.56+12)%24-12);
    renderer.render(scene,camera);
  }
  cameraFit();animate(0);
  return {toggle(){top=!top;cameraFit();return top;},
    update(hour,short,planned,reserve,used){
      warning.visible=short>0;
      cells.forEach(([active,standby,deficit],i)=>{
        const part=T.MathUtils.clamp(used-i,0,1);
        active(0,part,1.65);
        standby(part,i<reserve?1-part:0,.76);
        deficit(0,T.MathUtils.clamp(used+short-i,0,1)*(i>=reserve?1:0),2.1);
      });
      const day=Math.max(0,Math.sin(Math.PI*(hour-6)/14));
      sky.intensity=.87+day*1.35;sun.intensity=.78+day*2.35;rim.intensity=1.2+day*.48;
      sun.position.set((hour-13)*2,4+day*12,6);
      sun.color.set(day<.33?0xff9951:0xffe6c6);
      sea.uniforms.day.value=day;
      level=planned/95;
      districts.forEach((m,i)=>{
        const reduction=T.MathUtils.clamp(short/Math.max(1,planned+short)*8-i,0,1);
        m.color.copy(windows[i]).multiplyScalar((1-day*.44)*(1-reduction*.97));
      });
      canvas.parentElement.style.background='radial-gradient(ellipse at 50% 45%,'+(day>.45?'#3d7581':'#284359')+',#0b192c 76%)';
      renderer.render(scene,camera);
    }};
}
