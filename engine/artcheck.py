"""Check design dependencies independently of the editing stack."""
import os
from pathlib import Path
import subprocess
import sys

try:
    import numpy
    from PIL import ImageFont
    for face in ('Sans','SansMono','Serif','Sans-Bold'):
        name = f'DejaVu{face}.ttf'
        ImageFont.truetype(str(Path(os.getenv('GRAPHY_FONTS','')) / name), 20)
except ImportError:
    sys.exit('Run ./setup --art')
except OSError:
    sys.exit(f'Install DejaVu fonts or point GRAPHY_FONTS to the directory containing {name}')
if 'libx264' not in subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],text=True):
    sys.exit('Install FFmpeg with libx264')
print('Ready for meridian, drift and helix')
