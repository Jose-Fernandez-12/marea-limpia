import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
D = os.path.join(AQUI, '..', 'app', 'texturas'); os.makedirs(D, exist_ok=True); limpiar(); g = np.random.default_rng(4)
def png(n, a): h, w = a.shape[:2]; a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2); i = bpy.data.images.new(n, w, h); i.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((h, w, 1))], 2).astype(np.float32).ravel()); i.filepath_raw = os.path.join(D, n+'.png'); i.file_format = 'PNG'; i.save()
def suave(n, f): # ruido que se repite sin costuras
    k = np.fft.fftfreq(n)*n; r = np.hypot(*np.meshgrid(k, k)); e = np.fft.fft2(g.normal(size=(n, n)))*np.exp(-(r/f)**2); a = np.real(np.fft.ifft2(e)); return (a-a.min())/(a.max()-a.min())
n = 512; y, x = np.mgrid[0:n, 0:n]/n*2*np.pi; w = suave(n, 4)*5; ond = (.5+.5*np.sin(9*y+2*np.sin(x)+w*1.3))**1.4; gr = suave(n, 150); h = ond*.75+suave(n, 14)*.35+gr*.12
t = (.35+.5*ond+.25*(suave(n, 10)-.5)+.22*(gr-.5))[..., None]; c = np.array([.86, .70, .47])*(1-t)+np.array([1., .92, .72])*t; png('arena', c)
dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*n/50; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*n/50; N = np.stack([-dx, -dy, np.ones_like(dx)*2.2], -1); N /= np.linalg.norm(N, axis=2, keepdims=True); png('arena_normal', N*.5+.5)
m = 256; q = g.random((30, 2)); Y, X = np.mgrid[0:m, 0:m]/m; X = X+.03*np.sin(2*np.pi*(Y*2)); Y = Y+.03*np.sin(2*np.pi*(X*2)); d = np.sort(np.stack([np.hypot((X-a+.5) % 1-.5, (Y-b+.5) % 1-.5) for a, b in q], -1), -1); e = d[..., 1]-d[..., 0]; png('caustica', np.exp(-e*34)*.85+np.exp(-e*11)*.3)
R = np.hypot(*(np.mgrid[0:128, 0:128]/63.5-1)); i = bpy.data.images.new('halo', 128, 128, alpha=True); a = np.clip(1-R, 0, 1)**1.6; i.pixels.foreach_set(np.concatenate([np.ones((128, 128, 3)), a[..., None]], 2).astype(np.float32).ravel()); i.filepath_raw = os.path.join(D, 'halo.png'); i.file_format = 'PNG'; i.save(); print('>> texturas: ok')
