#!/bin/zsh
# Exporta, instala y juega el ciclo básico en el emulador. Uso: probar-android.sh <serie> <carpeta>
A=${0:A:h}/../app; S=$2; mkdir -p $S; ADB=/opt/homebrew/share/android-commandlinetools/platform-tools/adb; P=com.marealimpia.juego
$ADB start-server 2>/dev/null; a() { $ADB -s $1 "${@:2}"; }; e() { a $D "$@"; }; D=$1
/Applications/Godot.app/Contents/MacOS/Godot --headless --path $A --export-debug Android $A/../MareaLimpia.apk 2>&1 | grep -E "^ERROR|gd:[0-9]"
e wait-for-device; e install -r $A/../MareaLimpia.apk | tail -1; e shell pm clear $P >/dev/null; e logcat -c
abre() { e shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep $1; }
foto() { e exec-out screencap -p > $S/$1.png; sips -Z 1000 $S/$1.png --out $S/$1.c.png >/dev/null; }
toca() { e shell input tap $1 $2; sleep ${3:-.6}; }
salta() { for i in {1..$1}; do toca 1200 900 .35; done; }   # pasa los diálogos: cada renglón pide uno o dos toques
abre 3; foto c0; sleep 12; foto c1; toca 340 870 3; foto c2; salta 12; sleep 1
e shell input keyevent 4; sleep 1; foto c3; e shell input keyevent 4; sleep 1
e shell input swipe 300 750 300 560 4500; sleep .3; foto c4
e shell input keyevent 3; sleep 1.5; e shell am force-stop $P; sleep .5; abre 14; foto c5; toca 340 870 2; foto c6
# Volver del segundo plano sin cerrar la app.
e shell input keyevent 3; sleep 2; e shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 2; foto c7
# Escenas sueltas: se escribe una partida de prueba (la app es de depuración) y se abre en ese punto.
pone() { e shell am force-stop $P; echo "$1" > $S/partida.json; e push $S/partida.json /data/local/tmp/partida.json >/dev/null 2>&1; e shell "run-as $P sh -c 'cat /data/local/tmp/partida.json > files/partida.json'"; abre 14; toca 340 870 2; }
B='"v":4,"prologo":true,"salio_mar":true,"paso":6,"monedas":300,"herramientas":["cepillo"]'
pone "{$B,\"pos\":[-36.5,2.6,-26.3,3.8]}"; foto d1; toca 1950 965 1; foto d2; toca 2050 85 .7       # taller de Inés
pone "{$B,\"pos\":[34.6,-13,-32.3,2.32]}"; foto d3; toca 1950 965 1.6; foto d4; sleep 5; foto d5; e shell input swipe 700 600 860 600 200; sleep .5; foto d6   # guardián: tallar y reto
pone '{"v":1,"monedas":130,"mural":true,"pos":[0,-8,4,0]}'; foto d7                                    # partida vieja
e shell am force-stop $P; e shell "run-as $P cat files/partida.json" | cut -c1-300; echo
e logcat -d -s godot | grep -E "MAREA|ERROR|gd:"
