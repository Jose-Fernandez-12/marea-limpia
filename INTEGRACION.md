# Integración v0.4: base Claude (0.3) + buzo moderno y cambios de Antigravity

- **Rama:** `feat/integracion`, creada desde `feat/oceano-historia` (`df1c723`, v0.3).
- **Fuente de lo integrado:** `feat/buzo-historia` (`6385e47`, hecha por Antigravity sobre `031397c`).
- **Cómo se integró:** sin `git merge`. Los assets nuevos se trajeron con `git checkout feat/buzo-historia -- <ruta>`. En los archivos que cambiaron las dos ramas manda la versión de la base, y la lógica de Antigravity se portó a mano.

## Qué se trajo de Antigravity

### Assets (commit `a97bc1f`)

| Qué | Archivos |
|---|---|
| Buzo moderno | `app/modelos/buzo_hombre.glb`, `buzo_mujer.glb` (con texturas de color y relieve), `blender/buzo_v3.py`, `buzo_hombre.blend`, `buzo_mujer.blend` |
| Herramientas 3D | `tool_pinzas`, `tool_cuchillo`, `tool_linterna`, `tool_aspiradora`, `tool_sonar` (`.glb` y `.blend`), `blender/herramientas_v3.py` |
| Basura nueva | `ancla_oxidada`, `boya_rota`, `celular_roto`, `chancla`, `mascarilla`, `silla_playa`, `tubo_pvc`, `vaso_cafe` (`.glb` y `.blend`), `blender/basura_v3.py` |
| Zonas ocultas | `pecio.glb`, `ruinas_arco.glb`, `arco_cueva.glb` (y sus `.blend`), `blender/zonas_ocultas_v3.py` |
| Sonidos | `app/sonidos/aspiradora.wav`, `historia.wav`, `secreto.wav`, `herramientas/sonidos.py` |
| Vistas de Blender | `blender/vistas/*.png` de todos los modelos nuevos |

### Lógica portada a mano a los archivos de la base

**Buzo moderno jugable** (`principal.gd`):
- Reemplaza al buzo amarillo y rojo. `_montar_buzo()` arma de nuevo, cada vez que cambias de buzo, el modelo, el AnimationPlayer, la mano (`BoneAttachment3D` en `mano.R`), los materiales y las herramientas.
- **Elección hombre/mujer** en la portada (junto a "Al agua") y en la pestaña **Equipo**. Se guarda en la partida (`est.genero`), incluso si eliges en la portada antes de empezar. Las partidas v3 de Antigravity conservan su género al migrar.
- **Movimientos realistas de Antigravity:**
  - inclinación hacia donde nada, rolido en las curvas y un recorte del cuerpo distinto mientras usa una herramienta;
  - clip `superficie` al nadar arriba y `caminar` en tierra y en el barco;
  - burbujas que salen de la boquilla (`_boca_buzo`).
- Los pies del modelo nuevo están en su origen. Por eso se ajustó la posición del modelo dentro del buzo y no las alturas del mundo.
- **Nilo sigue siendo el protagonista.** Sus diálogos muestran el retrato del buzo moderno que elegiste (`foto_buzo_hombre.png` y `foto_buzo_mujer.png`, renderizados con la sección `retratos` de `auto.gd`). La ilustración de la pantalla de carga (`blender/portada.py`, ahora con `buzo_hombre`) se volvió a renderizar con el buzo moderno.

**Herramientas 3D animadas:**
- Las 5 herramientas `tool_*` cuelgan del hueso de la mano, igual que en Antigravity, y se usan con los clips `usar_cuchillo`, `usar_pinzas`, `usar_sonar`, `usar_linterna` y `usar_aspiradora`.
- Se integraron en el sistema de herramientas de la base: se usan con el botón de acción al cortar redes, liberar animales, romper barreras, sabotear, aspirar montones y levantar basura pesada.
- Efectos:
  - el cuchillo, las pinzas y la aspiradora sueltan burbujas en cada golpe;
  - la aspiradora tiene su sonido;
  - la luz de la linterna sale de la linterna;
  - el sonar lanza el pulso desde el aparato.

**Basura:** los 8 tipos nuevos se suman al catálogo (20 en total) y aparecen en el fondo, a flote y en las playas.

**Shader** (`cuerpo.gdshaderinc`): de Antigravity se tomaron solo los términos de neopreno oscuro, metal y cristal con brillo propio. Se conserva el `interior` de las cuevas de la base.

**Tres zonas ocultas con historia**, como misiones secundarias dentro de los 6 capítulos de Nilo. Usan los textos de Antigravity, adaptados a la voz de Nilo y a los personajes de la base.

| Zona | Dónde | Capítulo | Misión |
|---|---|---|---|
| **Cueva de Cristal** (fusionada con la Gruta de los Cristales) | Detrás de la barrera de la gruta (98, 12) | 3. El farero | 6 residuos dentro de la gruta, luego liberar a la **Tortuga Guardiana** con el cuchillo. Al terminar, los cristales de la cueva y el arco se encienden. |
| **Pecio «Estrella del Sur»** | Al este del Banco Pesquero (−85, −175), 18 m | 5. Lo que esconde el naufragio | Leer la **bitácora del capitán J. Barrales** en el timón y sacar 6 restos pesados (pinzas y cuchillo). Luego liberar a **Vela, la mantarraya** del pecio. |
| **Santuario «La Promesa de la Marea»** | Al norte de la bahía (5, 178), 16 m | 2. Los encerrados | 6 residuos, luego usar el **sonar** frente al altar para despertar la perla. |

Las misiones están integradas en el sistema de la base, no en uno aparte:
- Comparten la **única pestaña Historia**: cada misión aparece dentro de su capítulo con sus pasos, su progreso y un botón *Seguir*. Si aún no la descubres, muestra un rumor.
- Se cuentan con los diálogos (`charla`) y los rótulos de la base. Nunca detienen la historia principal.
- En el **mapa** y el **minimapa** aparecen como rombos con su letra: cian si están en curso y oro si están completadas. Con el sonar, un anillo o un "?" marca dónde hay algo escondido.
- Una **estrella cian** en pantalla apunta al siguiente objetivo de la misión cuando estás cerca.
- Antes de su capítulo una zona no se descubre: si llegas nadando, solo aparece un aviso de que hay algo escondido. Antes de llegar a su paso no se adelanta nada: el animal atrapado no se dibuja, y su basura en el mapa y su rótulo de zona permanecen ocultos.
- **Retos nuevos de Antigravity:** *Explorador secreto* y *Guardián de las leyendas*. *Guardia oceánica* pasa a 10 rescates.
- Al completar una zona se enciende como en Antigravity: halo, partículas y un cardumen que gira alrededor.

## Qué se descartó y por qué

| De Antigravity | Decisión | Por qué |
|---|---|---|
| Mapa de 300 m (`LADO`, `LIMITE`) y sus coordenadas de zonas | No | La base ya tiene el mapa de 576 m. Las zonas se colocaron en lugares libres y planos del mapa grande (sondeo del terreno). |
| "Bolsas" de terreno aplanado en `altura()` | No | En la base las alturas vienen horneadas en `mundo/alturas.res`. Las zonas se pusieron sobre fondo que ya es plano. |
| Tarjeta de historia aparte (`historia_card`) y su pestaña Historia propia | No | El encargo pide un solo sistema. Las misiones usan los diálogos, rótulos y pestaña de la base. |
| Botón de herramienta en el HUD (tecla F) y `herramienta_activa` | No | En la base las herramientas se usan por contexto con el botón de acción. Un segundo botón duplicaría la misma función. |
| `app/modelos/buzo.glb` y `blender/buzo.blend` (los 2 binarios en conflicto) | Manda la base | El `buzo.glb` de Antigravity es idéntico byte a byte a `buzo_hombre.glb` (verificado con `cmp`), así que no se pierde nada. El jugador ya no usa `buzo.glb`. |
| Clips viejos `tallar`, `cortar`, `jalar`, `apuntar` y `celebrar`; animación de pinzas de la base (`jalar`) | Se queda Antigravity | Esos clips estaban hechos para el esqueleto del buzo viejo. Con el buzo moderno la animación de pinzas de Antigravity es la única que encaja y se ve mejor. Los nombres viejos se traducen al clip más parecido (`CLIP_RESPALDO`), sin errores de "animación no encontrada". |
| Modelos viejos de herramientas (`cuchillo`, `pinzas`, `sonar_mano`, `aspiradora`, `linterna`) | Reemplazados | Los `tool_*` combinan con el traje moderno. El **cepillo de coral** de la base se conserva porque Antigravity no tiene equivalente y usa el clip `usar_cuchillo`. |
| Cueva de Cristal como zona aparte | Fusionada | Se solapa con la Gruta de los Cristales: ambas son cuevas de cristal. De la base quedan la cueva explorable, la barrera, Ocho y el Guardián Pulpo. De Antigravity, el arco de cristal en la boca, el brillo de los cristales, la historia, la Tortuga Guardiana y los 6 residuos. |
| Cambios de Antigravity a rescates de la base (renombre de `rescate_medusa`, posiciones) | No | La base ya tiene sus 8 rescates con nombre. Solo se sumaron los 2 de las zonas. |
| Cambios de alturas del barco y la tierra (+.02, `barco_cubierta_off .755`) | No | Se resolvió con el desfase del modelo, sin tocar el mundo de la base. |
| `capturas/p2_*`, `portada.png`, `s_mapa_v2.png` de Antigravity | No | Son capturas de la otra rama. Las de esta integración están en `capturas/integracion/`. |
| Progreso de zonas ocultas de partidas v3 | No se migra | Las zonas cambiaron de lugar y los id de su basura no coinciden. Sí se conservan monedas, mejoras, herramientas, rescates válidos y el **género**. |

## Resultados de pruebas

Godot 4.8, macOS.
- `godot --headless --path app --import`: sin errores.
- `--check-only` de los scripts: sin errores.
- `herramientas/probar-app.sh`, todas las secciones por defecto:

| Sección | Resultado | Qué cubre |
|---|---|---|
| `mecanica` | 43 ok, 0 fallos | 20 tipos de basura, toda la basura al alcance, zonas completas, barreras, viajes, migraciones v1/v2/v3 (incluye género) |
| `historia` | 69 ok, 0 fallos | La historia completa de Nilo desde cero, en 74 s de reloj (el límite es 115 s) |
| `criaturas` | 24 ok, 0 fallos | Las 23 especies |
| `integracion` (nueva) | 49 ok, 0 fallos | Ver el detalle abajo |
| `fps` | 154–397 fps en la Mac | Bahía 154, jardín 171, bosque 195, banco 305, fosa 397, isla 206 |

Secciones extra: `ui` 0 fallos, `limpio` 0 fallos y `retratos` 0 fallos.

La sección `integracion` comprueba:
- elegir buzo en la portada y en Equipo, y que la elección se guarde y se cargue;
- que la mano tenga las 6 herramientas y que cada una se use con su clip y se vea en la mano;
- llegar a las 3 zonas ocultas sin chocar con roca y dentro del traje inicial;
- que ninguna zona se descubra antes de su capítulo, aunque llegues nadando;
- que los rescates no aparezcan (ni se dibujen) antes de tiempo;
- descubrir cada zona y limpiar sus 6 residuos;
- leer la bitácora, liberar a la Tortuga Guardiana y a la mantarraya, y despertar la perla;
- los retos nuevos;
- que la pestaña Historia muestre las 3 misiones con el botón Seguir;
- que los 8 tipos de basura nueva estén en el fondo.

**Ajuste a pruebas existentes:** las secciones que simulan el mar ya recorrido (`limpio`, `criaturas`) o que prueban barreras (`mecanica`) arrancan con las zonas ocultas ya descubiertas. Si no, el diálogo de la Cueva de Cristal al entrar a la gruta las detenía.

**Android:** emulador `Marea_Limpia` con `herramientas/probar-android.sh emulator-5554`. Se exporta, instala y arranca: portada con la elección de buzo, prólogo, nado, recogida de basura, taller, guardián, partida vieja v1 y regreso desde segundo plano. En logcat solo hay líneas `MAREA` (ajustes de escala por fps del emulador) y ningún error de script.

## Capturas (`capturas/integracion/`)

| Archivo | Qué muestra |
|---|---|
| `i00_pantalla_carga.jpg` | Pantalla de carga re-renderizada con el buzo moderno |
| `i00_portada_mujer.jpg` | Portada con la elección de buzo |
| `i01_equipo_genero.jpg` | Elección de buzo en Equipo |
| `i02_buzo_{hombre,mujer}_nadando.jpg`, `i03_buzo_{hombre,mujer}_flotando.jpg`, `i04_buzo_{hombre,mujer}_barco.jpg` | Buzo hombre y mujer |
| `i05_herramienta_{cuchillo,pinzas,aspiradora,sonar,linterna,cepillo}.jpg` | Cada herramienta en uso (acercamiento a la mano) |
| `i10_zona_*_antes.jpg`, `i11_descubre_*.jpg`, `i12_zona_*_completada.jpg`, `i12_cueva_cristal_interior.jpg` | Las 3 zonas ocultas: antes, al descubrirlas (con diálogo) y encendidas |
| `i13_historia_mision_en_curso.jpg`, `i13_historia_misiones.jpg` | Pestaña Historia con las misiones nuevas |
| `i14_mapa_zonas.jpg` | Mapa con las zonas |
| `i15_basura_nueva.jpg`, `i16_basura_*.jpg` | Basura nueva en el fondo: los 8 tipos |
| `a01_android_portada.jpg`, `a02_android_nadando.jpg`, `a03_android_guardian.jpg` | En el emulador Android |

## APK

- **Ruta:** `MareaLimpia.apk` en la raíz del worktree. No se sube al repositorio: está en `.gitignore`.
- **Tamaño:** 119 034 898 bytes (114 MB). SHA-256 empieza con `a0e3ee30fea818f4`.
- **Versión:** `com.marealimpia.juego`, versionCode **4**, versionName **0.4**, arm64-v8a, firmado con la llave de depuración, igual que la 0.3.

## Notas

- **Assets viejos que quedan en el repositorio sin usarse:** `buzo.glb` (buzo amarillo), sus texturas, `foto_buzo.png` y los modelos viejos de herramientas. Se dejaron para no tocar binarios de la base; se pueden borrar después.
- **Texto según el buzo elegido:** con la buzo mujer, Inés dice «¡Una buzo!». "Buzo" es común en cuanto al género.
- **Cuchillo:** se muestra a 1,3× su tamaño de Blender porque la hoja delgada casi no se distinguía en pantalla.
- **Diálogos condicionados:** las líneas de Bruno y Barrales en las misiones secundarias solo salen si ya los conociste en la historia.
