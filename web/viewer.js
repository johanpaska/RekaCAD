import * as T from "three";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
const canvas=document.querySelector("canvas"), main=canvas.parentNode;
const scene=new T.Scene(), camera=new T.OrthographicCamera(-1,1,1,-1,.001,50);
const buttons=[...document.querySelectorAll("nav button")];
const host=typeof acquireVsCodeApi==="function"?acquireVsCodeApi():null;
if(host) document.querySelectorAll("footer a").forEach(link=>{
  link.onclick=e=>{e.preventDefault();host.postMessage({save:link.getAttribute("href")})};
});
const render=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
render.setPixelRatio(Math.min(devicePixelRatio,2));
camera.up.set(0,0,1);
const controls=new OrbitControls(camera,canvas);
controls.enablePan=false;
controls.minZoom=.15; controls.maxZoom=25;
scene.add(new T.HemisphereLight(0xeeffff,0x64788e,1.5));
for(const [x,y,z,k] of [[-2,-3,5,2.3],[3,2,2,1.1],[0,-1,-3,1.4]]){
  const light=new T.DirectionalLight(0xffffff,k);
  light.position.set(x,y,z); scene.add(light);
}
function draw(){render.render(scene,camera)}
function select(i){buttons.forEach((b,j)=>b.setAttribute('aria-pressed',i===j))}
controls.addEventListener("change",draw);
controls.addEventListener("start",()=>select(-1));
const bytes=Uint8Array.from(atob(document.getElementById("data").textContent),c=>c.charCodeAt(0));
new GLTFLoader().parse(bytes.buffer,"",({scene:model})=>{
  const parts=JSON.parse(document.getElementById("components").textContent);
  const box=new T.Box3().setFromObject(model);
  model.position.sub(box.getCenter(new T.Vector3()));
  const size=box.getSize(new T.Vector3()), span=Math.max(...size.toArray());
  model.traverse(m=>{
    if(!m.isMesh)return;
    const part=parts.find(p=>p.id===m.name);
    if(part){part.mesh=m;part.base=m.position.clone()}
    m.material=new T.MeshStandardMaterial({color:part?.color??0x6395b8,roughness:.52,metalness:.14,flatShading:true});
    m.add(new T.LineSegments(new T.EdgesGeometry(m.geometry,25),new T.LineBasicMaterial({color:0x153c57,transparent:true,opacity:.65})));
  });
  scene.add(model);
  const axis=document.querySelector("select"), range=document.querySelector("input[type=range]");
  const edges=document.querySelector("input[type=checkbox]");
  const plane=new T.Plane();
  const measure=document.querySelector("#measure"), readout=document.querySelector("#distance");
  const ray=new T.Raycaster(), marks=new T.Group(), points=[];
  scene.add(marks);
  const bead=new T.SphereGeometry(span*.009,16,12);
  const ink=new T.MeshBasicMaterial({color:0xd95616,depthTest:false});
  const lineInk=new T.LineBasicMaterial({color:0xd95616,depthTest:false});
  function clearMarks(){
    for(const m of marks.children) if(m.isLine)m.geometry.dispose();
    marks.clear();points.length=0;
    readout.textContent=measure.checked?"Pilih dua titik":"";
    canvas.style.cursor=measure.checked?"crosshair":"grab";
    draw();
  }
  measure.onchange=clearMarks;
  let start;
  canvas.addEventListener("pointerdown",e=>{start=[e.clientX,e.clientY]});
  canvas.addEventListener("pointerup",e=>{
    if(!measure.checked||!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>4)return;
    const r=canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),camera);
    const hit=ray.intersectObject(model,true).find(h=>h.object.isMesh&&h.object.visible&&(!axis.value||plane.distanceToPoint(h.point)>=0));
    if(!hit)return;
    if(points.length===2)clearMarks();
    points.push(hit.point);
    const marker=new T.Mesh(bead,ink);
    marker.position.copy(hit.point);marker.renderOrder=4;marks.add(marker);
    if(points.length===2){
      const line=new T.Line(new T.BufferGeometry().setFromPoints(points),lineInk);
      line.renderOrder=3;marks.add(line);
      readout.textContent="Mesh ≈ "+(points[0].distanceTo(points[1])*1000).toFixed(2)+" mm";
    }else readout.textContent="Pilih titik kedua";
    draw();
  });
  function updateCut(){
    const key=axis.value.toLowerCase();
    range.parentNode.hidden=!key;
    render.clippingPlanes=key?[plane]:[];
    if(key){
      const distance=size[key]*Number(range.value)/200;
      plane.normal.set(0,0,0)[key]=-1;
      plane.constant=distance;
      document.querySelector("output").textContent=((distance+box.getCenter(new T.Vector3())[key])*1000).toFixed(2)+" mm";
    }
    model.traverse(m=>{
      if(m.isLineSegments)m.visible=edges.checked;
      if(m.isMesh)m.material.side=key?T.DoubleSide:T.FrontSide;
    });
    draw();
  }
  axis.onchange=()=>{range.value=0;clearMarks();updateCut()};
  range.oninput=()=>{clearMarks();updateCut()};
  edges.onchange=updateCut;
  let resetParts=()=>{};
  if(parts.length){
    const panel=document.createElement("details");
    panel.id="parts";panel.open=main.clientWidth>1000;
    panel.innerHTML='<summary>Komponen</summary><label>Pisahkan <input aria-label="Pisahkan komponen" type="range" min="0" max="100" value="0"></label>';
    main.append(panel);
    const slider=panel.querySelector("input");
    const motion=parts.find(p=>p.motion)?.motion;
    let play,stroke,frame=0;
    function stop(){
      cancelAnimationFrame(frame);
      if(play)play.textContent="Putar";
    }
    if(motion){
      const row=document.createElement("label");
      stroke=document.createElement("input");
      stroke.type="range";stroke.min=0;stroke.max=1000;stroke.value=0;
      stroke.setAttribute("aria-label","Posisi gerak");
      play=document.createElement("button");play.textContent="Putar";
      row.append(stroke,play);panel.append(row);
      stroke.oninput=()=>{stop();slider.value=0;refresh()};
      play.onclick=e=>{
        e.preventDefault();
        if(play.textContent==="Jeda"){stop();return}
        if(+stroke.value===1000)stroke.value=0;
        slider.value=0;play.textContent="Jeda";
        const start=performance.now()-Number(stroke.value)*4;
        function tick(now){
          stroke.value=Math.min(1000,(now-start)/4);
          refresh();
          if(+stroke.value<1000)frame=requestAnimationFrame(tick);else stop();
        }
        frame=requestAnimationFrame(tick);
      };
    }
    const refresh=()=>{
      const ratio=Number(slider.value)/100;
      const t=motion?Number(stroke.value)/1000:0;
      for(const p of parts){
        p.mesh.visible=p.toggle.checked;
        p.mesh.position.copy(p.base).addScaledVector(new T.Vector3(...p.explode),ratio/1000);
        if(p.motion){
          const pivot=new T.Vector3(...motion.pivot).multiplyScalar(.001);
          const axis=new T.Vector3();axis[motion.axis.toLowerCase()]=1;
          p.mesh.quaternion.setFromAxisAngle(axis,T.MathUtils.degToRad(t*motion.angle_deg));
          p.mesh.position.sub(pivot).applyQuaternion(p.mesh.quaternion).add(pivot)
            .addScaledVector(new T.Vector3(...motion.travel),t/1000);
        }
      }
      measure.disabled=axis.disabled=ratio>0||t>0;
      if(ratio>0||t>0){measure.checked=false;axis.value=""}
      clearMarks();updateCut();
    };
    slider.oninput=()=>{stop();if(stroke)stroke.value=0;refresh()};
    for(const p of parts){
      const row=document.createElement("label");
      const toggle=document.createElement("input");
      toggle.type="checkbox";toggle.checked=true;toggle.style.accentColor=p.color;
      toggle.onchange=refresh;p.toggle=toggle;
      const solo=document.createElement("button");
      solo.textContent="Solo";solo.title=p.part_id+" / Rev "+p.revision;
      solo.onclick=e=>{
        e.preventDefault();
        const alone=parts.every(q=>q.toggle.checked===(q===p));
        for(const q of parts) q.toggle.checked=alone||q===p;
        refresh();
      };
      row.append(toggle,p.id,solo);panel.append(row);
    }
    resetParts=()=>{for(const p of parts)p.toggle.checked=true;slider.value=0;slider.oninput()};
  }
  const views=[[0,-1,0],[0,-.000001,1],[1,0,0],null,null,[1,-1.45,1.35]];
  function view(i){
    if(i===5){axis.value="";edges.checked=true;measure.checked=false;resetParts();clearMarks();updateCut()}
    if(views[i]){
      camera.position.set(...views[i]).normalize().multiplyScalar(5);
      camera.zoom=1;controls.update();select(i);
    }else camera.zoom=T.MathUtils.clamp(camera.zoom*(i===3?.8:1.25),.15,25);
    camera.updateProjectionMatrix(); draw();
  }
  buttons.forEach((b,i)=>b.onclick=()=>view(i));
  new ResizeObserver(()=>{
    const w=main.clientWidth,h=main.clientHeight;
    const scale=span*Math.max(1.58/w,(w<760?2.35:1.65)/h)/2;
    render.setSize(w,h); Object.assign(camera,{left:-w*scale,right:w*scale,top:h*scale,bottom:-h*scale});
    camera.updateProjectionMatrix();draw();
  }).observe(main);
  view(5);
  const saved=host?.getState();
  if(saved){
    camera.position.fromArray(saved.position);camera.zoom=saved.zoom;
    axis.value=saved.axis;range.value=saved.range;edges.checked=saved.edges;
    camera.updateProjectionMatrix();controls.update();select(-1);updateCut();
  }
  function remember(){
    host?.setState({position:camera.position.toArray(),zoom:camera.zoom,axis:axis.value,range:range.value,edges:edges.checked});
  }
  controls.addEventListener("end",remember);
  document.addEventListener("change",remember);
  document.querySelector("nav").addEventListener("click",remember);
  host?.postMessage({ready:true});
},()=>document.querySelector('h1').textContent='GLB gagal dimuat');
