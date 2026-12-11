"""Render a rotating real two-dimensional slice of a Fermat quintic.

The patches satisfy z1**5 + z2**5 = 1 in C^2. This is a slice of the
quintic Calabi-Yau threefold, projected from R^4 into R^3 and then R^2.
Dependencies: numpy, Pillow. Run with --preview for one PNG frame.
"""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / 'assets'
OUT.mkdir(exist_ok=True)
W, H, SCALE = 960, 300, 2
BG = (13, 17, 23)
N = 15
x, y = np.meshgrid(np.linspace(0.001, np.pi / 2 - 0.001, N),
                   np.linspace(-1.0, 1.0, N), indexing='ij')
w = x + 1j * y
patches = []
residual = 0.0
for a in range(5):
    for b in range(5):
        z1 = np.exp(2j*np.pi*a/5) * np.cos(w)**0.4
        z2 = np.exp(2j*np.pi*b/5) * np.sin(w)**0.4
        residual = max(residual, float(np.max(np.abs(z1**5+z2**5-1))))
        patches.append(np.stack([z1.real, z2.real, z1.imag, z2.imag], axis=-1))
P4 = np.array(patches)
assert residual < 1e-12, residual
font_candidates = ['C:/Windows/Fonts/georgia.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf']
font_path = next((p for p in font_candidates if Path(p).exists()), None)
if font_path is None:
    raise FileNotFoundError('Install Georgia or DejaVu Serif to render the name.')
FONT = ImageFont.truetype(font_path, 61*SCALE)

def frame(t):
    theta = t * 2*np.pi
    alpha = np.pi/4 + .16*np.sin(theta)
    p = np.stack([P4[...,0], P4[...,1],
                  np.cos(alpha)*P4[...,2]+np.sin(alpha)*P4[...,3]], axis=-1)
    # Fixed tilt exposes the folds; a full turn creates a seamless loop.
    tilt = -.32
    rx = np.array([[1,0,0],[0,np.cos(tilt),-np.sin(tilt)],
                   [0,np.sin(tilt),np.cos(tilt)]])
    ry = np.array([[np.cos(theta),0,np.sin(theta)],[0,1,0],
                   [-np.sin(theta),0,np.cos(theta)]])
    p = p @ rx.T @ ry.T
    v = np.stack([p[:,:-1,:-1],p[:,1:,:-1],p[:,1:,1:],p[:,:-1,1:]],axis=-2).reshape(-1,4,3)
    center = v.mean(axis=1)
    normals = np.cross(v[:,1]-v[:,0],v[:,3]-v[:,0])
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
    light = np.abs(normals @ np.array([-.35,-.4,.84]))
    blend = np.clip((center[:,0]+center[:,1]*.45+1.7)/3.4,0,1)
    cyan = np.array([75,210,222]); pink = np.array([226,130,202])
    colors = (cyan[None,:]*(1-blend[:,None])+pink[None,:]*blend[:,None])
    colors = np.clip(colors*(.30+.70*light[:,None]),0,255).astype(np.uint8)
    image = Image.new('RGB',(W*SCALE,H*SCALE),BG)
    draw = ImageDraw.Draw(image)
    draw.text((48*SCALE,109*SCALE),'Jiayu Chen',font=FONT,fill=(230,235,241),stroke_width=0)
    perspective = 5.8/(5.8-v[...,2])
    screen = np.stack([710+v[...,0]*perspective*79,
                       150-v[...,1]*perspective*79],axis=-1)*SCALE
    for i in np.argsort(center[:,2]):
        color = tuple(int(q) for q in colors[i])
        edge = tuple(min(255,int(q*.72+19)) for q in color)
        draw.polygon([tuple(q) for q in screen[i]],fill=color,outline=edge,width=1)
    return image.resize((W,H),Image.Resampling.LANCZOS)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    frame(.09).save(OUT/'banner-preview.png')
    print('Polynomial residual:',residual,flush=True)
    if not args.preview:
        frames = [frame(i/100) for i in range(100)]
        # A single palette avoids color flicker between animation frames.
        atlas = Image.new('RGB',(W,H*10))
        for i in range(10): atlas.paste(frames[i*10],(0,H*i))
        palette = atlas.quantize(colors=128)
        indexed = [im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
        indexed[0].save(OUT/'banner.gif',save_all=True,append_images=indexed[1:],
                        duration=100,loop=0,optimize=True,disposal=1)
        with Image.open(OUT/'banner.gif') as check:
            assert check.n_frames == 100 and check.info['loop'] == 0
        print('GIF bytes:',(OUT/'banner.gif').stat().st_size,flush=True)
