import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,useVideoConfig,Sequence} from 'remotion';
const clamp=x=>Math.max(0,Math.min(x,1));
const ease=x=>1-(1-clamp(x))**4;
const defaults={width:1280,height:720,cards:[
 {frames:62,kicker:'01    /    SEISMIC RECORD',title:'A quiet shift.',mode:'wave',ink:'#e5f79e',paper:'#132a29'},
 {frames:58,kicker:'02    /    DISPLACEMENT',title:'A sudden turn.',mode:'orbit',ink:'#242124',paper:'#ff6545'},
 {frames:75,kicker:'03    /    AFTERSHOCK',title:'A new rhythm.',mode:'pulse',ink:'#2034bc',paper:'#f6f1de'}]};
function Card({card:c,index}){
 const f=useCurrentFrame(),{width:w,height:h}=useVideoConfig(),m=Math.min(w,h),p=f/c.frames,t=ease(f/23),portrait=w<h;
 const cx=w*(portrait?.5:.73),cy=h*(portrait?.36:.48),size=m*.36;
 return <AbsoluteFill style={{background:c.paper,color:c.ink,fontFamily:'DejaVu Sans',overflow:'hidden'}}>
 <svg width={w} height={h} style={{position:'absolute'}}>
 <g transform={`translate(${cx},${cy}) scale(${.35+.65*t}) rotate(${p*22})`} stroke={c.ink} fill="none" strokeWidth={m*.002}>
 {Array.from({length:48},(_,i)=>{
 let u=i/47,a=u*Math.PI*2+p*3,r=size*(.7+.26*Math.sin(a*5+p*6));
 if(c.mode==='orbit')return <ellipse key={i} rx={size} ry={size*(.12+.5*u)} transform={`rotate(${u*165*t+p*90})`}/>;
 if(c.mode==='pulse')return <circle key={i} cx={Math.cos(a)*r*.64} cy={Math.sin(a)*r*.64} r={size*(.11+.21*(1+Math.sin(4*a)))}/>;
 let y=(u-.5)*size*1.65,b=size*Math.sin(a*1.5+p*5);
 return <path key={i} d={`M ${-size} ${y} C ${-size*.38} ${y+b*2} ${size*.3} ${y-b*1.6} ${size} ${y}`}/>;
 })}</g></svg>
 <div style={{position:'absolute',top:h*.07,left:w*.06,right:w*.06,fontSize:m*.024,letterSpacing:m*.005,borderTop:'2px solid',paddingTop:m*.018,fontWeight:700}}>{c.kicker}</div>
 <div style={{position:'absolute',left:w*.055,bottom:h*.1,fontSize:Math.min(m*.135,w*(portrait?.87:.46)/Math.max(...c.title.split(' ').map(s=>s.length))/.69),fontWeight:700,lineHeight:1,letterSpacing:'-.07em'}}>
 {c.title.split(' ').map((word,i)=><div key={i} style={{overflow:'hidden',paddingRight:12,paddingBottom:5}}><div style={{transform:`translateY(${110*(1-ease((f-2*i)/16))}%)`}}>{word}</div></div>)}</div>
 <div style={{position:'absolute',bottom:h*.048,left:w*.06,width:w*.88*p,height:3,background:c.ink}}/>
 </AbsoluteFill>
}
function Film({cards}){let at=0;return cards.map((card,index)=>{const from=at;at+=card.frames;return <Sequence key={index} from={from} durationInFrames={card.frames}><Card {...{card,index}}/></Sequence>})}
registerRoot(()=> <Composition id="Graphy" component={Film} fps={30} defaultProps={defaults} calculateMetadata={({props})=>({width:props.width,height:props.height,durationInFrames:props.cards.reduce((n,c)=>n+c.frames,0)})}/>);
