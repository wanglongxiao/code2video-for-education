/* Warp a small patch of the actual portrait. No independent avatar or face service. */
const clamp = x => Math.min(1, Math.max(0, x));

export function aperture(voice, scene, time) {
  const track = voice?.tracks[scene];
  if (!track || time <= track.start || time >= track.end) return 0;
  const pos = Math.max(0, (time-track.start)*voice.hz-.5), k = Math.floor(pos);
  const a = track.aperture[k] || 0, b = track.aperture[k+1] || 0;
  // Ease the boundaries even when a source is closely trimmed.
  return ((a+(b-a)*(pos-k))/255)*clamp((time-track.start)/.045)*clamp((track.end-time)/.07);
}

// [relative jaw opening, lip width, rounding] for nine recognizer mouth shapes.
const poses={A:[0,.98,.08],B:[.13,.98,.12],C:[.48,1.02,.15],D:[.95,.94,.08],
             E:[.46,.72,.62],F:[.21,.55,.90],G:[.055,.92,.22],H:[.30,.90,.20],X:[0,1,0]};
const smooth = x => { const a=clamp(x); return a*a*(3-2*a); };
const blend = (a,b,f) => a.map((value,i)=>value+(b[i]-value)*f);
export function articulation(voice,scene,t) {
  const track=voice?.tracks[scene], energy=aperture(voice,scene,t), cues=track?.cues;
  const rest={open:energy,width:1,round:0,shape:"X"};
  if(!cues?.length || t<=track.start || t>=track.end) return rest;
  const local=t-track.start, i=cues.findIndex(c=>local<c[1]);
  if(i<0 || local<cues[i][0])return {open:0,width:1,round:0,shape:"X"};
  const [start,end,shape]=cues[i], base=poses[shape]||poses.X;
  const length=Math.max(.001,end-start);
  // Anticipatory coarticulation spans about three output frames at 24 fps.
  // Short cues overlap both ramps instead of snapping open and closed.
  const lead=Math.min(.060,Math.max(.030,length*.65)), release=Math.min(.065,Math.max(.035,length*.65));
  const previous=i>0&&Math.abs(cues[i-1][1]-start)<.001?poses[cues[i-1][2]]:null;
  const following=i+1<cues.length&&Math.abs(cues[i+1][0]-end)<.001?poses[cues[i+1][2]]:null;
  let pose=base.slice();
  if(previous && local-start<lead){
    pose=blend(previous,pose,.5+.5*smooth((local-start)/lead));
  }
  if(following && end-local<release){
    pose=blend(pose,following,.5*(1-smooth((end-local)/release)));
  }
  const voiced=clamp(energy*11), jaw=pose[0]*(.46+.54*energy)*voiced;
  return {open:jaw<.012?0:jaw,width:1+(pose[1]-1)*(.70+.30*clamp(energy*1.5)),
          round:pose[2],shape};
}

export function presenterRig(image, marks, drawSize) {
  const canvas = document.createElement("canvas");
  // Work at screen resolution plus a small margin for antialiasing.
  const scale = Math.min(1, drawSize*1.5/image.width);
  const w = canvas.width = Math.max(1,Math.round(image.width*scale));
  const h = canvas.height = Math.max(1,Math.round(image.height*scale));
  const ctx = canvas.getContext("2d", {willReadFrequently:true});
  ctx.drawImage(image,0,0,w,h);
  const [[x0,y0],[xm,ym],[x1,y1]] = marks.map(([x,y])=>[x*w,y*h]);
  const width = Math.hypot(x1-x0,y1-y0);
  const ex=(x1-x0)/width, ey=(y1-y0)/width, nx=-ey, ny=ex;
  const mid=((xm-x0)*ex+(ym-y0)*ey)/width;
  const bend=((xm-x0)*nx+(ym-y0)*ny)/(mid*(1-mid));
  const patch = Math.ceil(.42*width+3);
  const left=Math.max(0,Math.floor(x0-patch)), top=Math.max(0,Math.floor(Math.min(y0,ym,y1)-patch));
  const pw=Math.min(w-left,Math.ceil(x1+patch)-left);
  const ph=Math.min(h-top,Math.ceil(Math.max(y0,ym,y1)+patch)-top);
  const rest=ctx.getImageData(left,top,pw,ph), out=ctx.createImageData(pw,ph);
  const src=rest.data, dst=out.data;
  const points=[];
  for(let y=0;y<ph;y++) for(let x=0;x<pw;x++) {
    const rx=left+x-x0, ry=top+y-y0, u=(rx*ex+ry*ey)/width;
    if(u<=0 || u>=1) continue;
    const seam=bend*u*(1-u), v=rx*nx+ry*ny-seam;
    const radius=width*(v<0?.15:.38);
    if(Math.abs(v)>radius || src[(y*pw+x)*4+3]<80) continue;
    const taper=Math.sin(Math.PI*u)**.82;
    points.push([x,y,v,radius,taper]);
  }
  // Bilinear sampling retains the lip's texture and avoids stepping by whole pixels.
  function sample(x,y,c) {
    x=Math.max(0,Math.min(pw-1,x));y=Math.max(0,Math.min(ph-1,y));
    const i=Math.floor(x),j=Math.floor(y),fx=x-i,fy=y-j;
    const a=4*(j*pw+i),b=4*(j*pw+Math.min(i+1,pw-1));
    const step=j+1<ph?4*pw:0;
    return (1-fy)*(src[a+c]*(1-fx)+src[b+c]*fx)+fy*(src[a+step+c]*(1-fx)+src[b+step+c]*fx);
  }
  return (open,spread=1,round=0) => {
    if(open < .008) {
      ctx.putImageData(rest,left,top);
      return canvas;
    }
    const rounding=clamp(round), effectiveSpread=spread*(1-.18*rounding*open);
    const profile=.82+.70*rounding, upperShare=.25-.05*rounding;
    dst.set(src);
    for(const [x,y,v,radius,taper] of points) {
      const u=((left+x-x0)*ex+(top+y-y0)*ey)/width;
      const adjusted=(u-.5)/effectiveSpread+.5;
      const gap=width*.25*open*(adjusted>0&&adjusted<1?Math.sin(Math.PI*adjusted)**profile:0);
      const upper=-gap*upperShare, lower=gap+upper;
      const offset=v<0?upper:lower;
      const inside=v>upper && v<lower;
      const shift=inside ? v : offset*(1-clamp((Math.abs(v)-Math.abs(offset))/(radius-Math.abs(offset))))**2;
      const i=(y*pw+x)*4;
      const lining=inside?clamp(Math.min(v-upper,lower-v)+.2):0;
      for(let c=0;c<3;c++){
        const pixel=sample(x-nx*shift,y-ny*shift,c);
        // The cavity takes its hue from the subject's seam; do not paint synthetic teeth.
        const cavity=pixel*[.30,.17,.20][c]+[23,7,11][c];
        dst[i+c]=pixel+(cavity-pixel)*lining;
      }
    }
    ctx.putImageData(out,left,top);
    return canvas;
  };
}
