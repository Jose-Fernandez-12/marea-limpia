#!/bin/zsh
# Exporta, instala y juega el ciclo básico en el emulador. Uso: probar-android.sh <serie> <carpeta>
A=${0:A:h}/../app; S=$2; mkdir -p $S; ADB=/opt/homebrew/share/android-commandlinetools/platform-tools/adb; P=com.marealimpia.juego
$ADB start-server 2>/dev/null; a() { $ADB -s $1 "${@:2}"; }; e() { a $D "$@"; }; D=$1
/Applications/Godot.app/Contents/MacOS/Godot --headless --path $A --export-debug Android $A/../MareaLimpia.apk 2>&1 | grep -E "^ERROR|gd:[0-9]"
e wait-for-device; e install -r $A/../MareaLimpia.apk | tail -1; e shell pm clear $P >/dev/null; e logcat -c
abre() { e shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep $1; }
foto() { e exec-out screencap -p > $S/$1.png; sips -Z 1000 $S/$1.png --out $S/$1.c.png >/dev/null; }
toca() { e shell input tap $1 $2; sleep ${3:-.6}; }
abre 11; foto c1; toca 340 870 2.5
e shell input keyevent 4; sleep 1; foto c2; e shell input keyevent 4; sleep 1
e shell input swipe 300 750 300 560 4500; sleep .3; foto c3
e shell input swipe 1150 500 2056 500 700; sleep .3; e shell input swipe 300 750 300 560 5000; sleep .6; foto c4
e shell input keyevent 3; sleep 1.5; e shell am force-stop $P; sleep .5; abre 7; foto c5; toca 340 870 1.8; foto c6
# Volver del segundo plano sin cerrar la app.
e shell input keyevent 3; sleep 2; e shell monkey -p $P -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 2; foto c7; e shell input swipe 300 750 480 640 1800; sleep .2; foto c8
# Escenas sueltas: se escribe una partida de prueba (la app es de depuración) y se abre en ese punto.
pone() { e shell am force-stop $P; echo "$1" > $S/partida.json; e push $S/partida.json /data/local/tmp/partida.json >/dev/null 2>&1; e shell "run-as $P sh -c 'cat /data/local/tmp/partida.json > files/partida.json'"; abre 7.5; toca 340 870 1.5; }
pone '{"v":1,"monedas":130,"pos":[0,-8,4,0]}'; foto d1; toca 1950 965 .7; foto d2; toca 1755 332 .7; foto d3
pone '{"v":1,"monedas":10,"traje":1,"pos":[30.9,-9,-29.1,2.32]}'; foto d4; toca 1950 965 2.6; foto d5; e shell input swipe 700 600 860 600 200; sleep .4; foto d6
e shell am force-stop $P; e shell "run-as $P cat files/partida.json"; echo
e logcat -d -s godot | grep -E "MAREA|ERROR|gd:"
