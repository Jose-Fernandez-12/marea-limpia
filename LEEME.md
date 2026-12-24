# Marea Limpia

Juego de celular para Android: limpias un arrecife en 3D y, al hacerlo, le regresa el color. "Marea Limpia" es un nombre provisional.

## Qué hay aquí

| Carpeta | Qué es |
|---|---|
| `MareaLimpia.apk` | La app lista para instalar en Android |
| `app/` | El juego en Godot 4.8. Ábrelo con Godot e importa `app/project.godot` |
| `blender/` | Los modelos originales (`.blend`) y los programas que los generan |
| `herramientas/` | Pruebas automáticas, sonidos y el buscador de niveles |
| `juego/` | El primer prototipo web. Quedó como referencia de las otras zonas |

## Instalar en el teléfono

1. Pasa `MareaLimpia.apk` al teléfono (por cable, Drive o correo) y ábrelo.
2. Android pedirá permiso para instalar apps de esa fuente. Acéptalo y toca Instalar.
3. Si Play Protect avisa que no conoce la app, elige "Instalar de todos modos". Avisa porque no viene de la tienda.

Necesita Android 7 o más nuevo, de 64 bits. No pide permisos ni usa internet.

## Cómo se juega

- Pulgar izquierdo: nadar. Pulgar derecho: mirar. Flechas: subir y bajar.
- La basura se recoge al acercarte. Se descarga sola junto al barco.
- Con las monedas mejoras el traje, la bolsa, las aletas y el guante. El traje abre la hoya azul.
- El mural del coral cambia el juego a pixel art, con dos salas de empujar barriles.
- La partida se guarda sola.

## Cambiar cosas

- Precios, premios, textos y salas: `app/guiones/datos.gd`.
- Un modelo: edita su `.blend`, o su programa en `blender/`, y expórtalo a `app/modelos/`.
- Generar el APK: en Godot, Proyecto > Exportar > Android. Godot busca el SDK de Android en la carpeta oculta `.android-sdk` de aquí. Si mueves esta carpeta, actualiza esa ruta en Editor > Configuración del editor > Exportar > Android.

## Pruebas

- `herramientas/probar-app.sh <carpeta>`: recorre el juego en la Mac y guarda capturas.
- `herramientas/probar-android.sh <emulador> <carpeta>`: instala y juega el ciclo básico en un emulador. Borra la partida guardada de ese dispositivo.
