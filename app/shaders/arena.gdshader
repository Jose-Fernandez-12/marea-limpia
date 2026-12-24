shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
global uniform vec4 foco;
uniform sampler2D arena : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D relieve : repeat_enable, filter_linear_mipmap;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D vida : filter_linear, repeat_disable, hint_default_white;
uniform float lado = 576.0;
uniform float cueva = 0.0;      // roca de las cuevas: textura por tres lados y sombra guardada en el color
uniform vec4 cuevas[3];         // x, z, radio y altura del techo: ahí adentro el piso no recibe sol
uniform vec3 tinte : source_color = vec3(1.0);
varying vec3 wp; varying vec3 wn; varying vec3 vc;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vc = COLOR.rgb;
}
void fragment() {
	vec2 u = wp.xz * 0.13;
	vec3 n = normalize(wn);
	vec3 c; vec3 grande; float dentro = 0.0; float ao = 1.0;
	if (cueva > 0.5) {
		vec3 w = pow(abs(n), vec3(3.0)); w /= w.x + w.y + w.z;
		c = texture(arena, wp.zy * 0.10).rgb * w.x + texture(arena, wp.xz * 0.10).rgb * w.y + texture(arena, wp.xy * 0.10).rgb * w.z;
		grande = texture(arena, wp.zy * 0.021).rgb * w.x + texture(arena, wp.xz * 0.021).rgb * w.y + texture(arena, wp.xy * 0.021).rgb * w.z;
		dentro = vc.g; ao = mix(0.35, 1.0, vc.r);
	} else {
		c = texture(arena, u).rgb;
		grande = texture(arena, u * 0.21 + 0.3).rgb;
		for (int i = 0; i < 3; i++) dentro = max(dentro, smoothstep(cuevas[i].z, cuevas[i].z * 0.72, distance(wp.xz, cuevas[i].xy)));
	}
	c *= 0.72 + 0.42 * grande.r;
	float roca = smoothstep(0.86, 0.68, n.y + (grande.g - 0.7) * 0.25);
	c = mix(c, c * vec3(0.60, 0.52, 0.56), max(roca, cueva));
	c *= mix(vec3(1.0), tinte * ao * (0.75 + 0.5 * grande.g), cueva);

	// Altura relativa a la línea de ola para costa, arena seca y fondo marino.
	float ola_y = sin(wp.x * 0.22 + wp.z * 0.14 + TIME * 1.35) * 0.065 + cos(wp.x * 0.16 - wp.z * 0.25 + TIME * 1.05) * 0.05;
	float rel_y = wp.y - ola_y;
	float bajo_agua = smoothstep(0.06, -0.18, rel_y);
	float seco = 1.0 - bajo_agua;
	float mojado = smoothstep(-0.30, -0.02, rel_y) * smoothstep(0.38, 0.05, rel_y);

	// Tinte de profundidad en la hoya azul y recuperación de "vida" bajo el agua.
	c = mix(c, c * vec3(0.42, 0.62, 0.95), smoothstep(-21.0, -38.0, wp.y));
	float v = mix(texture(vida, wp.xz / lado + 0.5).r, 1.0, seco);
	c = mix(c * vec3(0.44, 0.43, 0.29), c * vec3(0.96, 0.90, 0.82), v); // sucio: arena parda y aceitosa
	c *= 1.0 - 0.35 * dentro;

	// Playa tropical cálida sobre el mar, franja húmeda costera y verde natural en la cima de la isla.
	vec3 c_playa = c * vec3(0.74, 0.65, 0.52);
	float pasto_isla = smoothstep(1.25, 2.05, wp.y) * smoothstep(0.75, 0.90, n.y) * smoothstep(0.32, 0.70, grande.r) * (1.0 - roca);
	c_playa = mix(c_playa, c * vec3(0.28, 0.54, 0.22), pasto_isla * 0.72);
	c = mix(c, c_playa, smoothstep(0.02, 0.36, rel_y));
	c = mix(c, c * vec3(0.72, 0.68, 0.60), mojado * (1.0 - roca * 0.4));

	// Espuma suave de orilla donde el oleaje besa la playa.
	float espuma = exp(-pow((rel_y - 0.01) * 16.0, 2.0)) * (0.48 + 0.52 * sin(wp.x * 0.55 + wp.z * 0.48 - TIME * 2.2)) * (1.0 - roca * 0.5);
	c = mix(c, vec3(0.84, 0.92, 0.94), espuma * 0.68);

	// Absorción acuática limpia al mirar el fondo desde arriba del agua.
	float cam_arriba = smoothstep(-0.15, 0.05, CAMERA_POSITION_WORLD.y);
	float prof = min(wp.y, 0.0);
	float tinte_sup = cam_arriba * bajo_agua * (1.0 - exp(prof * 0.08)) * 0.70;
	vec3 col_agua_sup = mix(vec3(0.05, 0.46, 0.56), vec3(0.02, 0.14, 0.34), smoothstep(4.0, 28.0, -prof));
	c = mix(c, col_agua_sup, tinte_sup);

	vec3 t = texture(relieve, u).xyz * 2.0 - 1.0;
	float onda_rel = mix(0.55, 0.30, smoothstep(-0.05, 0.55, rel_y));
	if (cueva < 0.5) n = normalize(n + vec3(t.x, 0.0, t.y) * onda_rel * (1.0 - roca));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = c;

	float ca = min(texture(caustica, wp.xz * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, wp.xz * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	ca *= 1.0 - dentro;
	vec3 lf = foco.xyz - wp;
	float alcance_foco = 0.006 / max(1.0, foco.w * 1.15);
	float luz_foco = min(foco.w / (1.0 + 1.15 * foco.w), 0.65);
	float luma_c = clamp(dot(c, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec3 foco_c = c * (1.0 - 0.35 * luma_c);
	float ca_f = mix(1.5, 0.65, cam_arriba);
	EMISSION = foco_c * luz_foco * bajo_agua * exp(-dot(lf, lf) * alcance_foco) * vec3(0.92, 0.97, 1.0)
		+ c * ca * ca_f * exp(prof * 0.05) * bajo_agua
		+ vec3(0.82, 0.92, 0.94) * espuma * 0.14;
}
