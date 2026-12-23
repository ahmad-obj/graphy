from editor import *
import time
with tempfile.TemporaryDirectory() as d:
 p=P(d);f=p/'source.mp4';edit=p/'edit.json'
 ff('-f','lavfi','-i','testsrc2=size=320x240:rate=24:duration=3','-f','lavfi','-i','sine=frequency=320:duration=3','-c:v','libx264','-c:a','aac',f)
 for name,s,n in [('micro',{'seconds':.1},100),('short',{'seconds':.3},30),('ramp',{'seconds':.8,'speed':2},5),('caption',{'seconds':2,'title':'Would you take the last train home tonight?'},1)]:
  save(edit,dict(size=[360,640],shots=[dict(src=str(f),**s)]*n))
  start=time.monotonic();out=render(edit,False)
  print(name,time.monotonic()-start,run('ffprobe','-v','error','-show_entries','stream=duration,nb_frames','-of','csv',out),flush=True)
  assert abs(duration(out)-n*s['seconds'])<.04
  assert int(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',out))==round(n*s['seconds']*30)
  if name=='caption':
   font,size,lines=fit_title(s['title'],360,640)
   assert len(lines.splitlines())==2 and ' '.join(lines.splitlines())==s['title']
   ff('-i',out,'-frames:v',1,p/'after.png')
 mismatch=p/'short-picture.mp4'
 ff('-i',f,'-filter_complex','[0:v]trim=duration=1[v]','-map','[v]','-map','0:a',mismatch)
 assert abs(video_duration(mismatch)-1)<.05
 save(edit,dict(size=[360,640],shots=[dict(src=str(mismatch),seconds=3)]))
 try:render(edit,False)
 except ValueError as exc:assert 'beyond' in str(exc)
 else:raise AssertionError('Accepted footage with missing picture')
 print('Mismatched stream guard passed')
