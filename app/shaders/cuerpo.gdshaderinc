// Agua y sol sobre los modelos: reflejos de luz, borde suave, transición aire/mar y "vida" (el color vuelve al limpiar).
render_mode diffuse_lambert, specular_schlick_ggx;
global uniform vec4 foco; // linterna del buzo: posición e intensidad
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
#endif
varying vec3 wp;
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
}
void fragment() {
	vec3 c = texture(albedo, UV).rgb;
	float bajo_agua = smoothstep(0.08, -0.18, wp.y);
	float seco = 1.0 - bajo_agua;
	float mojado = smoothstep(-0.30, 0.0, wp.y) * smoothstep(0.35, 0.04, wp.y);
	float v = mix(1.0, texture(vida, wp.xz / lado + 0.5).r, usa_vida * bajo_agua);
	// Giro de tono: el mismo coral sale en varios colores.
	float ct = cos(tono); float st = sin(tono); vec3 eje = vec3(0.57735);
	c = max(c * ct + cross(eje, c) * st + eje * dot(eje, c) * (1.0 - ct), vec3(0.0));
	float g = dot(c, vec3(0.3, 0.59, 0.11));
	// Sin limpiar, el coral está blanqueado; al limpiar vuelve el color.
	c = mix(vec3(sqrt(g) * 0.78 + 0.10) * vec3(0.95, 0.91, 0.82), max(mix(vec3(g), c, 1.18), vec3(0.0)) * 1.12, smoothstep(0.1, 0.95, v));
	c = mix(c, vec3(0.50, 0.50, 0.45) * (0.30 + 1.05 * sqrt(g)), piedra);
	if (mugre > 0.0) {
		float m = texture(caustica, op.xy * 0.42).r * 0.6 + texture(caustica, op.zy * 0.31 + 0.4).r * 0.6;
		c = mix(c, mix(vec3(0.15, 0.135, 0.07), vec3(0.34, 0.36, 0.15), m) * (0.65 + 0.7 * sqrt(g)), smoothstep(0.0, 0.16, mugre * 1.35 - m) * 0.94);
	}
	c *= 1.0 - 0.45 * interior;
	// Franja húmeda en la línea de flotación (casco del barco, pilotes, rocas costeras).
	c *= mix(1.0, 0.84, mojado);
	// Neopreno oscuro, metal cepillado (tanque y herramientas) y cristales aguamarina: se detectan por color.
	float luma_c = clamp(dot(c, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	float croma = max(max(c.r, c.g), c.b) - min(min(c.r, c.g), c.b);
	float sin_vida = 1.0 - clamp(usa_vida, 0.0, 1.0);
	float oscuro = smoothstep(0.09, 0.018, luma_c) * sin_vida * (1.0 - piedra);
	float metalico = smoothstep(0.22, 0.36, luma_c) * smoothstep(0.76, 0.56, luma_c) * smoothstep(0.18, 0.04, croma) * sin_vida * (1.0 - piedra);
	float cristal = smoothstep(0.46, 0.80, min(c.g, c.b) - c.r) * smoothstep(0.45, 0.82, max(c.g, c.b)) * sin_vida;

	// Tinte marino por profundidad al mirar bajo el agua desde la superficie.
	float cam_arriba = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y);
	float prof = min(wp.y, 0.0);
	float d_agua = -prof;
	float tinte_sup = cam_arriba * bajo_agua * (1.0 - exp(-d_agua * 0.075)) * 0.65;
	vec3 col_agua_sup = mix(vec3(0.05, 0.46, 0.56), vec3(0.02, 0.14, 0.34), smoothstep(4.0, 28.0, d_agua));
	vec3 c_base = mix(c, col_agua_sup, tinte_sup);

	ALBEDO = c_base;
	float r_base = mix(rugoso, min(rugoso, 0.36), oscuro);
	r_base = mix(r_base, min(r_base, 0.25), metalico);
	r_base = mix(r_base, min(r_base, 0.18), cristal);
	ROUGHNESS = mix(r_base, min(r_base, 0.20), mojado);
	float sp_base = mix(0.4, 0.60, max(oscuro, cristal));
	sp_base = mix(sp_base, 0.72, metalico);
	SPECULAR = mix(sp_base, 0.68, mojado);
#ifdef CON_NORMAL
	NORMAL_MAP = texture(relieve, UV).rgb;
#endif
	float arriba = smoothstep(-0.15, 0.8, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	vec2 q = wp.xz + wp.y * 0.25;
	float ca = min(texture(caustica, q * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, q * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	ca *= 1.0 - interior;
	float borde = (1.0 - interior * 0.8) * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), mix(3.0, 3.8, oscuro));
	vec3 lf = foco.xyz - wp;
	float alcance_foco = 0.006 / max(1.0, foco.w * 1.15);
	float luz_foco = min(foco.w / (1.0 + 1.15 * foco.w), 0.65);
	float luma_b = clamp(dot(c_base, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec3 foco_c = c_base * (1.0 - 0.35 * luma_b);
	float ca_f = mix(1.5, 0.72, cam_arriba);
	vec3 em_agua = foco_c * luz_foco * bajo_agua * exp(-dot(lf, lf) * alcance_foco) * vec3(0.92, 0.97, 1.0)
		+ c_base * (ca * ca_f * exp(prof * 0.045) * arriba * bajo_agua)
		+ mix(vec3(0.16, 0.52, 0.56), vec3(0.03, 0.22, 0.46), oscuro) * borde * mix(0.42, 0.26, oscuro) * exp(prof * 0.02) * bajo_agua;
	vec3 em_seco = (c_base * (0.06 * arriba) + mix(vec3(0.28, 0.44, 0.54), vec3(0.10, 0.26, 0.46), oscuro) * borde * mix(0.14, 0.075, oscuro) * arriba) * seco;
	vec3 em_cristal = c_base * cristal * (0.26 + 0.14 * sin(TIME * 2.4 + wp.x * 0.9 + wp.z * 0.7)) * mix(0.45, 1.0, bajo_agua);
	EMISSION = em_agua + em_seco + em_cristal + c_base * mix(0.17, 0.07, seco) + c_base * (brillo * (0.55 + 0.45 * sin(TIME * 3.0 + wp.x)));
}
