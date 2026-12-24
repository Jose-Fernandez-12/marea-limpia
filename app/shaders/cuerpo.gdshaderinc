// Agua sobre los modelos: reflejos de luz, borde suave y "vida" (el color vuelve al limpiar).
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
	float v = mix(1.0, texture(vida, wp.xz / 260.0 + 0.5).r, usa_vida);
	// Giro de tono: el mismo coral sale en varios colores.
	float ct = cos(tono); float st = sin(tono); vec3 eje = vec3(0.57735);
	c = max(c * ct + cross(eje, c) * st + eje * dot(eje, c) * (1.0 - ct), vec3(0.0));
	float g = dot(c, vec3(0.3, 0.59, 0.11));
	// Sin limpiar, el coral está blanqueado; al limpiar vuelve el color.
	c = mix(vec3(sqrt(g) * 0.78 + 0.10) * vec3(0.95, 0.91, 0.82), max(mix(vec3(g), c, 1.18), vec3(0.0)) * 1.12, smoothstep(0.1, 0.95, v));
	ALBEDO = c;
	ROUGHNESS = rugoso;
	SPECULAR = 0.4;
#ifdef CON_NORMAL
	NORMAL_MAP = texture(relieve, UV).rgb;
#endif
	float arriba = smoothstep(-0.15, 0.8, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	vec2 q = wp.xz + wp.y * 0.25;
	float ca = min(texture(caustica, q * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, q * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	float borde = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 lf = foco.xyz - wp;
	EMISSION = c * foco.w * exp(-dot(lf, lf) * 0.006) * vec3(0.92, 0.97, 1.0) + c * 0.17 + c * (ca * 1.5 * exp(wp.y * 0.045) * arriba + brillo * (0.55 + 0.45 * sin(TIME * 3.0 + wp.x))) + vec3(0.16, 0.52, 0.56) * borde * 0.42 * exp(wp.y * 0.02);
}
