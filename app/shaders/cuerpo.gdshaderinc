// Agua y sol sobre los modelos: absorción por profundidad, reflejos según el material (ORM), cáusticas y "vida" (el color vuelve al limpiar).
render_mode diffuse_lambert, specular_schlick_ggx, fog_disabled;
#include "mar.gdshaderinc"
uniform sampler2D albedo : source_color, filter_linear_mipmap;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D vida : filter_linear, repeat_disable, hint_default_white;
uniform float usa_vida = 1.0;
uniform float vaiven = 0.0;
uniform float nado = 0.0;
uniform float flota = 0.0;
uniform float brillo = 0.0;
uniform float rugoso = 0.6;
uniform float tono = 0.0;
uniform vec3 matiz : source_color = vec3(1.0); // oscurece o tiñe sin otra textura
uniform float cerca = 0.0;
uniform float lado = 576.0;
uniform float ritmo = 8.0;    // velocidad del nado
uniform float largo = 1.0;    // tamaño del animal: reparte la ondulación
uniform float ondula = 0.0;   // nado de arriba abajo (mamíferos)
uniform float aletea = 0.0;   // alas y aletas largas
uniform float encoge = 0.0;   // desechos que desaparecen donde el mar está limpio
uniform float piedra = 0.0;   // estatuas de los guardianes
uniform float mugre = 0.0;    // costra que se talla con el cepillo
uniform float interior = 0.0; // dentro de una cueva no llega el sol
varying vec3 op;
#ifdef CON_NORMAL
uniform sampler2D relieve : hint_normal, filter_linear_mipmap;
uniform sampler2D orm : hint_default_white, filter_linear_mipmap; // R = sombra de contacto, G = rugosidad, B = metal
uniform float con_orm = 0.0;
#endif
uniform vec4 luces[12]; // resplandor de cristales y tragaluces: solo para lo que está dentro de una cueva
uniform vec3 luces_c[12];
varying vec3 wp; varying vec3 resplandor;
void vertex() {
	vec3 b = MODEL_MATRIX[3].xyz;
	float f = b.x * 0.37 + b.z * 0.23;
	float h = max(VERTEX.y, 0.0);
	VERTEX.x += sin(TIME * 1.1 + f + h * 0.7) * h * vaiven;
	VERTEX.z += cos(TIME * 0.8 + f + h * 0.6) * h * vaiven * 0.7;
	op = VERTEX;
	float z = VERTEX.z / largo; float fa = TIME * ritmo + z * 3.6 + f * 1.5;
	VERTEX.x += sin(fa) * nado * smoothstep(0.35, -0.9, z);
	VERTEX.y += sin(fa) * ondula * smoothstep(0.45, -1.0, z);
	VERTEX.y += sin(TIME * ritmo + f - abs(VERTEX.x) / largo * 1.4) * aletea * pow(abs(VERTEX.x) / largo, 1.5);
	if (encoge > 0.0) VERTEX *= 1.0 - encoge * smoothstep(0.28, 0.85, textureLod(vida, b.xz / lado + 0.5, 0.0).r);
	VERTEX.y += sin(TIME * 1.3 + f * 5.0) * flota;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	resplandor = vec3(0.0);
	if (interior > 0.0) {
		vec3 wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
		for (int i = 0; i < 12; i++) {
			vec3 d = luces[i].xyz - wp; float d2 = dot(d, d);
			if (d2 < 1100.0) resplandor += luces_c[i] * luces[i].w / (1.0 + d2 * 0.075) * (0.30 + 0.70 * max(dot(wn, d) / sqrt(d2 + 0.01), 0.0)) * smoothstep(900.0, 300.0, d2) + luces_c[i] * min(luces[i].w, 9.0) * 0.07 * smoothstep(1100.0, 80.0, d2);
		}
	}
}
void fragment() {
	float ve = claro(length(VERTEX));
#ifndef CON_HOJA
	if (ve <= 0.0) { // perdido en la bruma: solo su silueta de agua
		float ca_ = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y); vec3 dv_ = normalize(wp - CAMERA_POSITION_WORLD);
		ALBEDO = vec3(0.0); EMISSION = mix(bruma(dv_, ca_), mar_lejos(dv_), ca_ * smoothstep(0.08, -0.18, wp.y));
	} else {
#endif
	vec3 c = texture(albedo, UV).rgb;
	float bajo_agua = smoothstep(0.08, -0.18, wp.y);
	float seco = 1.0 - bajo_agua;
	float mojado = smoothstep(-0.30, 0.0, wp.y) * smoothstep(0.35, 0.04, wp.y);
	float v = mix(1.0, texture(vida, wp.xz / lado + 0.5).r, usa_vida * bajo_agua);
	c *= matiz;
	// Giro de tono: el mismo coral sale en varios colores.
	if (tono != 0.0) {
		float ct = cos(tono); float st = sin(tono); vec3 eje = vec3(0.57735);
		c = max(c * ct + cross(eje, c) * st + eje * dot(eje, c) * (1.0 - ct), vec3(0.0));
	}
	float g = dot(c, vec3(0.3, 0.59, 0.11));
	// Sin limpiar, el coral está muerto y cubierto de limo; al limpiar vuelve el color.
	c = mix(vec3(0.34, 0.31, 0.23) * (0.16 + 1.9 * g + 0.75 * sqrt(g)), c, smoothstep(0.1, 0.95, v));
	vec3 mat = vec3(1.0, rugoso, 0.0);
#ifdef CON_NORMAL
	vec3 om = texture(orm, UV).rgb;
#ifdef CON_HOJA
	// Hojas, redes y abanicos: el dibujo recorta la malla; de lejos se engrosa para que no se deshaga.
	if (om.r < mix(0.46, 0.16, smoothstep(4.0, 26.0, length(VERTEX)))) discard;
	// La planta que se mete entre la cámara y el buzo se deshace en puntitos en vez de tapar la pantalla.
	if (vaiven > 0.0 && smoothstep(0.5, 1.7, length(VERTEX)) < fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))))) discard;
	om.r = 1.0;
#endif
	mat = mix(mat, om, con_orm);
	NORMAL_MAP = texture(relieve, UV).rgb;
#endif
	c = mix(c, vec3(0.60, 0.585, 0.52) * (0.34 + 1.05 * sqrt(g)), piedra);
	if (mugre > 0.0) {
		float m = texture(caustica, op.xy * 0.42).r * 0.6 + texture(caustica, op.zy * 0.31 + 0.4).r * 0.6;
		float cubre = smoothstep(0.0, 0.16, mugre * 1.35 - m) * 0.80;
		c = mix(c, mix(vec3(0.17, 0.165, 0.085), vec3(0.33, 0.35, 0.15), m) * (0.55 + 1.0 * sqrt(g)), cubre); mat.y = mix(mat.y, 0.95, cubre);
	}
	c *= 1.0 - 0.45 * interior;
	c *= mix(1.0, 0.70, mojado); // la franja húmeda de la línea de flotación se ve más oscura y brillante
	mat.y = mix(mat.y, min(mat.y, 0.22), mojado);

	float cam_arriba = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y);
	float prof = min(wp.y, 0.0);
	float tierra_lejos = smoothstep(70.0, 135.0, length(VERTEX));
	float tinte_sup = cam_arriba * bajo_agua * mix((1.0 - exp(prof * 0.09)) * 0.60, 1.0, tierra_lejos); // visto desde fuera del agua
	vec3 col_agua_sup = mix(mix(vec3(0.02, 0.24, 0.28), vec3(0.008, 0.07, 0.15), smoothstep(3.0, 24.0, -prof)), mar_lejos(normalize(wp - CAMERA_POSITION_WORLD)), tierra_lejos);
	vec3 paso = mix(vec3(1.0), viaje(length(VERTEX)), bajo_agua * (1.0 - cam_arriba));
	vec3 llega = baja(prof) * paso;
	float ao = mat.x; float metal = mat.z;

	ALBEDO = mix(c * llega * (1.0 - metal * 0.85), col_agua_sup * (1.0 - tierra_lejos), tinte_sup) * ve;
	ROUGHNESS = mat.y;
#ifdef CON_HOJA
	ROUGHNESS = max(mat.y, 0.72 * seco);
#endif
	SPECULAR = mix(0.5, 0.9, metal) * (1.0 - tinte_sup) * ve;
	AO = ao; AO_LIGHT_AFFECT = 0.35;

	vec3 nw = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	float arriba = smoothstep(-0.15, 0.8, nw.y);
	vec2 q = wp.xz + wp.y * 0.25;
	float ca = min(texture(caustica, q * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, q * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	ca *= (1.0 - interior) * mix(1.0, 0.55, cam_arriba);
	// Luz ambiente del agua: viene sobre todo de arriba y toma el color del mar.
	vec3 em = c * cielo_de(nw.y, bajo_agua) * paso * ao * mix(0.12, 0.42, bajo_agua) * (1.0 - 0.6 * interior);
	em += c * llega * ca * 1.9 * exp(prof * 0.045) * arriba * ao * bajo_agua;
	em += c * resplandor * paso * ao;
	em += c * piedra * (0.16 + 0.30 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0)) * paso * ao * bajo_agua * (1.0 - 0.5 * interior); // la silueta se lee también a contraluz
	em += c * linterna(foco.xyz - wp) * paso * bajo_agua * (0.55 + 0.45 * ao);
#ifdef CON_HOJA
	em += c * llega * (0.10 + 0.30 * ca) * exp(prof * 0.045) * bajo_agua; // la luz las atraviesa
#endif
	// Reflejo del entorno: fuerte en lo liso y en los bordes, casi nada en lo áspero.
	float ndv = clamp(dot(NORMAL, VIEW), 0.0, 1.0); float liso = 1.0 - mat.y;
	vec3 f0 = mix(vec3(mix(0.035, 0.022, bajo_agua)), c, metal);
	vec3 fres = f0 + (max(vec3(liso), f0) - f0) * pow(1.0 - ndv, 5.0);
	vec3 rw = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz;
	em += cielo_de(rw.y, bajo_agua) * fres * (0.25 + 0.75 * liso) * ao * paso * (1.0 - 0.8 * interior);
	// Lo que se puede recoger da un destello tenue en el borde, para encontrarlo en agua turbia.
	em += (c * 0.35 + vec3(0.55, 0.75, 0.62) * pow(1.0 - ndv, 2.5)) * brillo * (0.5 + 0.5 * sin(TIME * 2.6 + wp.x)) * paso;
	EMISSION = mix(mix(bruma(normalize(wp - CAMERA_POSITION_WORLD), cam_arriba), mar_lejos(normalize(wp - CAMERA_POSITION_WORLD)), tinte_sup * tierra_lejos), em * (1.0 - tinte_sup) + col_agua_sup * tierra_lejos * tinte_sup, ve);
#ifndef CON_HOJA
	}
#endif
}
