# Marea Limpia

Juego de celular para Android: limpias un arrecife en 3D y, al hacerlo, le regresa el color. "Marea Limpia" es un nombre provisional.

## La historia

Nilo llega a Isla Coralina con una grabadora: su abuela quiere volver a oír cantar a Luna, la ballena que encendía el agua de azul. Pero el mar está en silencio y lleno de basura. Siete guardianes de piedra guardan las notas de su canción, y cada capítulo recupera algunas: la bahía, los animales encerrados, el farero, la flota de pesca ilegal de Barrales, el naufragio y la caverna donde está Lucero, la cría de Luna.

## Novedades de la versión 0.4 (`feat/integracion`)

Base: la 0.3 de abajo. Encima se trajo lo mejor de `feat/buzo-historia` (detalle en `INTEGRACION.md`):

- **Buzo moderno** con traje negro y azul y tanque realista. **Eliges hombre o mujer** en la portada o en Equipo; se guarda en la partida. Nilo sigue siendo el protagonista, con su retrato nuevo.
- **Herramientas 3D en la mano** (cuchillo, pinzas, linterna, aspiradora y sonar) con las animaciones de uso del buzo moderno; el cuchillo y las pinzas sueltan burbujas y la aspiradora suena.
- **20 tipos de basura**: vaso de café, mascarilla, chancla, celular, boya rota, tubo de PVC, silla de playa y ancla oxidada, en el fondo, a flote y en las playas.
- **Tres zonas ocultas** como misiones secundarias dentro de los capítulos de la historia: la Cueva de Cristal (detrás de la Gruta de los Cristales), el pecio «Estrella del Sur» y el Santuario de la Marea. Aparecen en la pestaña Historia y en el mapa.

## Novedades de la versión 0.3 (`feat/oceano-historia`)

- **Historia en 6 capítulos y 33 pasos**, con Inés, Bruno, Lía y Julián Barrales. La marca amarilla siempre dice a dónde ir.
- **Mapa de 576 m** (antes 280) con 12 zonas: dos islas, bosque de algas, banco pesquero, grutas, naufragio y una fosa de 76 m. **Tres cuevas** a las que se entra rompiendo una barrera.
- **Mar sucio de verdad**: más de 600 piezas, 38 montones, manchas a flote y agua turbia que se aclara donde limpias.
- **Siete guardianes** cubiertos de mugre: los tallas con el cepillo y entras a su recuerdo en pixel art. Hay 14 salas de tres tipos: barriles, corriente y tuberías. Y una maquinita escondida.
- **Tiendas en las islas**: Inés vende herramientas y bolsas; Bruno, trajes, aletas, guantes y linterna. El barco solo descarga.
- **Herramientas que se ven en la mano** y tienen su propia animación.
- **23 especies**, casi todas con modelo nuevo. Muchas vuelven cuando limpias su zona.
- **Sabotaje a tres barcos** sin que te toque el reflector, 8 rescates, 5 boyas para descargar y viajar, y 8 mensajes en botella.
- Pantalla de carga nueva, ilustrada en alta resolución.

## Qué hay aquí

| Carpeta | Qué es |
|---|---|
| `MareaLimpia.apk` | La app lista para instalar en Android (generada con Godot) |
| `app/` | El juego en Godot 4.8. Ábrelo con Godot e importa `app/project.godot` |
| `blender/` | Los modelos originales (`.blend`) y los programas que los generan |
| `capturas/` | Capturas verificadas del juego (superficie, isla, barco, rescates, sonar y mapa) |
| `herramientas/` | Pruebas automáticas, sonidos y el buscador de niveles |
| `juego/` | El primer prototipo web. Quedó como referencia de las otras zonas |

## Instalar en el teléfono

1. Pasa `MareaLimpia.apk` al teléfono (por cable, Drive o correo) y ábrelo.
2. Android pedirá permiso para instalar apps de esa fuente. Acéptalo y toca Instalar.
3. Si Play Protect avisa que no conoce la app, elige "Instalar de todos modos". Avisa porque no viene de la tienda.

Necesita Android 7 o más nuevo, de 64 bits. No pide permisos ni usa internet.

## Cómo se juega

- Pulgar izquierdo: nadar o caminar. Pulgar derecho: mirar. Flechas: subir/saltar y bajar/sumergirse.
- La basura se recoge al acercarte (redes, baterías y barriles piden herramientas). Se descarga sola junto al barco, los muelles o las boyas.
- Con las monedas compras herramientas y mejoras, pero solo en las islas, con Inés y con Bruno.
- Sigue las balizas **SOS** para rescatar animales atrapados y toca el minimapa para ver zonas y marcar rutas.
- Limpia a los guardianes de piedra para entrar a sus retos en pixel art.
- Desde el mapa puedes viajar entre el barco, las islas y las boyas que ya encontraste.
- La partida se guarda sola.

## Cambiar cosas

- Historia, diálogos, precios, zonas, criaturas y salas: `app/guiones/datos.gd`. Salas nuevas: `herramientas/salas-nuevas.mjs`.
- Si cambias el relieve del fondo en `mundo.gd`, vuelve a hornearlo: `godot --headless --path app --script res://pruebas/hornear.gd`.
- Un modelo: edita su `.blend`, o su programa en `blender/`, y expórtalo a `app/modelos/`.
- Generar el APK: en Godot, Proyecto > Exportar > Android. Godot busca el SDK de Android en la carpeta oculta `.android-sdk` de aquí. Si mueves esta carpeta, actualiza esa ruta en Editor > Configuración del editor > Exportar > Android.

## Pruebas

- `herramientas/probar-app.sh <carpeta>`: juega en la Mac la historia completa desde cero, las mecánicas y las 23 especies, mide la fluidez y guarda capturas.
- `herramientas/probar-android.sh <emulador> <carpeta>`: instala y juega el ciclo básico en un emulador. Borra la partida guardada de ese dispositivo.
