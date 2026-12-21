/* Frontal anatomy model: anatomical right appears on the viewer's left. */
export function digestiveModel(T,scene,camera,cfg,index) {
  const stage=cfg.lesson.scenes[index].stage;
  scene.fog=null; scene.background=new T.Color("#153c48");
  for(const m of [...scene.children])if(m.geometry?.type==="PlaneGeometry")scene.remove(m);
  const root=new T.Group();scene.add(root);
  const V=(x,y,z=0)=>new T.Vector3(x,y,z);
  const mat=c=>new T.MeshStandardMaterial({color:c,roughness:.54,metalness:.02});
  function add(geo,color){const m=new T.Mesh(geo,mat(color));root.add(m);return m}
  function ell(c,x,y,z,sx,sy,sz){const m=add(new T.SphereGeometry(1,32,24),c);m.scale.set(sx,sy,sz);m.position.set(x,y,z);return m}
  function path(points){return new T.CatmullRomCurve3(points.map(a=>V(...a)),false,"centripetal")}
  function tube(curve,r,c,steps=65){return add(new T.TubeGeometry(curve,steps,r,14,false),c)}
  function body(points,c,depth,z){
    const s=new T.Shape();s.moveTo(...points[0]);for(const row of points.slice(1))s.bezierCurveTo(...row);
    s.closePath();const m=add(new T.ExtrudeGeometry(s,{depth,bevelEnabled:true,bevelSegments:4,
      bevelSize:.055,bevelThickness:.055,curveSegments:22}),c);m.position.z=z;return m;
  }
  body([[0,4.15],[-.57,4.17,-.68,3.66,-.48,3.23],[-.43,3.05,-.25,2.99,-.31,2.76],
    [-.43,2.51,-1.23,2.63,-1.53,2.19],[-1.69,1.87,-1.56,1.18,-1.39,.79],
    [-1.21,.24,-1.28,-.94,-1.39,-1.89],[-1.5,-2.76,-.83,-3.36,0,-3.37],
    [.83,-3.36,1.5,-2.76,1.39,-1.89],[1.28,-.94,1.21,.24,1.39,.79],
    [1.56,1.18,1.69,1.87,1.53,2.19],[1.23,2.63,.43,2.51,.31,2.76],
    [.25,2.99,.43,3.05,.48,3.23],[.68,3.66,.57,4.17,0,4.15]],"#37616a",.11,-.55);
  const mouth=ell("#e99088",0,3.39,.04,.29,.095,.15);
  const es=path([[0,3.39,.08],[.01,2.8,.1],[.02,2.15,.11],[.02,1.54,.12],[.20,1.13,.12]]);
  const esMesh=tube(es,.115,"#e68b83");
  const stomach=body([[.2,1.19],[.22,.99,.43,1.28,.65,1.20],[1.03,1.14,1.02,.65,.77,.42],
    [.60,.23,.30,.13,.12,.27],[-.05,.42,-.15,.37,-.23,.24],[-.35,.28,-.34,.44,-.21,.53],
    [.04,.73,.20,.67,.15,1.08],[.13,1.18,.16,1.20,.20,1.19]],"#ea8589",.22,.10);
  const gastric=path([[.2,1.14,.42],[.55,1.04,.43],[.72,.77,.42],[.53,.55,.43],[.23,.45,.42],[-.23,.27,.41]]);
  const liver=body([[-1.19,.89],[-1.25,1.45,-.52,1.55,.06,1.27],[.22,1.18,.07,1.03,-.12,.95],
    [-.43,.9,-.64,.53,-.98,.54],[-1.16,.52,-1.24,.70,-1.19,.89]],"#aa574d",.22,.18);
  const gall=ell("#86ad59",-.70,.52,.44,.13,.2,.10);
  const pancreas=ell("#f3bb63",.16,.03,.12,.66,.12,.13);pancreas.rotation.z=.17;
  const bile=path([[-.7,.52,.43],[-.54,.42,.45],[-.48,.20,.44],[-.48,-.03,.43]]);
  const duct=path([[.65,.12,.29],[.22,.06,.30],[-.11,.02,.33],[-.48,-.03,.43]]);
  tube(bile,.032,"#a1b852");tube(duct,.023,"#ffe298");
  const small=path([[-.23,.27,.38],[-.48,.22,.37],[-.52,-.04,.35],[-.27,-.16,.32],
    [.55,-.30,.29],[.68,-.52,.3],[.1,-.56,.34],[-.61,-.58,.31],[-.68,-.86,.30],
    [-.1,-.91,.31],[.65,-.94,.30],[.68,-1.24,.3],[-.12,-1.24,.30],[-.66,-1.38,.31],
    [-.52,-1.61,.32],[.32,-1.57,.30],[.67,-1.78,.29],[.30,-2.02,.30],[-.42,-1.96,.31],[-.90,-2.12,.32]]);
  tube(small,.115,"#e1a080",160);
  const colon=path([[-.90,-2.12,.27],[-1.02,-1.64,.24],[-1.04,-.8,.23],[-1.02,-.18,.24],
    [-.82,-.07,.28],[-.27,-.19,.34],[.37,-.20,.31],[.99,-.03,.26],[1.07,-.63,.24],
    [1.02,-1.39,.23],[.99,-2.08,.23],[.71,-2.34,.25],[.18,-2.27,.25],[.02,-2.53,.22]]);
  tube(colon,.175,"#cb878d",110);
  for(let i=0;i<45;i++){const v=colon.getPointAt(i/44);ell("#d99497",v.x,v.y,v.z,.188,.19,.182)}
  const rect=path([[.02,-2.53,.22],[.04,-2.72,.23],[.01,-2.90,.23],[0,-3.08,.24]]);
  tube(rect,.14,"#be7a83");ell("#a65b6b",0,-3.10,.24,.115,.075,.12);
  const bead=ell("#ffe269",0,0,.6,.093,.093,.093);
  const particles=[0,1,2,3,4].map(()=>ell("#a5e5c1",0,0,.65,.035,.035,.035));
  const palette=new T.Color("#ffcb83");
  const segments=[es,gastric,small,colon,rect];
  function tracer(curves,t){let sum=curves.reduce((z,c)=>z+c.getLength(),0),dist=t*sum;
    for(let c of curves){if(dist<=c.getLength())return c.getPointAt(Math.max(0,dist/c.getLength()));dist-=c.getLength()}
    return curves.at(-1).getPointAt(1)}
  const info=[
    [["Mouth",.13,3.40],["Stomach",.83,.75],["Intestines",1,-1.18]],
    [["Mouth",.18,3.38],["Esophagus",.1,2.14]],
    [["Stomach",.80,.78],["To small intestine",-.39,.2]],
    [["Liver",-.82,1.15],["Gallbladder",-.71,.51],["Pancreas",.61,.09]],
    [["Small intestine",.62,-1.23]],
    [["Large intestine",1.05,-1.5],["Rectum",.05,-2.72],["Anus",.03,-3.1]]
  ][stage];
  const labels=[];
  // Keep leader lines apart and end them at the organ, not at another label.
  for(const [i,[name,x,y]] of info.entries()){
    const endY=stage===3?[1.8,.86,-.02][i]:stage===5?[-1.32,-2.48,-3.35][i]:stage===2?[1.12,.1][i]:y;
    const side=stage===3&&i<2?-1:1, endX=side*2.0;
    const line=path([[x,y,.72],[endX*.81,endY,.72],[endX,endY,.72]]);
    tube(line,.012,"#c6dcd5",14);ell("#e9f1d8",x,y,.72,.039,.039,.039);
    labels.push({name,side,at:V(endX,endY,.72)});
  }
  return p=>{
    const t=Math.min(1,p*1.03);const route=stage===0?segments:stage===1?[es]:stage===2?[gastric]:stage===4?[small]:[colon,rect];
    const point=tracer(route,t);bead.position.copy(point);bead.position.z=.63;bead.visible=stage!==3;
    stomach.scale.x=1+(stage===2?.035*Math.sin(p*20):0);
    for(const [i,dot] of particles.entries()){
      dot.visible=stage===3||stage===4;const u=(p*2.8+i*.2)%1;
      if(stage===3){dot.position.copy((i%2?duct:bile).getPointAt(u));dot.position.z+=.09}
      else{dot.position.copy(small.getPointAt(.35+i*.11));dot.position.x+=(i%2?1:-1)*u*.42;dot.position.y+=u*.24;dot.position.z=.5}
    }
    for(const [organ,on] of [[mouth,stage===1],[esMesh,stage===1],[liver,stage===3],[gall,stage===3],[pancreas,stage===3]]){
      organ.material.emissive.copy(palette);organ.material.emissiveIntensity=on?.065*(1+Math.sin(p*9)):0;}
    const focus=[.34,2.38,.67,.55,-1.05,-1.36][stage];
    const dist=[14.1,9.6,7.7,8.8,7.6,9.8][stage];
    const angle=.035*Math.sin(p*2.8);
    camera.position.set(Math.sin(angle)*dist,focus+.07,Math.cos(angle)*dist);
    camera.lookAt(0,focus,0);camera.setViewOffset(cfg.width,cfg.height,-cfg.width*.09,cfg.height*.013,cfg.width,cfg.height);
    camera.updateMatrixWorld();
    return {model:"human-digestive-system",stage,food_in_helper_organs:false,labels:labels.map(l=>{
      const v=l.at.clone().project(camera);return {name:l.name,side:l.side,x:(1+v.x)/2,y:(1-v.y)/2};
    })};
  };
}
