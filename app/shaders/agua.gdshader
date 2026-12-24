shader_type spatial;
// Un solo efecto para todo lo sencillo: cada programa extra alarga la carga en el teléfono.
// tipo: 0 fondo, 1 superficie, 2 rayo de luz, 3 plancton, 4 dibujo del mural, 5 sombra, 6 burbuja
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
global uniform vec4 horizonte; // color del agua en este punto y cantidad de luz
uniform int tipo = 0;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D dibujo : source_color, repeat_disable, filter_nearest;
uniform float fuerza = 0.1;
uniform float fase = 0.0;
varying vec3 v; varying vec3 wp; varying float a;
void vertex() {
	v = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; a = 1.0;
	vec4 p = VIEW_MATRIX * vec4(wp, 1.0);
	if (tipo == 3) {
		vec3 o = MODEL_MATRIX[3].xyz + vec3(sin(TIME * 0.2), TIME * 0.12, cos(TIME * 0.17));
		vec3 q = mod(o - CAMERA_POSITION_WORLD, 34.0) - 17.0;
		float d = length(q); a = smoothstep(17.0, 9.0, d) * smoothstep(0.6, 2.0, d);
		p = VIEW_MATRIX * vec4(q + CAMERA_POSITION_WORLD, 1.0);
		p.xy += VERTEX.xy * (0.5 + fract(o.x * 7.0));
	}
	POSITION = PROJECTION_MATRIX * p;
}
void fragment() {
	vec3 h = horizonte.rgb; float luz = horizonte.w; vec3 c = h; float al = 1.0;
	if (tipo == 0) {
		vec3 d = normalize(v); float y = d.y;
		c = mix(h, h * 0.42, smoothstep(0.0, -0.8, y));
		c = mix(c, h * 1.15 + vec3(0.10, 0.34, 0.32) * luz, smoothstep(0.02, 0.75, y));
		c += vec3(0.55, 0.62, 0.45) * luz * pow(clamp(dot(d, normalize(vec3(0.35, 1.0, 0.3))), 0.0, 1.0), 14.0);
	} else if (tipo == 1) {
		float k = max(texture(caustica, wp.xz * 0.05 + TIME * vec2(0.012, 0.009)).r, texture(caustica, wp.xz * 0.061 - TIME * vec2(0.01, -0.013)).r);
		c = mix(h * 1.2 + vec3(0.06, 0.25, 0.25), vec3(0.88, 1.0, 0.96), k * 0.8); al = exp(-dot(v, v) * 0.00032) * 0.95;
	} else if (tipo == 2) {
		float s = sin(UV.x * 3.1416); c = vec3(0.75, 1.0, 0.92); al = s * s * sin(pow(UV.y, 0.6) * 3.1416) * fuerza * (0.6 + 0.4 * sin(TIME * 0.5 + fase));
	} else if (tipo == 3) {
		c = vec3(0.85, 1.0, 0.94); al = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0) * a * 0.7;
	} else if (tipo == 4) {
		c = mix(h, texture(dibujo, UV).rgb, exp(-length(wp - CAMERA_POSITION_WORLD) * 0.013));
	} else if (tipo == 5) {
		c = vec3(0.004, 0.02, 0.04); al = smoothstep(1.0, 0.1, length(UV - 0.5) * 2.0) * fuerza;
	} else {
		c = vec3(0.85, 1.0, 1.0); al = 0.18 + 0.6 * pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.0);
		al *= smoothstep(1.2, 3.2, length(wp - CAMERA_POSITION_WORLD)); // de cerca se desvanece
	}
	ALBEDO = c; ALPHA = al;
}
