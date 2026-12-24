/* Pure performance timing for presenter faces and visible bodies.
   Speech activity drives micro-motion; scene beats and directions layer on top. */
const clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
const smooth = x => { const p=clamp(x); return p*p*(3-2*p); };

export function elbowBinding(x,y,joints,aspect) {
  const [,elbow,wrist]=joints,ux=(wrist[0]-elbow[0])*aspect,uy=wrist[1]-elbow[1];
  const rx=(x-elbow[0])*aspect,ry=y-elbow[1],den=ux*ux+uy*uy;
  const along=den?(rx*ux+ry*uy)/den:0,weight=smooth(along/.28);
  return weight>0?[rx,ry,weight,wrist[0]<elbow[0]?-1:1]:null;
}

// A reviewed arm polygon confines deformation to sleeve and hand pixels.
export function armBinding(x,y,joints,polygon,aspect) {
  let inside=false, distance=Infinity;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
    const a=polygon[j],b=polygon[i];
    if((a[1]>y)!==(b[1]>y) && x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
      inside=!inside;
    const dx=(b[0]-a[0])*aspect,dy=b[1]-a[1],den=dx*dx+dy*dy;
    const u=den?clamp(((x-a[0])*aspect*dx+(y-a[1])*dy)/den):0;
    distance=Math.min(distance,Math.hypot((x-a[0])*aspect-dx*u,y-a[1]-dy*u));
  }
  if(!inside)return null;
  const binding=elbowBinding(x,y,joints,aspect);
  if(binding)binding[2]*=smooth(distance/.003);
  return binding;
}

export function rotateArm(binding,amount,aspect) {
  if(!binding)return [0,0];
  const [x,y,weight,side]=binding,angle=-side*.075*amount;
  const c=Math.cos(angle),s=Math.sin(angle);
  return [(x*c-y*s-x)*weight/aspect,(x*s+y*c-y)*weight];
}
export const bell = (x, center, width) => {
  const distance = Math.abs(x - center);
  return distance < width ? (1 + Math.cos(Math.PI * distance / width)) / 2 : 0;
};

export function performanceWeights(open, time, progress, sceneIndex, voiced, direction,
                                    speechProgress = progress) {
  const audio = voiced ? clamp(open * 1.35) : 0;
  const blinking = (time + .19) % 5.27;
  const doubleBlink = (time + .19) % 12.31;
  const blink = Math.min(1, bell(blinking, .73, .105) +
    bell(doubleBlink, 9.17, .10) + bell(doubleBlink, 9.49, .095));
  const phrase = voiced
    ? .80 * bell(progress, .19, .16) + .52 * bell(progress, .68, .17) : 0;
  const breathing = .5 + .5 * Math.sin(time * 2 * Math.PI / 4.25 + sceneIndex * .55);
  const w = {
    blink,
    smile: 0,
    emphasis: .13 * audio,
    nod: .28 * audio * phrase + .10 * phrase,
    tilt: .055 * Math.sin(time * 1.05 + sceneIndex * .8) * (1 - .45 * audio),
    turn: .08 * audio * Math.sin(2 * Math.PI * (progress - .12)),
    breath: .62 + .34 * breathing + .12 * phrase + .06 * audio,
    leftarm: 0, rightarm: 0, leftleg: 0, rightleg: 0,
  };
  if (direction) {
    const start = Number(direction.start ?? 0), end = Number(direction.end ?? 1);
    const u = end > start ? clamp((speechProgress - start) / (end - start)) : 0;
    const window = voiced ? Math.sin(Math.PI * u) ** 2 : 0;
    const gesture = direction.gesture;
    const hands = {none: [0, 0], nod: [0, 0], thumbs_up: [.14, .52],
      half_turn: [-.31, .35], raise_arm: [.10, 1.25], spread_arms: [.85, .85], palms_together: [-.55, -.55],
      open_palms: [.92, .92], point: [.08, 1.12], clap: [-1, -1], salute: [.06, .66],
      chin_rest: [.08, .15]}[gesture] || [0, 0];
    const clap = gesture === "clap" ? .5 - .5 * Math.cos(2 * Math.PI * 3 * u) : 1;
    w.leftarm += window * hands[0] * clap;
    w.rightarm += window * hands[1] * clap;
    const expression = {thinking: [-.62, -.14], smile: [.32, .95],
      surprise: [1.45, -.08], approval: [.58, .82], neutral: [.12, 0]
    }[direction.expression] || [.12, 0];
    w.emphasis += window * expression[0];
    w.smile = clamp(window * expression[1], -.3, 1);
    const first = bell(u, .27, .16), second = bell(u, .70, .15), rebound = bell(u, .47, .10);
    if (gesture === "nod") {
      w.nod += window * (1.55 * first + .95 * second - .24 * rebound);
      w.tilt += window * (.30 * first - .22 * rebound);
    } else if (gesture === "chin_rest") {
      w.nod += window * (-.58 + .14 * first);
    } else if (gesture === "half_turn") {
      w.turn += window * .85;
      w.tilt += window * .24 * Math.sin(2 * Math.PI * u);
      w.nod += window * .18 * first;
    } else {
      w.nod += window * (.20 * first + .12 * second);
    }
    if (direction.expression === "thinking") {
      w.tilt += window * .50;
      w.turn -= window * .16;
      w.nod += window * .10 * Math.sin(2 * Math.PI * u);
    } else if (direction.expression === "surprise") {
      w.nod -= window * .50 * bell(u, .30, .18);
      w.emphasis += window * .25;
    } else if (direction.expression === "approval") {
      w.nod += window * .42 * second;
      w.breath += window * .12;
    }
    if (gesture === "thumbs_up" || gesture === "raise_arm" || gesture === "salute") {
      w.breath += window * .14;
    }
  }
  w.nod = clamp(w.nod, -1.2, 1.6);
  w.tilt = clamp(w.tilt, -1.1, 1.1);
  w.turn = clamp(w.turn, -1, 1);
  w.emphasis = clamp(w.emphasis, -.85, 1.8);
  w.breath = clamp(w.breath, .1, 1.45);
  return w;
}
