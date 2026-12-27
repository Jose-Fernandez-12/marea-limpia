"""Suelos del mar a partir de fotos de Poly Haven (CC0): arena coralina con ondas, pedacería de coral y roca.
Uso: RECURSOS=carpeta blender -b -P blender/suelos.py"""
import bpy, numpy as np, os
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.join(AQUI, '..', 'app', 'texturas'); REC = os.environ['RECURSOS']; T = 1024
def leer(id, suf):
    c = os.path.join(REC, id, 'textures'); f = [x for x in os.listdir(c) if suf in x][0]; i = bpy.data.images.load(os.path.join(c, f)); i.colorspace_settings.name = 'Non-Color'; i.scale(T, T); return np.array(i.pixels[:], np.float32).reshape(T, T, 4)[..., :3]
lin = lambda c: np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4); sr = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 1e-6, None)**(1/2.4)-.055)
def guarda(n, p, q=90): i = bpy.data.images.new(n, T, T); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.concatenate([np.clip(p, 0, 1), np.ones((T, T, 1))], 2).astype(np.float32).ravel()); i.filepath_raw = os.path.join(SAL, n+'.jpg'); i.file_format = 'JPEG'; bpy.context.scene.render.image_settings.quality = q; i.save(quality=q); print('>> textura', n, os.path.getsize(i.filepath_raw)//1024, 'KB')
def tono(c, media, sat=.6, cont=1.): c = lin(c); g = c.mean(2, keepdims=True); c = g+(c-g)*sat; m = c.reshape(-1, 3).mean(0); c = (c/m-1)*cont+1; return sr(np.clip(c*np.float32(media), 0, 1))
def ruido(k, s): # ruido que repite sin costura
    r = np.random.default_rng(s); f = np.fft.fftfreq(T)*T; R = np.hypot(*np.meshgrid(f, f)); a = np.fft.ifft2(np.fft.fft2(r.normal(size=(T, T)))*np.exp(-((R-k)/(k*.45))**2)).real; return a/a.std()
def normal_de(h, f): dx, dy = np.roll(h, -1, 1)-np.roll(h, 1, 1), np.roll(h, -1, 0)-np.roll(h, 1, 0); n = np.stack([-dx*f, -dy*f, np.ones_like(h)], 2); return n/np.linalg.norm(n, axis=2, keepdims=True)
def mezcla(a, b): n = np.stack([a[..., 0]+b[..., 0], a[..., 1]+b[..., 1], a[..., 2]*b[..., 2]], 2); return n/np.linalg.norm(n, axis=2, keepdims=True)
y, x = np.mgrid[0:T, 0:T]/T; w = .055*ruido(2, 5)+.020*ruido(6, 6); fase = 2*np.pi*(13*y+2*x+w*9); on = np.abs(np.sin(fase/2+.35*np.sin(fase)))**1.3; am = np.clip(.62+.30*ruido(3, 7), .12, 1.1); h = -on*am
n0 = leer('coast_sand_01', 'nor_gl')*2-1; n = mezcla(normal_de(h, 9.), n0*np.float32([.8, .8, 1])); c = tono(leer('coast_sand_01', 'diff'), (.50, .455, .365), .55, .9); guarda('suelo_arena', c*(1+.13*(h-h.mean()))[..., None]); guarda('suelo_arena_normal', n*.5+.5, 92)
guarda('suelo_coral', tono(leer('coral_mud_01', 'diff'), (.330, .300, .235), .50, 1.05)); guarda('suelo_coral_normal', leer('coral_mud_01', 'nor_gl'), 92)
guarda('suelo_roca', tono(leer('cliff_side', 'diff'), (.170, .155, .130), .38, 1.05)); guarda('suelo_roca_normal', leer('cliff_side', 'nor_gl'), 92)
