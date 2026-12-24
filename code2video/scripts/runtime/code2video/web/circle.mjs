/* Conserved sectors show why circle area is pi times radius squared. */
export function circleArea(api, index) {
  const {THREE:T,cfg,base,mesh,material,rod,label,V,ease,getCamera,getScene}=api;
  base();
  const scene=getScene(),camera=getCamera(),stage=cfg.lesson.scenes[index].stage;
  const group=new T.Group();group.position.set(0,2.55,0);scene.add(group);
  const r=2.15,n=48,step=2*Math.PI/n,m=n/2;
  const w=2*r*Math.sin(step/2),h=r*Math.cos(step/2);
  const shape=new T.Shape();
  shape.moveTo(0,0);
  shape.lineTo(r*Math.cos(-Math.PI/2-step/2),r*Math.sin(-Math.PI/2-step/2));
  shape.absarc(0,0,r,-Math.PI/2-step/2,-Math.PI/2+step/2,false);
  shape.closePath();
  const geom=new T.ExtrudeGeometry(shape,{depth:.19,bevelEnabled:true,bevelSize:.018,bevelThickness:.016,bevelSegments:2,curveSegments:10});
  geom.translate(0,0,-.095);
  const sectors=[];
  for(let i=0;i<n;i++){
    const part=mesh(geom.clone(),material(i%2?'#e09a62':'#3d8891',.42,.08),[-4.5,0,0],group);
    const edge=new T.LineSegments(new T.EdgesGeometry(part.geometry),new T.LineBasicMaterial({color:i%2?'#8c5b39':'#23555e',transparent:true,opacity:.55}));
    part.add(edge);sectors.push(part);
  }
  const guides=new T.Group();group.add(guides);
  const dot=mesh(new T.SphereGeometry(.065,20,12),material('#fff0b5'),[0,0,.22],guides);
  const radius=rod([0,0,.22],[r,0,.22],.032,'#fff0b5',guides);
  const rt=label(stage===3?'r = 3 cm':'r',.58,'#fff3c5',guides);
  rt.position.set(r*.52,.43,.28);
  const widthLine=rod([-m*w/2,-h/2-.34,.20],[m*w/2,-h/2-.34,.20],.021,'#fff0b5',guides);
  const heightLine=rod([m*w/2+.45,-h/2,.20],[m*w/2+.45,h/2,.20],.021,'#fff0b5',guides);
  const wt=label('≈ πr',.55,'#fff3c5',guides);wt.position.set(0,-h/2-.78,.26);
  const ht=label('≈ r',.51,'#fff3c5',guides);ht.position.set(m*w/2+.68,0,.26);
  const ticks=[];
  for(const x of [-m*w/2,m*w/2])ticks.push(rod([x,-h/2-.43,.21],[x,-h/2-.24,.21],.018,'#fff0b5',guides));
  for(const y of [-h/2,h/2])ticks.push(rod([m*w/2+.35,y,.21],[m*w/2+.55,y,.21],.018,'#fff0b5',guides));
  const disk=new T.Mesh(new T.CylinderGeometry(r,r,.19,128),material('#3d8891',.42,.08));
  disk.rotation.x=Math.PI/2;disk.castShadow=true;group.add(disk);
  const halo=new T.Mesh(new T.RingGeometry(r+.09,r+.13,128),new T.MeshBasicMaterial({color:'#fff0b5',transparent:true,opacity:.4,side:T.DoubleSide}));
  halo.position.z=-.12;group.add(halo);
  const shortest=a=>Math.atan2(Math.sin(a),Math.cos(a));
  return p=>{
    const active=stage===1;
    const q=active?ease((p-.13)/.67):stage===2?1:0;
    const cut=active?ease((p-.03)/.13):1;
    disk.visible=stage===0||stage===3;
    halo.visible=disk.visible;
    sectors.forEach((part,i)=>{
      part.visible=!disk.visible;
      if(part.visible){
        const k=Math.floor(i/2),odd=i%2,initial=i*step;
        const gap=active?(1-cut)*.06:0;
        const x=(k-(m-1)/2)*w+(odd?w/2:0)-w/4;
        const lift=Math.sin(Math.PI*q)*(.20+(i%5)*.045);
        part.position.set(x*q,(odd?-h/2:h/2)*q,lift);
        part.scale.set(1+gap,1+gap,1);
        part.rotation.z=initial+shortest((odd?Math.PI:0)-initial)*q;
      }
    });
    for(const item of [dot,radius,rt])item.visible=disk.visible;
    for(const item of [widthLine,heightLine,wt,ht,...ticks])item.visible=stage===2;
    if(stage===0){dot.position.set(r*p,0,.22);radius.position.x=r*p/2;radius.scale.y=Math.max(.001,p);}
    const wobble=stage===1?Math.sin(Math.PI*p)*.26:0;
    const slide=(p-.5)*(stage===1?.35:.25);
    camera.position.set(stage===1?.35+slide+Math.sin(p*Math.PI)*.1:slide,stage===1?3.65+wobble:3.25,14.0);
    camera.lookAt(V(0,2.55,0));
    if(cfg.media?.characters?.length)
      camera.setViewOffset(cfg.width,cfg.height,-cfg.width*.18,0,cfg.width,cfg.height);
    camera.updateMatrixWorld();
    return {model:'circle-area',stage,sectors:n,radius:r,rearrange_fraction:q,cut_fraction:cut,exact_area:Math.PI*r*r,rectangle_is_limit:true,camera:camera.position.toArray()};
  };
}
