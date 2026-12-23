import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame} from 'remotion';
import {StagePass} from '../motion/StagePass';
function Probe(){
  const frame=useCurrentFrame();
  return <AbsoluteFill style={{background:frame<5?'black':'white'}}>
    <StagePass width={320} height={180} fps={30} frames={10}/>
  </AbsoluteFill>;
}
registerRoot(()=> <Composition id="Bridge" component={Probe} width={320} height={180} durationInFrames={10} fps={30}/>);
