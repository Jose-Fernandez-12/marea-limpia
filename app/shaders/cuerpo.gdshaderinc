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
uniform float lado = 280.0;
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
	VERTEX.x += sin(TIME * 8.0 + VERTEX.z * 3.6 + f * 9.0) * nado * smoothstep(0.35, -0.9, VERTEX.z);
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
	// Franja húmeda en la línea de flotación (casco del barco, pilotes, rocas costeras).
	c *= mix(1.0, 0.84, mojado);

	// Tinte marino por profundidad al mirar bajo el agua desde la superficie.
	float cam_arriba = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y);
	float prof = min(wp.y, 0.0);
	float d_agua = -prof;
	float tinte_sup = cam_arriba * bajo_agua * (1.0 - exp(-d_agua * 0.075)) * 0.65;
	vec3 col_agua_sup = mix(vec3(0.05, 0.46, 0.56), vec3(0.02, 0.14, 0.34), smoothstep(4.0, 28.0, d_agua));
	vec3 c_base = mix(c, col_agua_sup, tinte_sup);

	ALBEDO = c_base;
	ROUGHNESS = mix(rugoso, min(rugoso, 0.22), mojado);
	SPECULAR = mix(0.4, 0.62, mojado);
#ifdef CON_NORMAL
	NORMAL_MAP = texture(relieve, UV).rgb;
#endif
	float arriba = smoothstep(-0.15, 0.8, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	vec2 q = wp.xz + wp.y * 0.25;
	float ca = min(texture(caustica, q * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, q * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	float borde = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 lf = foco.xyz - wp;
	float alcance_foco = 0.006 / max(1.0, foco.w * 1.15);
	float luz_foco = min(foco.w / (1.0 + 1.15 * foco.w), 0.65);
	float luma_b = clamp(dot(c_base, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec3 foco_c = c_base * (1.0 - 0.35 * luma_b);
	float ca_f = mix(1.5, 0.72, cam_arriba);
	vec3 em_agua = foco_c * luz_foco * bajo_agua * exp(-dot(lf, lf) * alcance_foco) * vec3(0.92, 0.97, 1.0)
		+ c_base * (ca * ca_f * exp(prof * 0.045) * arriba * bajo_agua)
		+ vec3(0.16, 0.52, 0.56) * borde * 0.42 * exp(prof * 0.02) * bajo_agua;
	vec3 em_seco = (c_base * (0.06 * arriba) + vec3(0.28, 0.44, 0.54) * borde * 0.14 * arriba) * seco;
	EMISSION = em_agua + em_seco + c_base * mix(0.17, 0.07, seco) + c_base * (brillo * (0.55 + 0.45 * sin(TIME * 3.0 + wp.x)));
}
