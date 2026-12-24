#!/bin/zsh
# Recorrido automático de la app en la Mac. Uso: probar-app.sh <carpeta para capturas>
O=${1:?carpeta}; mkdir -p "$O"; A=${0:A:h}/../app; G=/Applications/Godot.app/Contents/MacOS/Godot
"$G" --headless --import --path "$A" 2>&1 | grep -E "ERROR|gd:[0-9]" | head
"$G" --path "$A" --resolution 1600x720 -- --auto "$O" > "$O/log.txt" 2>&1 & P=$!
for i in {1..150}; do kill -0 $P 2>/dev/null || break; sleep 1; done; kill $P 2>/dev/null
grep -E "PRUEBA|MAREA|SCRIPT|gd:[0-9]|ERROR" "$O/log.txt" | head -120
