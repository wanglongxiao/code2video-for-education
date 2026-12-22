/* Eight permanent places: replacing a chicken changes the feet, never the heads. */
export function farm(T,scene,camera,cfg,index){
  const stage=cfg.lesson.scenes[index].stage, sphere=new T.SphereGeometry(1,24,16),
    box=new T.BoxGeometry(1,1,1),cyl=new T.CylinderGeometry(1,1,1,36),mats={};
  function obj(parent,geo,color,x,y,z,a,b,c){
    const mat=mats[color]??=new T.MeshStandardMaterial({color,roughness:.73});
    const mesh=new T.Mesh(geo,mat);mesh.position.set(x,y,z);mesh.scale.set(a,b,c);parent.add(mesh);return mesh;
  }
  function ball(g,c,x,y,z,a,b,d){return obj(g,sphere,c,x,y,z,a,b,d)}
  function slab(c,x,y,z,a,b,d){return obj(scene,box,c,x,y,z,a,b,d)}
  function group(g){const v=new T.Group();g.add(v);return v}
  scene.fog=null;scene.background=new T.Color("#cbded0");
  for(const m of [...scene.children])if(m.geometry?.type==="PlaneGeometry")scene.remove(m);
  slab("#a8c594",0,-.4,1,70,.55,55);
  for(let i=-6;i<=6;i++){
    ball(scene,i%2?"#a4c7a0":"#89b89f",i*3,.3,-9,4.2,2.3+.4*Math.cos(i),2);
    slab("#bf9d72",i*2.2,.65,-4,.13,1.9,.18);
  }for(const y of [.42,1.04])slab("#d8ba8e",0,y,-4,29,.14,.14);
  for(const [z,y] of [[-1.55,.62],[1.65,.04]]){
    slab("#cfa778",.25,y,z,9.5,y+.32,2.7);slab("#eed6a4",.25,y+(y+.32)/2,z,9.58,.12,2.74);
  }
  function animal(g,r){
    const a=group(g),fur=r?"#f2e4d3":"#f9c85b";
    for(let s of [-1,1]){
      ball(a,r?"#d7bcac":"#db8b51",s*.24,.10,.26,.16,.1,.23);
      if(r)ball(a,"#d8c0ad",s*.47,.12,-.16,.14,.11,.21);
    }
    ball(a,fur,0,.55,0,.58,.50,.45);ball(a,fur,0,.97,.14,.46,.43,.40);
    for(const s of [-1,1]){
      if(r){ball(a,fur,s*.21,1.52,.10,.13,.44,.12).rotation.z=-s*.15;
        ball(a,"#da9d98",s*.21,1.55,.18,.063,.28,.06).rotation.z=-s*.15;
        ball(a,"#fff1df",s*.09,.86,.47,.12,.09,.07);}
      else ball(a,"#edab48",s*.48,.62,.12,.16,.30,.22).rotation.z=s*.28;
      ball(a,"#41352f",s*.18,1.04,.485,.053,.067,.042);
      ball(a,"#ffffff",s*.18-.012,1.06,.515,.015,.016,.008);
    }
    if(r)ball(a,"#c58582",0,.93,.536,.064,.046,.035);
    else{ball(a,"#ed9545",0,.91,.51,.13,.07,.13);
      for(const j of [-1,0,1])ball(a,"#c9513e",j*.105,1.39-Math.abs(j)*.043,.10,.075,.14,.09);}
    return a;
  }
  const slots=[];
  for(let i=0;i<8;i++){const g=group(scene),back=i<4;
    g.position.set(-3.12+(i%4)*2.24,back?1.19:.30,back?-1.58:1.65);
    obj(g,cyl,"#dac196",0,0,0,.79,.13,.79);const hen=animal(g,false),rabbit=animal(g,true);
    const egg=ball(g,"#7da8a1",0,.69,0,.42,.57,.39);slots.push({hen,rabbit,egg});}
  return p=>{
    let rabbits=0;
    slots.forEach(({hen,rabbit,egg},i)=>{
      const j=i-4;const q=stage===3&&j>=0&&j<3?1:stage===2&&j>=0&&j<3?
          Math.max(0,Math.min(1,(p-[.27,.52,.77][j])/.08)):0;
      const r=q>=.5;egg.visible=stage===0;hen.visible=stage>0&&!r;rabbit.visible=stage>0&&r;
      if(r)rabbits++;
      const model=r?rabbit:hen;model.scale.setScalar(1-.62*Math.sin(Math.PI*q));
      model.position.y=.085+.27*Math.sin(Math.PI*q)+.015*Math.sin(9*p+i);model.rotation.y=.11*Math.sin(7*p+i);
    });
    const dist=(cfg.width/cfg.height<1.3?1.55:1)*(cfg.shots[index]==="detail"?.96:1);
    camera.position.set(.45+.30*Math.sin(p*2.5),5.8*dist,13.4*dist);
    camera.lookAt(.25,1.2,0);camera.setViewOffset(cfg.width,cfg.height,-cfg.width*.16,0,cfg.width,cfg.height);
    camera.updateMatrixWorld();return {model:"farm_count",stage,heads:8,feet:stage===0?null:16+2*rabbits,rabbits};
  };
}
