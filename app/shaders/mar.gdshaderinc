// Física sencilla del agua, compartida por animales, objetos y fondo: el rojo se pierde primero.
global uniform vec4 foco;      // linterna del buzo: posición e intensidad
global uniform vec4 horizonte; // color del agua en este punto y cantidad de luz
global uniform vec4 niebla;    // color de la bruma sobre el mar y densidad del agua (o del aire)
vec3 baja(float prof) { return exp(prof * vec3(0.026, 0.009, 0.008)); }  // luz que llega a esta profundidad
vec3 viaje(float d) { return exp(-d * vec3(0.030, 0.009, 0.006)); }      // lo que se pierde entre el objeto y el ojo
vec3 linterna(vec3 lf) { // cono cálido que devuelve el color verdadero de las cosas
	float d2 = dot(lf, lf);
	return vec3(1.0, 0.95, 0.86) * min(foco.w / (1.0 + 0.55 * foco.w), 1.15) * exp(-d2 * 0.0075 / max(1.0, foco.w * 1.1)) * viaje(sqrt(d2) * 0.7);
}
vec3 agua_en(vec3 d) { // color del agua en una dirección: el fondo y la niebla usan el mismo, así lo lejano se funde sin silueta
	vec3 h = horizonte.rgb; vec3 c = mix(h, h * 0.42, smoothstep(0.0, -0.8, d.y));
	return mix(c, h * 1.9 + vec3(0.10, 0.20, 0.21) * horizonte.w, smoothstep(0.02, 0.80, d.y));
}
const vec3 SOL_DIR = vec3(0.2511, 0.5223, -0.8136);
vec3 mar_lejos(vec3 d) { // el mar visto desde fuera, donde ya no se distingue nada: lo usan el horizonte, la superficie y el fondo
	float az = clamp(dot(normalize(d.xz + vec2(1e-5)), normalize(SOL_DIR.xz)), 0.0, 1.0);
	vec3 c = mix(vec3(0.30, 0.46, 0.55), vec3(0.012, 0.085, 0.150), smoothstep(0.0, -0.20, d.y));
	return c + vec3(0.45, 0.36, 0.18) * pow(az, 10.0) * exp(d.y * 9.0) * 0.40;
}
vec3 bruma(vec3 dir, float cam_arriba) { return mix(agua_en(dir), niebla.rgb, cam_arriba); }
float claro(float d) { float k = d * niebla.a; return max(exp(-k * (0.45 + 0.55 * smoothstep(0.0, 1.0, k))) * 1.03 - 0.03, 0.0); } // cuánto se ve a esa distancia: de cero en adelante ya no se calcula nada más
vec3 cielo_de(float y, float bajo_agua) { // lo que se refleja en una superficie según hacia dónde mira
	vec3 h = horizonte.rgb;
	vec3 mar = mix(h * 0.38, h * 1.35 + vec3(0.30, 0.42, 0.40) * horizonte.w, smoothstep(-0.25, 0.95, y));
	vec3 aire = mix(vec3(0.20, 0.21, 0.19), mix(vec3(0.62, 0.74, 0.82), vec3(0.24, 0.46, 0.78), smoothstep(0.1, 0.9, y)), smoothstep(-0.10, 0.12, y));
	return mix(aire, mar, bajo_agua);
}
