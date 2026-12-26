"""Ajusta cómo importa Godot las texturas: comprimidas para la tarjeta gráfica del teléfono, con mipmaps, y relieve aparte.
También borra las texturas sueltas de modelos que ya cambiaron. Uso: python3 blender/importar.py   (y luego godot --headless --path app --import)"""
import os, re, glob, struct, json
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'); n = q = 0; fino = ('buzo_hombre', 'buzo_mujer')
# Tamaño máximo por importancia, para que el APK y la memoria del teléfono no se disparen: [color, relieve, orm]
GRANDES = {'barco', 'muelle', 'taller', 'tholos', 'muro_basura', 'monton', 'ines', 'bruno', 'lia', 'barrales'}
MEDIOS = {'faro', 'pecio', 'naufragio', 'menhires', 'arco_cueva', 'ruinas_arco', 'pesquero', 'altar_luz', 'arco_marino', 'ballena', 'balsa', 'busto', 'choza', 'costillas', 'farallon_a', 'farallon_b', 'roca_a', 'roca_b', 'roca_c', 'roca_grande', 'columna', 'columna_cueva', 'arco', 'pedestal', 'risco', 'risco_b', 'basalto', 'isla_palma', 'auto_hundido', 'tiburon', 'orca', 'delfin', 'tortuga'}
CHICOS = {'botella', 'lata', 'conserva', 'aerosol', 'lata_aceite', 'botella_vidrio', 'zapato', 'bota', 'vaso_cafe', 'mascarilla', 'chancla', 'pato_hule', 'celular_roto', 'tubo_pvc', 'limpiador', 'cloro', 'garrafa', 'anillos', 'bateria', 'caja_leche', 'mensaje', 'brujula', 'caracol', 'estrella', 'erizo', 'desechos', 'rin', 'galon', 'bidon', 'bidon_metal', 'canasta', 'boya_rota', 'estalactita', 'boya_negra'}
RECORTE = {'ines': 2048, 'bruno': 2048, 'lia': 2048, 'barrales': 2048, 'isla_palma': 1024, 'coral_abanico': 1024} # aquí el orm también recorta pelo, barba y hojas: con menos se deshacen
def topes(m): return (2048, 1024, 1024) if m.startswith(fino) else (2048, 1024, 512) if m in GRANDES else (1024, 1024, 512) if m in MEDIOS else (512, 512, 256) if m in CHICOS else (1024, 512, 512)
nombres = [os.path.basename(g)[:-4] for g in glob.glob(R+'/modelos/*.glb')]
for f in glob.glob(R+'/modelos/*.import')+glob.glob(R+'/texturas/suelo_*.import'):
    if '.glb.' in f: continue
    s = open(f).read(); b = os.path.basename(f); c = {'compress/mode': '2', 'mipmaps/generate': 'true', 'detect_3d/compress_to': '0', 'compress/normal_map': '1' if '_normal.' in b else '2', 'compress/high_quality': 'false'}; t = s
    if '/modelos/' in f:
        m = next((x for x in sorted(nombres, key=len, reverse=True) if b.startswith(x+'_')), ''); c['process/size_limit'] = str(RECORTE[m] if m in RECORTE and '_orm.' in b else topes(m)[1 if '_normal.' in b else 2 if '_orm.' in b else 0])
    for k, v in c.items(): t = re.sub(rf'(?m)^{re.escape(k)}=.*$', f'{k}={v}', t)
    if t != s: open(f, 'w').write(t); n += 1
def imagenes(g): # nombres de las imágenes que trae un glb
    with open(g, 'rb') as a: a.read(12); l, _ = struct.unpack('<II', a.read(8)); j = json.loads(a.read(l))
    return {(i.get('name') or '', i.get('mimeType', '').split('/')[-1].replace('jpeg', 'jpg')) for i in j.get('images', [])}
viv = set()
for g in glob.glob(R+'/modelos/*.glb'): b = os.path.basename(g)[:-4]; viv |= {f'{b}_{i}.{e}' for i, e in imagenes(g)}
for f in glob.glob(R+'/modelos/*.png')+glob.glob(R+'/modelos/*.jpg'):
    if os.path.basename(f) not in viv: os.remove(f); os.path.exists(f+'.import') and os.remove(f+'.import'); q += 1
print(f'>> importar: {n} ajustadas, {q} texturas viejas fuera')
