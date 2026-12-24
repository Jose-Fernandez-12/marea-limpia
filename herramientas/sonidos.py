"""Genera los efectos de sonido del juego (sin samples externos)."""
import wave, struct, math, random, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'sonidos'); os.makedirs(D, exist_ok=True); F = 22050
def onda(t, x): return {'sine': math.sin(x), 'square': .6 if math.sin(x) > 0 else -.6, 'triangle': 2/math.pi*math.asin(math.sin(x)), 'saw': (x/math.pi) % 2-1}[t]
def hacer(n, notas):
    L = max(t+d for _, t, d, *_ in notas)+.03; b = [0.]*int(L*F)
    for f, t, d, tipo, v, *fin in notas:
        x = 0
        for i in range(int(d*F)): u = i/(d*F); x += 2*math.pi*(f*((fin[0]/f)**u if fin else 1))/F; b[int(t*F)+i] += onda(tipo, x)*v*min(1, i/180)*math.exp(-4.2*u)
    guardar(n, b)
def guardar(n, b):
    with wave.open(os.path.join(D, n+'.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(F); w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s))*32000)) for s in b))
arp = lambda fs, p, d, t, v: [(f, i*p, d, t, v) for i, f in enumerate(fs)]
hacer('recoge', [(520, 0, .13, 'sine', .5, 940), (1180, .07, .18, 'sine', .3)]); hacer('moneda', arp([880, 1175, 1568, 1760], .06, .25, 'triangle', .4)); hacer('mejora', arp([392, 523, 659, 784, 1046], .08, .5, 'triangle', .35)); hacer('descubre', arp([523, 659, 784, 1046, 1318], .11, .9, 'sine', .3)); hacer('lleno', [(220, 0, .16, 'triangle', .4), (175, .14, .26, 'triangle', .4)])
hacer('paso', [(180, 0, .06, 'square', .16)]); hacer('empuja', [(95, 0, .14, 'square', .3, 60)]); hacer('placa', [(660, 0, .1, 'square', .2), (990, .08, .2, 'square', .2)]); hacer('sala', arp([523, 659, 784, 1046, 784, 1046], .09, .2, 'square', .2)); hacer('pixel', [(900-i*110, i*.07, .09, 'square', .16) for i in range(7)]); hacer('cuac', [(480, 0, .18, 'saw', .3, 250), (440, .2, .22, 'saw', .3, 220)])
m = [0, 7, 12, 7, 3, 10, 15, 10, -4, 3, 8, 3, -2, 5, 10, 5]; N = [(220*2**(q/12), i*.165, .15, 'square', .1) for i, q in enumerate(m)]+[(55*2**(m[i]/12), i*.165, .6, 'triangle', .35) for i in range(0, 16, 4)]; b = [0.]*int(16*.165*F)
for f, t, d, tipo, v in N:
    for i in range(int(d*F)): b[(int(t*F)+i) % len(b)] += onda(tipo, 2*math.pi*f*i/F)*v*min(1, i/180)*math.exp(-4*i/(d*F))
guardar('musica_pixel', b)
random.seed(3); v = u = 0; b = []
for i in range(6*F): v = (v+.02*random.uniform(-1, 1))/1.02; u += (v-u)*.11; b.append(u*5.5)
k = F; c = [b[i]*(i/k)+b[len(b)-k+i]*(1-i/k) if i < k else b[i] for i in range(len(b)-k)]; guardar('mar', c)
