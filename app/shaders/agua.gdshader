shader_type spatial;
// Un solo efecto para todo lo sencillo: cada programa extra alarga la carga en el teléfono.
// tipo: 0 fondo/cielo, 1 superficie, 2 rayo de luz, 3 plancton, 4 dibujo del mural, 5 sombra, 6 burbuja, 7 sonar/SOS, 8 reflector
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
global uniform vec4 horizonte; // color del agua en este punto y cantidad de luz
uniform int tipo = 0;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D dibujo : source_color, repeat_disable, filter_nearest;
uniform float fuerza = 0.1;
uniform float fase = 0.0;
uniform sampler2D vida : filter_linear, repeat_disable, hint_default_white;
uniform float lado = 576.0;
varying vec3 v; varying vec3 wp; varying vec3 ln; varying float a;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float ruido2(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm_nube(vec2 p) {
	return 0.54 * ruido2(p) + 0.30 * ruido2(p * 2.07 + vec2(3.1, 1.7)) + 0.16 * ruido2(p * 4.19 + vec2(7.3, 5.2));
}
vec3 ola_info(vec2 p, float t) {
	float p1 = p.x * 0.22 + p.y * 0.14 + t * 1.35;
	float p2 = p.x * 0.16 - p.y * 0.25 + t * 1.05;
	float p3 = (p.x - p.y) * 0.42 + t * 2.1;
	float h = sin(p1) * 0.085 + cos(p2) * 0.065 + sin(p3) * 0.028;
	float dx = cos(p1) * 0.0187 - sin(p2) * 0.0104 + cos(p3) * 0.01176;
	float dz = cos(p1) * 0.0119 + sin(p2) * 0.01625 - cos(p3) * 0.01176;
	return vec3(dx, dz, h);
}

void vertex() {
	v = VERTEX;
	ln = length(NORMAL) > 0.001 ? normalize(NORMAL) : vec3(0.0, 1.0, 0.0);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	a = 1.0;
	if (tipo == 1) {
		float dist_w = length(wp.xz - CAMERA_POSITION_WORLD.xz);
		float amp = smoothstep(145.0, 22.0, dist_w);
		wp.y += ola_info(wp.xz, TIME).z * amp;
	}
	vec4 p = VIEW_MATRIX * vec4(wp, 1.0);
	if (tipo == 3) {
		vec3 o = MODEL_MATRIX[3].xyz + vec3(sin(TIME * 0.2), TIME * 0.12, cos(TIME * 0.17));
		vec3 q = mod(o - CAMERA_POSITION_WORLD, 34.0) - 17.0;
		float d = length(q); a = smoothstep(17.0, 9.0, d) * smoothstep(0.6, 2.0, d);
		wp = q + CAMERA_POSITION_WORLD;
		p = VIEW_MATRIX * vec4(wp, 1.0);
		p.xy += VERTEX.xy * (0.5 + fract(o.x * 7.0));
	}
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	vec3 h = horizonte.rgb; float luz = horizonte.w; vec3 c = h; float al = 1.0;
	float arriba_cam = smoothstep(-0.15, 0.02, CAMERA_POSITION_WORLD.y);
	vec3 sun_dir = normalize(vec3(0.25, 0.52, -0.81));

	if (tipo == 0) {
		vec3 d = normalize(v); float y = d.y;
		// Bajo el agua: domo turquesa + ventana de Snell
		vec3 c_agua = mix(h, h * 0.42, smoothstep(0.0, -0.8, y));
		c_agua = mix(c_agua, h * 1.15 + vec3(0.10, 0.34, 0.32) * luz, smoothstep(0.02, 0.75, y));
		c_agua += vec3(0.55, 0.62, 0.45) * luz * pow(clamp(dot(d, normalize(vec3(0.35, 1.0, 0.3))), 0.0, 1.0), 14.0);

		// Sobre el agua: cielo tropical soleado + disco solar + nubes suaves + horizonte oceánico
		vec3 c_zenit = vec3(0.045, 0.28, 0.78);
		vec3 c_medio = vec3(0.12, 0.56, 0.88);
		vec3 c_horiz = vec3(0.46, 0.86, 0.92);
		vec3 c_cielo = mix(c_horiz, c_medio, smoothstep(0.0, 0.26, max(y, 0.0)));
		c_cielo = mix(c_cielo, c_zenit, smoothstep(0.22, 0.85, max(y, 0.0)));

		float sd = clamp(dot(d, sun_dir), 0.0, 1.0);
		float sun_az = clamp(dot(normalize(vec2(d.x, d.z) + vec2(1e-5)), normalize(sun_dir.xz)), 0.0, 1.0);
		// Calidez solar en el horizonte + corona + disco radiante
		c_cielo += vec3(0.24, 0.16, 0.05) * pow(sun_az, 3.0) * exp(-abs(y) * 5.0);
		c_cielo += vec3(0.65, 0.46, 0.18) * pow(sd, 6.0) * 0.42;
		c_cielo += vec3(1.0, 0.90, 0.62) * pow(sd, 48.0) * 0.80;
		c_cielo += vec3(1.30, 1.20, 0.95) * smoothstep(0.9962, 0.9988, sd);

		// Bandas suaves de nubes tropicales
		if (y > 0.015) {
			vec2 uv_n = d.xz / (y + 0.18) * 1.15 + vec2(TIME * 0.014, TIME * 0.006);
			float nb = fbm_nube(uv_n);
			float n_mask = smoothstep(0.49, 0.76, nb) * smoothstep(0.02, 0.22, y) * smoothstep(0.95, 0.42, y);
			float nb_luz = fbm_nube(uv_n + sun_dir.xz * 0.12);
			vec3 c_nube = mix(vec3(0.56, 0.78, 0.90), vec3(1.06, 1.02, 0.96), smoothstep(0.32, 0.74, 1.0 - nb_luz + sd * 0.35));
			c_cielo = mix(c_cielo, c_nube, n_mask * 0.78);
		}
		// Reflejo marino suave bajo el horizonte (y < 0) para unión sin cortes con el mar
		if (y < 0.0) {
			vec3 c_mar_h = mix(vec3(0.38, 0.80, 0.88), vec3(0.02, 0.24, 0.46), smoothstep(0.0, -0.24, y));
			c_mar_h += vec3(0.45, 0.36, 0.18) * pow(sun_az, 10.0) * exp(y * 9.0) * 0.55;
			c_cielo = mix(c_cielo, c_mar_h, smoothstep(0.0, -0.025, y));
		}
		c = mix(c_agua, c_cielo, arriba_cam);
	} else if (tipo == 1) {
		float k1 = texture(caustica, wp.xz * 0.052 + TIME * vec2(0.014, 0.010)).r;
		float k2 = texture(caustica, wp.xz * 0.068 - TIME * vec2(0.011, -0.014)).r;
		float k = max(k1, k2);
		// Desde abajo: ventana de Snell brillante y cáusticas
		vec3 vd = normalize(CAMERA_POSITION_WORLD - wp);
		float snell = pow(clamp(-vd.y, 0.0, 1.0), 2.2);
		vec3 c_bajo = mix(h * 1.2 + vec3(0.06, 0.25, 0.25), vec3(0.88, 1.0, 0.96), clamp(k * 0.78 + snell * 0.22, 0.0, 1.0));
		float al_bajo = exp(-dot(v, v) * 0.00032) * 0.95;

		// Desde arriba: océano turquesa vivo con Fresnel, reflejo del cielo, espuma en crestas y destellos solares
		vec3 o = ola_info(wp.xz, TIME);
		float s1 = texture(caustica, wp.xz * 0.145 + TIME * vec2(0.022, 0.015)).r;
		float s2 = texture(caustica, wp.xz * 0.195 - TIME * vec2(0.018, -0.021)).r;
		float ks = (s1 + s2) * 0.5;
		vec3 wn = normalize(vec3(-o.x * 2.4 + (s1 - s2) * 0.30, 1.0, -o.y * 2.4 + (s2 - 0.5) * 0.22));
		float fres = pow(1.0 - clamp(dot(wn, vd), 0.0, 1.0), 3.2);
		float lv = smoothstep(0.1, 0.8, texture(vida, wp.xz / lado + 0.5).r);
		vec3 c_prof = mix(vec3(0.115, 0.165, 0.055) + vec3(0.06, 0.07, 0.03) * ks, vec3(0.030, 0.43, 0.52) + vec3(0.03, 0.14, 0.16) * ks, lv);
		vec3 c_ref = mix(vec3(0.36, 0.50, 0.40), vec3(0.30, 0.78, 0.94), lv);
		vec3 c_sup = mix(c_prof, c_ref, clamp(fres * 0.85 + 0.12, 0.0, 1.0));
		float cresta = smoothstep(0.085, 0.160, o.z) * smoothstep(0.45, 0.85, ks);
		c_sup = mix(c_sup, vec3(0.88, 0.98, 0.99), cresta * 0.55);
		vec3 hv = normalize(vd + sun_dir);
		float ndh = clamp(dot(wn, hv), 0.0, 1.0);
		float destello = pow(ndh, 130.0) * 1.20 + pow(ndh, 28.0) * smoothstep(0.55, 0.88, ks) * 0.60;
		c_sup += vec3(1.18, 1.08, 0.82) * destello;
		float dist = length(wp.xz - CAMERA_POSITION_WORLD.xz);
		float sun_az = clamp(dot(normalize(wp.xz - CAMERA_POSITION_WORLD.xz + vec2(1e-5)), normalize(sun_dir.xz)), 0.0, 1.0);
		vec3 c_hor = vec3(0.46, 0.86, 0.92) + vec3(0.18, 0.12, 0.04) * pow(sun_az, 3.0);
		c_sup = mix(c_sup, c_hor, smoothstep(42.0, 142.0, dist));
		float al_sup = clamp(mix(0.58, 0.95, clamp(fres * 0.88 + smoothstep(20.0, 100.0, dist) * 0.56, 0.0, 1.0)) + cresta * 0.30 + min(destello, 0.5) * 0.36, 0.0, 0.98);
		al_sup *= smoothstep(158.0, 138.0, dist);

		c = mix(c_bajo, c_sup, arriba_cam);
		al = mix(al_bajo, al_sup, arriba_cam);
	} else if (tipo == 2) {
		float s = sin(UV.x * 3.1416); c = vec3(0.75, 1.0, 0.92);
		al = s * s * sin(pow(UV.y, 0.6) * 3.1416) * fuerza * (0.6 + 0.4 * sin(TIME * 0.5 + fase)) * smoothstep(0.12, -0.35, CAMERA_POSITION_WORLD.y);
	} else if (tipo == 3) {
		c = vec3(0.85, 1.0, 0.94);
		al = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0) * a * 0.7 * smoothstep(0.05, -0.25, wp.y) * smoothstep(0.20, -0.15, CAMERA_POSITION_WORLD.y);
	} else if (tipo == 4) {
		vec3 m_bajo = mix(h, texture(dibujo, UV).rgb, exp(-length(wp - CAMERA_POSITION_WORLD) * 0.013));
		vec3 m_sup = mix(m_bajo, vec3(0.03, 0.24, 0.38), 0.72);
		c = mix(m_bajo, m_sup, arriba_cam);
		al = mix(1.0, 0.10, arriba_cam);
	} else if (tipo == 5) {
		c = vec3(0.004, 0.02, 0.04); al = smoothstep(1.0, 0.1, length(UV - 0.5) * 2.0) * fuerza;
	} else if (tipo == 7) {
		// Pulso de Sonar (fase < 0.5 -> cian brillante) o Halo SOS de rescate (fase >= 0.5 -> coral/oro pulsante)
		float es_sos = step(0.5, fase);
		float latido = 0.5 + 0.5 * sin(TIME * 5.2 + fase * 6.2831);
		vec3 col_sonar = vec3(0.08, 0.92, 1.0);
		vec3 col_sonar_hi = vec3(0.76, 1.0, 1.0);
		vec3 col_sos = mix(vec3(1.0, 0.22, 0.12), vec3(1.0, 0.76, 0.14), latido);
		vec3 col_sos_hi = vec3(1.0, 0.94, 0.62);
		vec3 base_c = mix(col_sonar, col_sos, es_sos);
		vec3 hi_c = mix(col_sonar_hi, col_sos_hi, es_sos);
		float pulso = mix(1.0, 0.74 + 0.26 * latido, es_sos);
		// Detecta automáticamente si la malla es plana (Quad/Plane) o 3D (Sphere/Torus)
		float es_plano = step(abs(dot(normalize(ln), v)), 0.001);
		if (es_plano > 0.5) {
			float r = length(UV - 0.5) * 2.0;
			float aro = exp(-pow((r - 0.84) * 9.5, 2.0));
			float pr = fract(TIME * mix(0.65, 0.95, es_sos) + fase);
			float onda = exp(-pow((r - pr * 0.92) * 11.0, 2.0)) * (1.0 - pr);
			float halo = smoothstep(1.0, 0.55, r) * 0.14;
			float m = (aro * 0.95 + onda * 0.85 + halo) * smoothstep(1.0, 0.93, r) * pulso;
			c = mix(base_c, hi_c, clamp(aro + onda * 0.6, 0.0, 1.0));
			al = clamp(m * fuerza, 0.0, 1.0);
		} else {
			float ndv = abs(dot(normalize(NORMAL), normalize(VIEW)));
			float fres = pow(1.0 - clamp(ndv, 0.0, 1.0), 1.85);
			vec3 dir_v = normalize(v);
			float banda = pow(0.5 + 0.5 * sin(dir_v.y * 14.0 - TIME * mix(4.2, 6.5, es_sos)), 6.0);
			float ecu = exp(-pow(dir_v.y * 5.5, 2.0));
			float m = (fres * 0.92 + banda * (0.20 + 0.30 * fres) + ecu * 0.34) * pulso;
			c = mix(base_c, hi_c, clamp(fres * 0.75 + banda * 0.45, 0.0, 1.0));
			al = clamp(m * fuerza, 0.0, 0.95);
		}
	} else if (tipo == 8) { // cono de luz de los pesqueros
		float f = abs(dot(normalize(NORMAL), normalize(VIEW)));
		c = mix(vec3(1.0, 0.93, 0.62), vec3(1.0, 0.25, 0.15), fase); al = pow(f, 1.6) * fuerza * smoothstep(1.0, 0.35, UV.y * 2.0 - 0.3) + 0.05 * fuerza;
	} else {
		c = vec3(0.85, 1.0, 1.0); al = 0.18 + 0.6 * pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.0);
		al *= smoothstep(1.2, 3.2, length(wp - CAMERA_POSITION_WORLD)) * smoothstep(0.12, -0.08, wp.y); // de cerca o fuera del agua se desvanece
	}
	ALBEDO = c; ALPHA = al;
}
