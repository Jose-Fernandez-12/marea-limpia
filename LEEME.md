# Marea Limpia

Juego de celular para Android: limpias un arrecife en 3D y, al hacerlo, le regresa el color. "Marea Limpia" es un nombre provisional.

## Novedades en `feat/oceano-vivo`

- **Salir del mar**: sube a la superficie bajo un cielo tropical con oleaje vivo, camina y salta por la **Isla Coralina** (con palmeras, basura de playa y muelle de reciclaje) o sube a caminar a la cubierta del barco.
- **Océano mucho más contaminado**: ~220 objetos de basura repartidos en **12 tipos** (botella plástica, lata, bolsa, botella de vidrio, anillos de plástico, zapato hundido, caja de unicel, bidón químico, llanta, red fantasma, batería oxidada y barril tóxico) entre superficie, playa, arrecife y la Hoya Azul.
- **Fauna marina y costera viva**: **11 especies descubribles** con ficha y retrato en la bitácora (pez payaso, tortuga verde, pez cirujano azul, mantarraya gigante, medusa bioluminiscente, pulpo de arrecife, caballito de mar, delfín nariz de botella, ballena jorobada, cangrejo de coral y gaviota costera), además de estrellas de mar y cardúmenes.
- **6 rescates de animales atrapados (SOS)**: animales atrapados en trampas de redes y anillos de plástico con balizas SOS visibles; algunos se liberan a mano y otros requieren herramientas.
- **5 herramientas comprables** en el barco o el muelle de la isla: *Cuchillo corta-redes*, *Sonar marino* (pulso 3D y pings en el mapa), *Pinzas hidráulicas*, *Linterna abisal* y *Red aspiradora*.
- **Retos y mapa interactivo**: nueva pestaña **Retos** con recompensas automáticas, minimapa radar en vivo en el HUD y mapa batimétrico interactivo con progreso por 6 zonas, focos de basura, marcadores SOS y botones de ruta.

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
- La basura se recoge al acercarte (redes, baterías y barriles piden herramientas). Se descarga sola junto al barco o al muelle de Isla Coralina.
- Con las monedas mejoras el traje, la bolsa, las aletas y el guante, y compras herramientas (cuchillo, sonar, pinzas, linterna y aspiradora).
- Sigue las balizas **SOS** para rescatar animales atrapados y toca el minimapa para ver zonas y marcar rutas.
- El mural del coral cambia el juego a pixel art, con dos salas de empujar barriles.
- La partida se guarda sola.

## Cambiar cosas

- Precios, herramientas, rescates, retos, criaturas, zonas y salas: `app/guiones/datos.gd`.
- Un modelo: edita su `.blend`, o su programa en `blender/`, y expórtalo a `app/modelos/`.
- Generar el APK: en Godot, Proyecto > Exportar > Android. Godot busca el SDK de Android en la carpeta oculta `.android-sdk` de aquí. Si mueves esta carpeta, actualiza esa ruta en Editor > Configuración del editor > Exportar > Android.

## Pruebas

- `herramientas/probar-app.sh <carpeta>`: recorre el juego en la Mac (54 pruebas automáticas) y guarda capturas.
- `herramientas/probar-android.sh <emulador> <carpeta>`: instala y juega el ciclo básico en un emulador. Borra la partida guardada de ese dispositivo.
