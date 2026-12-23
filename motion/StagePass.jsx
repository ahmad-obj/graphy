import React from 'react';
import {Img,staticFile,useCurrentFrame,useVideoConfig} from 'remotion';

// Expose only the pass PNGs in a dedicated public directory.
export function StagePass({folder='',fps,frames,width,height}) {
  const i=useCurrentFrame();
  const config=useVideoConfig();
  if(fps!==config.fps || width!==config.width || height!==config.height)
    throw Error('Match stage and composition fps and dimensions');
  if(i<0 || i>=frames) return null;
  const frame='frame'+String(i+1).padStart(4,'0')+'.png';
  return <Img src={staticFile(folder ? folder+'/'+frame : frame)}
    style={{position:'absolute',inset:0,width,height}}/>;
}
