shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
global uniform vec4 foco;
uniform sampler2D arena : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D relieve : repeat_enable, filter_linear_mipmap;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D vida : filter_linear, repeat_disable, hint_default_white;
varying vec3 wp; varying vec3 wn;
void vertex() { wp = VERTEX; wn = NORMAL; }
void fragment() {
	vec2 u = wp.xz * 0.13;
	vec3 c = texture(arena, u).rgb;
	vec3 grande = texture(arena, u * 0.21 + 0.3).rgb;
	c *= 0.72 + 0.42 * grande.r;
	vec3 n = normalize(wn);
	float roca = smoothstep(0.86, 0.68, n.y + (grande.g - 0.7) * 0.25);
	c = mix(c, c * vec3(0.60, 0.52, 0.56), roca);
	c = mix(c, c * vec3(0.42, 0.62, 0.95), smoothstep(-21.0, -38.0, wp.y));
	float v = texture(vida, wp.xz / 260.0 + 0.5).r;
	c = mix(c * vec3(0.60, 0.62, 0.56), c * vec3(0.96, 0.90, 0.82), v);
	vec3 t = texture(relieve, u).xyz * 2.0 - 1.0;
	n = normalize(n + vec3(t.x, 0.0, t.y) * 0.55 * (1.0 - roca));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ALBEDO = c;
	float ca = min(texture(caustica, wp.xz * 0.115 + vec2(TIME * 0.023, TIME * 0.017)).r, texture(caustica, wp.xz * 0.137 + vec2(-TIME * 0.019, TIME * 0.026)).r);
	vec3 lf = foco.xyz - wp;
	EMISSION = c * foco.w * exp(-dot(lf, lf) * 0.006) * vec3(0.92, 0.97, 1.0) + c * ca * 1.5 * exp(wp.y * 0.05);
}
