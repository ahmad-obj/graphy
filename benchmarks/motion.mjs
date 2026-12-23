import assert from 'node:assert/strict';
import {sample,bake,particles,anchored,ballistics,lettering} from '../motion/score.mjs';
assert.throws(()=>lettering({count:8,frames:22}));
const keys=lettering({count:8,frames:32});
assert.equal(sample(keys.at(-1),20),1);
assert.equal(sample(keys.at(-1),13),0);
for(let angle=0;angle<360;angle+=11){
 const [a,b,c,d,x,y]=anchored(234,50,360,640,1.71,angle);
 assert(Math.abs(a*234+c*50+x-360)<1e-6&&Math.abs(b*234+d*50+y-640)<1e-6);
}
const s=bake({fps:30,frames:40,tracks:{camera:[[0,0,'smooth'],[30,10]]}});
assert.equal(s.tracks.camera[15],5);assert.equal(s.tracks.camera[39],10);
assert.deepEqual(ballistics([0,0,0],[2,4,10],[0,0,-10],2),[4,8,0]);
assert.deepEqual(particles(3,64),particles(3,64));
assert.throws(()=>bake({fps:30,frames:30,tracks:{x:[[0,1],[30,0]]}}));
console.log('Passed timing, hold, projection anchor, deterministic particles, trajectory and bounds');
