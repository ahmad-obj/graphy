"""Private A/B evidence for time-matched revisions. No inferred creative score."""
import json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from editor import info,video_duration,audio,stamp,cache,save

def comparecut(before,after,*times):
    pair=[Path(before),Path(after)]
    length=min(map(video_duration,pair))
    moments=list(map(float,times))
    if not 1<=len(moments)<=8 or not all(0<=t<length for t in moments) or moments!=sorted(set(moments)):
        raise ValueError('Supply 1–8 increasing seconds shared by both cuts')
    key=[stamp(__file__),*[stamp(f) for f in pair],moments]
    out=cache(key,'.comparecut.json')
    sheet=out.with_suffix('.jpg')
    if out.exists() and sheet.exists():return json.loads(out.read_text())
    board=Image.new('RGB',(232*len(moments),552),'#131518')
    draw=ImageDraw.Draw(board)
    sound=[]
    for row,file in enumerate(pair):
        v=next(s for s in info(file)['streams'] if s['codec_type']=='video')
        ratio=v['width']/v['height']
        w,h=round(min(224,246*ratio)),round(min(246,224/ratio))
        for col,t in enumerate(moments):
            data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',file,'-frames:v','1','-vf',f'scale={w}:{h}','-pix_fmt','rgb24','-f','rawvideo','-'])
            if not data:raise ValueError('No frame at requested time. Move earlier.')
            x,y=232*col,276*row
            board.paste(Image.frombytes('RGB',(w,h),data),(x+(232-w)//2,y+(246-h)//2))
            draw.text((x+10,y+249),f'{"AB"[row]}   {t:.3f} s',fill='white')
        sound.append(subprocess.check_output(['ffmpeg','-v','error','-i',file,'-map','0:a:0','-c:a','pcm_f32le','-f','hash','-hash','sha256','-']) if audio(file) else None)
    result=dict(sheet=str(sheet),times_s=moments,delta_duration_s=round(video_duration(after)-video_duration(before),4),
                decoded_audio='absent on one or both' if None in sound else 'identical' if sound[0]==sound[1] else 'different',
                review=['Muted opening — what is already clear before the first change?',
                        'Which version keeps attention on the intended action? Check intervening motion at speed.',
                        'Audio only — does the cue anticipate or obscure the payoff?',
                        'Full playback — record the weakest interval, evidence and one proposed revision.'],
                preference='unverified')
    board.save(sheet,quality=94)
    save(out,result)
    return result
