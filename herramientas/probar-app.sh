#!/bin/zsh
# Recorrido automático de la app en la Mac, por secciones. Uso: probar-app.sh <carpeta> [sección...]
# Secciones: mecanica historia criaturas fps integracion vistas ui limpio mirada retratos
O=${1:?carpeta}; shift; mkdir -p "$O"; O=${O:A}; A=${0:A:h}/../app; G=/Applications/Godot.app/Contents/MacOS/Godot; T=($@); (( $#T )) || T=(mecanica historia criaturas integracion fps)
"$G" --headless --import --path "$A" > "$O/importar.txt" 2>&1; grep -aE "ERROR|gd:[0-9]" "$O/importar.txt" | head
"$G" --headless --path "$A" --check-only --script res://pruebas/auto.gd 2>&1 | grep -aA1 ERROR && exit 1
corre() { "$G" --path "$A" --resolution 1280x720 -- --auto "$O" --partida=$1.json --seccion=$1 > "$O/$1.txt" 2>&1 & local P=$!; for i in {1..115}; do kill -0 $P 2>/dev/null || break; sleep 1; done; kill $P 2>/dev/null && echo "$1: se pasó de tiempo"; grep -aE "PRUEBA (FALLO|fps|FIN)|SCRIPT|ERROR" "$O/$1.txt" | head -30; }
corre $T[1] & [[ -n $T[2] ]] && { sleep 1; corre $T[2] & }; wait   # de dos en dos; la de rendimiento va sola
for t in $T[3,-1]; do corre $t; done
