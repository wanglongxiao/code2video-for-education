"""Node-level checks for model-independent mouth and performance timing."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "code2video/scripts/runtime/code2video/web"


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js is needed for animation checks")
def test_mouth_pose_continuity_rounding_and_closed_rest():
    script = r'''
import {articulation} from "file://%s/presenter.mjs";
const voice={hz:50,tracks:[{start:1,end:2,aperture:Array(50).fill(200),
  cues:[[0,.2,"D"],[.2,.4,"E"],[.4,.6,"F"],[.6,.8,"A"],[.8,1,"C"]]}]};
const at=t=>articulation(voice,0,t);
const D=at(1.1),E=at(1.3),F=at(1.5),A=at(1.7),C=at(1.9);
if(!(D.open>E.open && E.open>F.open && F.open>A.open && A.open===0)) throw Error("jaw order");
if(!(F.width<E.width && E.width<C.width)) throw Error("lip width order");
if(!(F.round>E.round && E.round>C.round)) throw Error("lip rounding order");
let last=at(1.04),jump=0;
for(let i=0;i<=21;i++){const now=at(1.04+i/24);
  jump=Math.max(jump,Math.abs(now.open-last.open),Math.abs(now.width-last.width),Math.abs(now.round-last.round));
  last=now;}
if(jump>.45) throw Error("mouth discontinuity "+jump);
const silent=articulation({hz:50,tracks:[{start:1,end:2,aperture:Array(50).fill(0),cues:voice.tracks[0].cues}]},0,1.3);
if(silent.open!==0) throw Error("silent mouth must close");
console.log(JSON.stringify({jump,D,E,F,A,C}));
''' % WEB.as_posix()
    result = subprocess.run(["node", "--input-type=module", "-e", script],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "jump" in json.loads(result.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js is needed for animation checks")
def test_performance_weights_are_voiced_meaningful_and_bounded():
    script = r'''
import {performanceWeights} from "file://%s/motion.mjs";
const nod={pose:0,expression:"thinking",gesture:"nod",start:.12,end:.92};
const surprise={pose:0,expression:"surprise",gesture:"none",start:.12,end:.92};
const a=performanceWeights(.7,1.0,.27,0,true,nod,.336);
const b=performanceWeights(.7,1.0,.27,0,false,nod,.336);
const c=performanceWeights(.7,1.0,.27,0,true,surprise,.336);
if(!(a.nod>.6)) throw Error("nod beat missing "+a.nod);
if(!(a.tilt>.25 && a.emphasis<0 && a.smile<0)) throw Error("thinking target missing");
if(b.nod!==0 || b.leftarm!==0) throw Error("silent figure moved expressively");
if(!(b.breath>0 && c.emphasis>a.emphasis)) throw Error("idle breath or surprise missing");
for(const [name,w] of Object.entries({a,b,c})) for(const [key,value] of Object.entries(w))
  if(!Number.isFinite(value) || Math.abs(value)>2) throw Error(name+"."+key+" out of range");
console.log(JSON.stringify({a,b,c}));
''' % WEB.as_posix()
    result = subprocess.run(["node", "--input-type=module", "-e", script],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "nod" in result.stdout


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js is needed for animation checks")
def test_arm_region_leaves_torso_fixed_and_preserves_hand_distances():
    script = r'''
import {armBinding,rotateArm} from "file://%s/motion.mjs";
const joints=[[.72,.35],[.75,.58],[.79,.76]], aspect=.5;
const poly=[[.70,.52],[.92,.52],[.92,.90],[.70,.90]];
if(armBinding(.5,.8,joints,poly,aspect)!==null)throw Error("torso was bound");
if(armBinding(.75,.58,joints,poly,aspect)!==null)throw Error("elbow moved");
const points=[[.80,.80],[.82,.83]];
const moved=points.map(([x,y])=>{
 const binding=armBinding(x,y,joints,poly,aspect);
 const [dx,dy]=rotateArm(binding,1.25,aspect);
 if(dx<=0)throw Error("arm must move outward");
 return [(x+dx)*aspect,y+dy];
});
const before=Math.hypot((points[1][0]-points[0][0])*aspect,points[1][1]-points[0][1]);
const after=Math.hypot(moved[1][0]-moved[0][0],moved[1][1]-moved[0][1]);
if(Math.abs(before-after)>1e-8)throw Error("hand stretched");
if(rotateArm(armBinding(.8,.8,joints,poly,aspect),0,aspect).some(Math.abs))
 throw Error("rest pose moved");
''' % WEB.as_posix()
    result = subprocess.run(["node","--input-type=module","-e",script],
                            capture_output=True,text=True,timeout=30)
    assert result.returncode == 0, result.stderr
