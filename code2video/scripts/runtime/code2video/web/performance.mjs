/* Deform the aligned lip texture and the visible figure together, using a
   weighted mesh. No OS, remote model, camera feed or generated limb pixels. */
import * as T from "/three.mjs";
export function performanceRig(lips, map, aspect) {
  const r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
  const source=lips(0);r.setSize(source.width,source.height,false);r.setClearColor(0,0);
  const tex=new T.CanvasTexture(source);tex.colorSpace=T.SRGBColorSpace;
  tex.generateMipmaps=false;tex.minFilter=T.LinearFilter;
  const geo=new T.PlaneGeometry(2,2,110,180), attr=geo.attributes.position;
  const rest=attr.array.slice(), terms=[];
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
    }
    for(const pt of map.brows||[]){const g=influence(x,y,pt,ew*.6,ew*.30);add("emphasis",0,-ew*.075*g)}
    if(map.head){const pt=map.head[0],g=influence(x,y,pt,ew*2.65,ew*3.2);
      add("nod",(y-pt[1])*g*.042/aspect,ew*.055*g)}
    for(const pt of map.shoulders||[]){const g=influence(x,y,pt,.20,.23);add("breath",0,-.0045*g)}
    for(const side of ["left","right"])for(const limb of ["arm","leg"]){
      const joints=map[side+"_"+limb];if(!joints)continue;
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
  }
  const sc=new T.Scene(), cam=new T.OrthographicCamera(-1,1,1,-1,.1,4);cam.position.z=1;
  sc.add(new T.Mesh(geo,new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false})));
  return (open,width,t,progress,sceneIndex,voiced)=>{
    lips(open,width);tex.needsUpdate=true;
    const pulse=(t,c,w)=>Math.abs(t-c)<w?(1+Math.cos(Math.PI*(t-c)/w))/2:0;
    const blink=pulse((t+.3)%4.87,.98,.14)+pulse((t+.3)%9.74,7.21,.135);
    const beat=pulse(progress,.24,.21)+.82*pulse(progress,.72,.20);
    const alt=sceneIndex%2===0, a=voiced?beat:0;
    const w={blink:Math.min(1,blink),emphasis:a,nod:voiced?Math.sin(2*Math.PI*progress)*.48+beat*.65:0,
      breath:Math.sin(t*1.65)*.5+.5,leftarm:a*(alt?.4:1),rightarm:a*(alt?1:.4),
      leftleg:a*.3,rightleg:a*.18};
    for(let i=0;i<attr.count;i++){let dx=0,dy=0;for(const [k,x,y] of terms[i]){dx+=w[k]*x;dy+=w[k]*y}
      attr.array[i*3]=rest[i*3]+2*dx;attr.array[i*3+1]=rest[i*3+1]-2*dy;}
    attr.needsUpdate=true;r.render(sc,cam);return r.domElement;
  };
}
