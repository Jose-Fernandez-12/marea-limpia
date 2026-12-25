"""Texturas del agua que se repiten sin costura: olas.png (pendiente y altura de un oleaje con espectro real) y caustica.png (la luz de verdad doblada por esas olas). Uso: blender -b -P blender/agua_tex.py"""
import os, sys, math, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app', 'texturas')
def guarda(n, a):
    h, w = a.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    q = np.ones((h, w, 4), np.float32); q[..., :3] = a if a.ndim == 3 else a[..., None]; im.pixels.foreach_set(q[::-1].ravel()); im.filepath_raw = os.path.join(D, n+'.png'); im.file_format = 'PNG'; im.save(); print('>>', n, a.shape)
def mar(T, semilla, viento, pico, caida, abre): # altura con frentes que siguen al viento
    g = np.random.default_rng(semilla); k = np.fft.fftfreq(T)*T; KX, KY = np.meshgrid(k, k); K = np.hypot(KX, KY); K[0, 0] = 1
    c = (KX*math.cos(viento)+KY*math.sin(viento))/K; P = np.exp(-(pico/K)**2)*K**-caida*(abre+(1-abre)*c**2); P[0, 0] = 0
    h = np.real(np.fft.ifft2(np.fft.fft2(g.normal(size=(T, T)))*np.sqrt(P))); return h/h.std()
def grad(h): return (np.roll(h, -1, 1)-np.roll(h, 1, 1))*.5, (np.roll(h, -1, 0)-np.roll(h, 1, 0))*.5
T = 512; h = mar(T, 7, .6, 5., 4.5, .25); h = h+.18*np.abs(h)**1.4 # crestas algo más agudas que los valles
gx, gy = grad(h); e = 3.2*max(gx.std(), gy.std()); a = (h-h.min())/(h.max()-h.min())
guarda('olas', np.stack([np.clip(gx/e*.5+.5, 0, 1), np.clip(gy/e*.5+.5, 0, 1), a], 2)); print('>> pendiente máxima', round(e*T, 3))
# Cáusticas: una lluvia de fotones atraviesa las olas y cae al fondo; donde se juntan, brilla
M = 512; q = 5; g = np.random.default_rng(21); k = np.fft.fftfreq(M)*M; KX, KY = np.meshgrid(k, k); K = np.hypot(KX, KY); K[0, 0] = 1; A = np.exp(-(np.log(K/6.5)/.42)**2); A[0, 0] = 0
h = np.real(np.fft.ifft2(np.fft.fft2(g.normal(size=(M, M)))*A)); gx, gy = grad(h); L = (grad(gx)[0]+grad(gy)[1]).std(); gx /= L; gy /= L; y, x = np.mgrid[0:M*q, 0:M*q]/q
def lee(a): # bilineal con orilla repetida
    i = np.floor(x).astype(int); j = np.floor(y).astype(int); u = x-i; v = y-j; r = lambda jj, ii: a[jj % M, ii % M]; return (r(j, i)*(1-u)+r(j, i+1)*u)*(1-v)+(r(j+1, i)*(1-u)+r(j+1, i+1)*u)*v
gx, gy = lee(gx), lee(gy); f = np.zeros((M, M))
for d in (-.95, -1.25): # dos profundidades: líneas finas con cuerpo suave
    H, _, _ = np.histogram2d(((y-d*gy) % M).ravel(), ((x-d*gx) % M).ravel(), bins=M, range=((0, M), (0, M))); f += H/H.mean()
k = np.fft.fftfreq(M)*M; KX, KY = np.meshgrid(k, k); f = np.real(np.fft.ifft2(np.fft.fft2(f)*np.exp(-(KX**2+KY**2)/(2*130.**2))))
# conserva la misma distribución de brillos que la textura anterior: todo el juego está calibrado con ella
v = os.path.join(D, 'caustica.png'); ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'caustica_niveles.npy')
if not os.path.exists(ref): im = bpy.data.images.load(v); im.colorspace_settings.name = 'Non-Color'; p = np.sort(np.array(im.pixels)[::4]); np.save(ref, p[np.linspace(0, len(p)-1, 256).astype(int)].astype(np.float32))
niv = np.load(ref); o = np.argsort(np.argsort(f.ravel()))/(M*M-1); guarda('caustica', np.interp(o, np.linspace(0, 1, 256), niv**1.25).reshape(M, M))
