/* Deform the aligned lip texture and the visible figure together, using a
   weighted mesh. No OS, remote model, camera feed or generated limb pixels. */
import * as T from "/three.mjs";
import {performanceWeights,armBinding,elbowBinding,rotateArm} from "/motion.mjs";

export function performanceRig(lips, map, aspect, mouth=[]) {
  const r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  const source=lips(0);r.setSize(source.width,source.height,false);r.setClearColor(0,0);
  const layers=[];
  for(const side of ["left","right"]){
    const polygon=map[side+"_arm_region"],joints=map[side+"_arm"];
    if(!polygon||!joints)continue;
    const mask=document.createElement("canvas");mask.width=source.width;mask.height=source.height;
    const mc=mask.getContext("2d"), data=mc.createImageData(mask.width,mask.height);
    for(let y=0;y<mask.height;y++)for(let x=0;x<mask.width;x++){
      if(armBinding((x+.5)/mask.width,(y+.5)/mask.height,joints,polygon,aspect))
        data.data[(y*mask.width+x)*4+3]=255;
    }
    mc.putImageData(data,0,0);
    const cut=document.createElement("canvas");cut.width=source.width;cut.height=source.height;
    const cc=cut.getContext("2d");cc.drawImage(source,0,0);
    cc.globalCompositeOperation="destination-in";cc.drawImage(mask,0,0);
    layers.push({name:side+"arm",mask,cut});
  }
  const body=document.createElement("canvas");body.width=source.width;body.height=source.height;
  const bc=body.getContext("2d");
  function updateBody(){
    bc.clearRect(0,0,body.width,body.height);bc.drawImage(source,0,0);
    bc.globalCompositeOperation="destination-out";
    for(const layer of layers)bc.drawImage(layer.mask,0,0);
    bc.globalCompositeOperation="source-over";
  }
  updateBody();
  const tex=new T.CanvasTexture(body);tex.colorSpace=T.SRGBColorSpace;
  tex.generateMipmaps=false;tex.minFilter=T.LinearFilter;
  const geo=new T.PlaneGeometry(2,2,110,180), attr=geo.attributes.position;
  const rest=attr.array.slice(), terms=[], armBindings=[];
  function influence(x,y,pt,rx,ry) {
    const d=((x-pt[0])*aspect/rx)**2+((y-pt[1])/ry)**2;
    return d<1?(1-d)**2:0;
  }
  const ew=map.eyes?Math.hypot((map.eyes[1][0]-map.eyes[0][0])*aspect,map.eyes[1][1]-map.eyes[0][1]):.09;
  for(let i=0;i<attr.count;i++){
    const x=(rest[i*3]+1)/2,y=(1-rest[i*3+1])/2;
    const termsHere=[]; const add=(name,dx,dy)=>{if(dx||dy)termsHere.push([name,dx,dy])};
    for(const pt of map.eyes||[]){
      const g=influence(x,y,pt,ew*.53,ew*.28);
      add("blink",0,(pt[1]-y)*g*1.5);
      // A small cheek/eye-corner lift gives a smile that reaches the eyes.
      const eyeSmile=influence(x,y,pt,ew*.72,ew*.36);
      add("smile",(pt[0]<.5?1:-1)*ew*.009*eyeSmile/aspect,-ew*.014*eyeSmile);
    }
    for(const pt of map.brows||[]){const g=influence(x,y,pt,ew*.6,ew*.30);add("emphasis",0,-ew*.075*g)}
    for(const [j,pt] of mouth.entries()) if(j!==1){
      const g=influence(x,y,pt,ew*.35,ew*.28);
      add("smile",(j===0?-1:1)*ew*.028*g/aspect,-ew*.048*g);
    }
    if(map.head){
      const pt=map.head[0],g=influence(x,y,pt,ew*2.45,ew*2.95);
      const rx=(x-pt[0])*aspect,ry=y-pt[1];
      // Rigid-like local head motion around the face center: translation,
      // small rotation (tilt) and yaw (turn), damped before reaching shoulders.
      add("nod",0,ew*.050*g);
      add("tilt",-ry*g*.050/aspect,rx*g*.050);
      add("turn",ew*.060*g,0);
    }
    for(const pt of map.shoulders||[]){const g=influence(x,y,pt,.20,.23);add("breath",0,-.0075*g)}
    const bindings=[];
    for(const side of ["left","right"])for(const limb of ["arm","leg"]){
      const joints=map[side+"_"+limb];if(!joints)continue;
      const polygon=limb==="arm"?map[side+"_arm_region"]:null;
      if(polygon){
        const binding=elbowBinding(x,y,joints,aspect);
        if(binding)bindings.push([side+"arm",binding]);
        continue;
      }
      const [top,mid,end]=joints,ux=(end[0]-mid[0])*aspect,uy=end[1]-mid[1],len=ux**2+uy**2;
      const t=Math.max(0,Math.min(1,(((x-mid[0])*aspect)*ux+(y-mid[1])*uy)/len));
      const near=[mid[0]+t*ux/aspect,mid[1]+t*uy];
      const radius=limb==="arm"?.083:.11;
      const g=influence(x,y,near,radius,radius)*t;
      const sign=end[0]<.5?-1:1;
      add(side+limb,sign*(limb==="arm"?.039:.008)*g/aspect,-(limb==="arm"?.022:.005)*g);
      const sh=influence(x,y,mid,radius*1.4,.15);
      add(side+limb,sign*.008*sh/aspect,-.007*sh);
    }
    terms.push(termsHere);
    armBindings.push(bindings);
  }
  const sc=new T.Scene(), cam=new T.OrthographicCamera(-1,1,1,-1,.1,4);cam.position.z=1;
  sc.add(new T.Mesh(geo,new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false})));
  for(const layer of layers){
    const map=new T.CanvasTexture(layer.cut);map.colorSpace=T.SRGBColorSpace;
    map.generateMipmaps=false;map.minFilter=T.LinearFilter;
    layer.geometry=geo.clone();layer.attr=layer.geometry.attributes.position;
    const part=new T.Mesh(layer.geometry,new T.MeshBasicMaterial({
      map,transparent:true,depthWrite:false,depthTest:false}));
    part.renderOrder=1;sc.add(part);
  }
  return (open,width,t,progress,sceneIndex,voiced,direction,speechProgress=progress,round=0)=>{
    lips(open,width,round);updateBody();tex.needsUpdate=true;
    const w=performanceWeights(open,t,progress,sceneIndex,voiced,direction,speechProgress);
    for(let i=0;i<attr.count;i++){
      let dx=0,dy=0;
      for(const [k,x,y] of terms[i]){dx+=w[k]*x;dy+=w[k]*y}
      attr.array[i*3]=rest[i*3]+2*dx;attr.array[i*3+1]=rest[i*3+1]-2*dy;
      for(const layer of layers){
        const binding=armBindings[i].find(([name])=>name===layer.name)?.[1];
        const [x,y]=rotateArm(binding,w[layer.name],aspect);
        layer.attr.array[i*3]=rest[i*3]+2*(dx+x);
        layer.attr.array[i*3+1]=rest[i*3+1]-2*(dy+y);
      }
    }
    attr.needsUpdate=true;
    for(const layer of layers)layer.attr.needsUpdate=true;
    r.render(sc,cam);return r.domElement;
  };
}
