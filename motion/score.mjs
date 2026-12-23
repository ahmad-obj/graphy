// Frame-based motion utilities shared by DOM, Remotion and baked DCC keys.
export const curves={
  linear:u=>u,
  accelerate:u=>u*u*u,
  arrive:u=>1-(1-u)**4,
  smooth:u=>u*u*(3-2*u),
  settle:u=>u===1?1:1-Math.exp(-7*u)*(Math.cos(10*u)+.7*Math.sin(10*u))
};
export function sample(keys,frame){
  if(!keys.length||!Number.isFinite(frame)) throw Error('A time and keys are required');
  for(let i=0;i<keys.length;i++){
    const [f,v,curve='smooth']=keys[i];
    if(!Number.isInteger(f)||!Number.isFinite(v)||(i>0&&keys[i-1][0]>=f)||!Object.hasOwn(curves,curve)) throw Error('Check frame, value and outgoing curve');
  }
  if(frame<=keys[0][0])return keys[0][1];
  for(let i=1;i<keys.length;i++){
    const [a,x,curve='smooth']=keys[i-1],[b,y]=keys[i];
    if(frame<=b)return x+(y-x)*curves[curve]((frame-a)/(b-a));
  }
  return keys.at(-1)[1];
}
export function lettering({count,start=0,travel=6,stagger=2,hold=12,frames}){
  if(![count,start,travel,stagger,hold,frames].every(Number.isInteger)||Math.min(start,stagger,hold)<0||Math.min(count,travel,frames)<1)throw Error('Invalid frame budget');
  const landing=start+travel+(count-1)*stagger;
  if(landing+Math.max(1,hold)>frames)throw Error('Final readable pose falls outside shot');
  return Array.from({length:count},(_,i)=>[[start+i*stagger,0,'arrive'],[start+i*stagger+travel,1]]);
}
export function anchored(x,y,screenX,screenY,scale,degrees=0){
  if(![x,y,screenX,screenY,scale,degrees].every(Number.isFinite)||scale<=0)throw Error('Invalid pose');
  const a=Math.cos(degrees*Math.PI/180)*scale,b=Math.sin(degrees*Math.PI/180)*scale;
  return [a,b,-b,a,screenX-a*x+b*y,screenY-b*x-a*y];
}
export function particles(seed,count){
  if(!Number.isSafeInteger(seed)||!Number.isInteger(count)||count<0||count>100000)throw Error('Invalid seed or count');
  let state=seed>>>0;
  const rand=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
  return Array.from({length:count},()=>({angle:rand()*Math.PI*2,r:Math.sqrt(rand()),weight:.25+.75*rand()}));
}
export function ballistics(point,velocity,gravity,seconds){
  if(point.length!==3||velocity.length!==3||gravity.length!==3||seconds<0||![seconds,...point,...velocity,...gravity].every(Number.isFinite))throw Error('Use finite XYZ vectors and elapsed seconds');
  return point.map((x,i)=>x+seconds*velocity[i]+.5*gravity[i]*seconds**2);
}
export function bake(spec){
  const {fps,frames,tracks}=spec;
  if(!Number.isFinite(fps)||fps<=0||fps>120||!Number.isInteger(frames)||frames<1||frames>36000)throw Error('Invalid shot');
  for(const keys of Object.values(tracks)){
    if(!keys.length||keys[0][0]<0||keys.at(-1)[0]>=frames)throw Error('Key outside composition');
  }
  return {fps,frames,tracks:Object.fromEntries(Object.entries(tracks).map(([name,k])=>[name,Array.from({length:frames},(_,i)=>sample(k,i))]))};
}
