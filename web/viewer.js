import * as T from "three";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
const canvas=document.querySelector("canvas"), main=canvas.parentNode;
const scene=new T.Scene(), camera=new T.OrthographicCamera(-1,1,1,-1,.001,50);
const buttons=[...document.querySelectorAll("button")];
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
  const box=new T.Box3().setFromObject(model);
  model.position.sub(box.getCenter(new T.Vector3()));
  const size=box.getSize(new T.Vector3()), span=Math.max(...size.toArray());
  model.traverse(m=>{
    if(!m.isMesh)return;
    m.material=new T.MeshStandardMaterial({color:0x6395b8,roughness:.52,metalness:.14,flatShading:true});
    m.add(new T.LineSegments(new T.EdgesGeometry(m.geometry,25),new T.LineBasicMaterial({color:0x153c57,transparent:true,opacity:.65})));
  });
  scene.add(model);
  const axis=document.querySelector("select"), range=document.querySelector("input[type=range]");
  const edges=document.querySelector("input[type=checkbox]");
  const plane=new T.Plane();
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
  axis.onchange=()=>{range.value=0;updateCut()};
  range.oninput=edges.onchange=updateCut;
  const views=[[0,-1,0],[0,-.000001,1],[1,0,0],null,null,[1,-1.45,1.35]];
  function view(i){
    if(i===5){axis.value="";edges.checked=true;updateCut()}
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
},()=>document.querySelector('h1').textContent='GLB gagal dimuat');
