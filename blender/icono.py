import bpy, numpy as np, os
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'); i = bpy.data.images.load(os.path.join(A, 'icono_frente.png')); n = i.size[0]; f = np.array(i.pixels[:], np.float32).reshape(n, n, 4)
y, x = np.mgrid[0:n, 0:n]/n; r = np.hypot(x-.62, y-1.05); q = (x-.62)/(1.45-y*.9); ra = np.clip(.5+.5*np.sin(q*30)*np.sin(q*11+1), 0, 1)**2*np.clip(y*1.4-.25, 0, 1)*np.clip(1-abs(q)*1.7, 0, 1); k = np.exp(-r*r*2.4)+.34*ra
bg = np.stack([.01+.42*k, .20+.62*k, .36+.56*k, np.ones_like(x)], -1).clip(0, 1).astype(np.float32)
def g(p, a): h = a.shape[0]; o = bpy.data.images.new('x', h, h, alpha=True); o.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); o.filepath_raw = os.path.join(A, p); o.file_format = 'PNG'; o.save()
al = f[..., 3:]; m = bg.copy(); m[..., :3] = bg[..., :3]*(1-al)+f[..., :3]*al; g('icono.png', m); g('icono_fondo.png', bg)
k = np.zeros_like(f); s = int(n*.7); q = np.linspace(0, n-1, s).astype(int); o = (n-s)//2; k[o:o+s, o:o+s] = f[q][:, q]; g('icono_capa.png', k); q = np.linspace(0, n-1, 192).astype(int); g('icono_192.png', m[q][:, q])
