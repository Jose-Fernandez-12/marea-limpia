shader_type spatial;
render_mode diffuse_lambert, specular_disabled, fog_disabled;
#include "mar.gdshaderinc"
uniform sampler2D arena : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relieve : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D coral : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D coral_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D roca : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D roca_n : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D vida : filter_linear, repeat_disable, hint_default_white;
uniform float lado = 576.0;
uniform float cueva = 0.0;      // roca de las cuevas: sombra guardada en el color
uniform vec4 cuevas[3];         // x, z, radio y altura del techo: ahí adentro el piso no recibe sol
uniform vec4 volcan = vec4(0.0, 0.0, 1.0, 1.0); // x, z, radio y altura de la isla de arena negra
uniform vec3 tinte : source_color = vec3(1.0);
uniform vec4 luces[12];        // lo que alumbra dentro de las cuevas: punto y fuerza
uniform vec3 luces_c[12];
varying vec3 wp; varying vec3 wn; varying vec3 vc; varying vec3 resplandor;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vc = COLOR.rgb;
	resplandor = vec3(0.0);
	for (int i = 0; i < 12; i++) {
		vec3 d = luces[i].xyz - wp; float d2 = dot(d, d);
		if (d2 < 1100.0) resplandor += luces_c[i] * luces[i].w / (1.0 + d2 * 0.075) * (0.30 + 0.70 * max(dot(wn, d) / sqrt(d2 + 0.01), 0.0)) * smoothstep(900.0, 300.0, d2) + luces_c[i] * min(luces[i].w, 9.0) * 0.055 * smoothstep(1100.0, 80.0, d2);
	}
}
// Roca por tres lados: color y relieve sin estirarse en paredes ni techos.
void triplanar(vec3 p, vec3 n, float e, out vec3 c, out vec3 nn) {
	vec3 w = pow(abs(n), vec3(4.0)); w /= w.x + w.y + w.z;
	c = texture(roca, p.zy * e).rgb * w.x + texture(roca, p.xz * e).rgb * w.y + texture(roca, p.xy * e).rgb * w.z;
	vec2 a = texture(roca_n, p.zy * e).xy * 2.0 - 1.0; vec2 b = texture(roca_n, p.xz * e).xy * 2.0 - 1.0; vec2 d = texture(roca_n, p.xy * e).xy * 2.0 - 1.0;
	nn = normalize(n + (vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, b.y) * w.y + vec3(d.x, d.y, 0.0) * w.z) * 1.15);
}
void fragment() {
	float ve = claro(length(VERTEX));
	if (ve <= 0.0) { // perdido en la bruma
		float ca_ = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y); vec3 dv_ = normalize(wp - CAMERA_POSITION_WORLD);
		ALBEDO = vec3(0.0); EMISSION = mix(bruma(dv_, ca_), mar_lejos(dv_), ca_ * smoothstep(0.06, -0.18, wp.y));
	} else {
	vec3 n = normalize(wn); vec3 c; float dentro = 0.0; float ao = 1.0;
	float macro = texture(coral, wp.xz * 0.013).g; float macro2 = texture(coral, wp.xz * 0.041 + 0.37).g;
	// Altura relativa a la línea de ola para costa, arena seca y fondo marino.
	float ola_y = sin(wp.x * 0.22 + wp.z * 0.14 + TIME * 1.35) * 0.065 + cos(wp.x * 0.16 - wp.z * 0.25 + TIME * 1.05) * 0.05;
	float rel_y = wp.y - ola_y;
	float bajo_agua = smoothstep(0.06, -0.18, rel_y); float seco = 1.0 - bajo_agua;
	float mojado = smoothstep(-0.30, -0.02, rel_y) * smoothstep(0.38, 0.05, rel_y);
	float pared = 0.0;
	if (cueva > 0.5) {
		vec3 c2; vec3 n2; triplanar(wp, n, 0.16, c, n2);
		c2 = texture(roca, wp.xz * 0.037 + wp.y * 0.021).rgb; c *= 0.55 + 2.6 * c2.g;
		float polvo = smoothstep(0.55, 0.9, n2.y); c = mix(c, vec3(0.20, 0.18, 0.14), polvo * 0.55); // sedimento sobre lo plano
		c = mix(c * 0.62, c * vec3(1.55, 1.42, 1.20) + 0.02, smoothstep(0.25, 0.85, vc.b)); // vetas de mineral claro entre roca oscura
		n = n2; dentro = vc.g; ao = mix(0.12, 1.0, vc.r); pared = 1.0; c *= mix(vec3(1.0), tinte * 1.25, dentro);
		float verdin = smoothstep(0.35, 0.9, n2.y) * (1.0 - dentro) * smoothstep(0.35, 0.55, macro2 + 0.15 * macro); c = mix(c, vec3(0.050, 0.062, 0.022) * (0.5 + 2.0 * c2.g), verdin * 0.75); // algas por fuera, donde pega el sol
	} else {
		pared = smoothstep(0.86, 0.70, n.y + (macro2 - 0.55) * 0.22);
		float piedra = smoothstep(0.52, 0.66, macro * 0.65 + macro2 * 0.5 + (1.0 - n.y) * 0.9) * smoothstep(-0.8, -2.5, wp.y);
		vec2 u = wp.xz * 0.24; vec3 t = texture(relieve, u).xyz * 2.0 - 1.0;
		c = texture(arena, u).rgb * (0.80 + 0.42 * macro2);
		if (piedra > 0.01) { c = mix(c, texture(coral, wp.xz * 0.21).rgb, piedra); t = mix(t, (texture(coral_n, wp.xz * 0.21).xyz * 2.0 - 1.0) * vec3(1.3, 1.3, 1.0), piedra); }
		n = normalize(n + vec3(t.x, 0.0, -t.y) * mix(0.9, 0.45, seco));
		if (pared > 0.01) { vec3 cr; vec3 nr; triplanar(wp, normalize(wn), 0.15, cr, nr); c = mix(c, cr * (0.75 + 0.9 * macro), pared); n = normalize(mix(n, nr, pared)); }
		for (int i = 0; i < 3; i++) dentro = max(dentro, smoothstep(cuevas[i].z, cuevas[i].z * 0.72, distance(wp.xz, cuevas[i].xy)));
	}
	float v = mix(texture(vida, wp.xz / lado + 0.5).r, 1.0, seco);
	float limo = (1.0 - v) * smoothstep(0.1, 0.8, n.y); // sucio: arena parda, con manchas de lodo y aceite
	c = mix(c, c * vec3(0.72, 0.63, 0.44) * (0.65 + 0.6 * macro2), limo);
	c = mix(c, vec3(0.035, 0.032, 0.022), limo * smoothstep(0.62, 0.78, macro) * 0.55);
	c *= 1.0 - 0.35 * dentro;

	// Playa: arena seca clara, franja húmeda y pasto en lo alto de la isla.
	float espuma = 0.0;
	if (rel_y > -0.7) {
	float dv = distance(wp.xz, volcan.xy) / volcan.z; float lava = smoothstep(1.35, 0.95, dv + (macro - 0.3) * 0.5) * (1.0 - step(0.5, cueva));
	c = mix(c, c * mix(vec3(0.20, 0.19, 0.20), vec3(0.34, 0.24, 0.20), smoothstep(0.42, 0.10, dv) * macro * 1.6), lava * 0.92); // ceniza, rojiza hacia el cráter
	float fino = texture(coral, wp.xz * 0.33 + 0.21).g; float medio = texture(coral, wp.zx * 0.092).g; // el pasto entra a la arena a mechones, sin orilla dura
	float pasto_isla = smoothstep(0.95, 2.30, wp.y + (medio - 0.3) * 2.6) * smoothstep(0.60, 0.84, n.y) * (1.0 - pared) * mix(1.0, 0.45 * smoothstep(9.0, 3.0, wp.y), lava);
	pasto_isla = smoothstep(0.20, 0.72, pasto_isla * 1.05 + (fino - 0.3) * 0.75 * (1.0 - pasto_isla * 0.55));
	vec3 hierba = mix(vec3(0.030, 0.062, 0.012), vec3(0.090, 0.118, 0.030), smoothstep(0.16, 0.48, macro2 * 0.6 + medio * 0.5)) * (0.45 + 1.75 * fino);
	vec3 c_playa = mix(c * mix(vec3(0.98, 0.90, 0.78), vec3(1.0), lava), hierba, pasto_isla * 0.93);
	c = mix(c, c_playa, smoothstep(0.02, 0.36, rel_y));
	c *= mix(1.0, 0.58, mojado * (1.0 - pared * 0.4));
	espuma = exp(-pow((rel_y - 0.01) * 16.0, 2.0)) * (0.48 + 0.52 * sin(wp.x * 0.55 + wp.z * 0.48 - TIME * 2.2)) * smoothstep(0.25, 0.65, macro2) * (1.0 - pared * 0.5);
	c = mix(c, vec3(0.78, 0.84, 0.85), espuma * 0.8);
	} else { float dv = distance(wp.xz, volcan.xy) / volcan.z; c = mix(c, c * vec3(0.20, 0.19, 0.20), smoothstep(1.35, 0.95, dv + (macro - 0.3) * 0.5) * (1.0 - step(0.5, cueva)) * 0.92); }

	float cam_arriba = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y);
	float prof = min(wp.y, 0.0);
	float tierra_lejos = smoothstep(70.0, 135.0, length(VERTEX));
	float tinte_sup = cam_arriba * bajo_agua * mix((1.0 - exp(prof * 0.09)) * 0.60, 1.0, tierra_lejos);
	vec3 col_agua_sup = mix(mix(vec3(0.02, 0.24, 0.28), vec3(0.008, 0.07, 0.15), smoothstep(3.0, 24.0, -prof)), mar_lejos(normalize(wp - CAMERA_POSITION_WORLD)), tierra_lejos);
	vec3 paso = mix(vec3(1.0), viaje(length(VERTEX)), bajo_agua * (1.0 - cam_arriba));
	vec3 llega = baja(prof) * paso;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = mix(c * llega, col_agua_sup * (1.0 - tierra_lejos), tinte_sup) * ve;
	AO = ao; AO_LIGHT_AFFECT = 0.8;

	float ca = min(texture(caustica, wp.xz * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, wp.xz * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	ca *= (1.0 - dentro) * smoothstep(0.1, 0.8, n.y);
	vec3 em = c * cielo_de(n.y, bajo_agua) * paso * ao * mix(0.12, 0.40, bajo_agua) * (1.0 - 0.6 * dentro);
	em += c * llega * ca * mix(1.7, 1.0, cam_arriba) * exp(prof * 0.045) * bajo_agua;
	em += c * resplandor * paso * ao;
	em += c * linterna(foco.xyz - wp) * (0.35 + 0.65 * max(dot(n, normalize(foco.xyz - wp)), 0.0)) * paso * bajo_agua;
	EMISSION = mix(mix(bruma(normalize(wp - CAMERA_POSITION_WORLD), cam_arriba), mar_lejos(normalize(wp - CAMERA_POSITION_WORLD)), tinte_sup * tierra_lejos), em * (1.0 - tinte_sup) + col_agua_sup * tierra_lejos * tinte_sup + vec3(0.82, 0.92, 0.94) * espuma * 0.10, ve);
	}
}
