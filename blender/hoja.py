import bpy, numpy as np, os, sys
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vistas'); n = sys.argv[sys.argv.index('--')+2:]; sal = sys.argv[sys.argv.index('--')+1]; col = 5; F = []
for q in n: i = bpy.data.images.load(os.path.join(A, q+'.png')); w, h = i.size; F.append(np.array(i.pixels[:], np.float32).reshape(h, w, 4)[:, :h])
t = 360; F = [f[np.linspace(0, len(f)-1, t).astype(int)][:, np.linspace(0, f.shape[1]-1, t).astype(int)] for f in F]
while len(F) % col: F.append(np.ones((t, t, 4), np.float32)*F[0][0, 0])
T = np.concatenate([np.concatenate(F[i:i+col], 1) for i in range(0, len(F), col)][::-1], 0); o = bpy.data.images.new('h', T.shape[1], T.shape[0]); o.pixels.foreach_set(T.ravel()); o.filepath_raw = sal; o.file_format = 'PNG'; o.save()
