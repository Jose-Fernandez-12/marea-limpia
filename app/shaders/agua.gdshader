shader_type spatial;
// Un solo efecto para todo lo sencillo: cada programa extra alarga la carga en el teléfono.
// tipo: 0 fondo/cielo, 1 superficie, 2 rayo de luz, 3 plancton, 4 dibujo del mural, 5 sombra, 6 burbuja, 7 sonar/SOS, 8 reflector, 9 destello de lo que falta por recoger
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "mar.gdshaderinc"
uniform int tipo = 0;
uniform sampler2D caustica : repeat_enable, filter_linear_mipmap;
uniform sampler2D olas : repeat_enable, filter_linear_mipmap; // oleaje: pendiente (rg) y altura (b)
uniform sampler2D fondo : filter_linear, repeat_disable; // profundidad / 24 m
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
	if (tipo == 9) {
		vec3 o = MODEL_MATRIX[3].xyz; float d = length(o - CAMERA_POSITION_WORLD); float e = length(MODEL_MATRIX[0].xyz);
		p = VIEW_MATRIX * vec4(o, 1.0); p.z += min(0.7 * e, d * 0.3); // delante de la pieza, para que no la tape su propia malla
		float lat = pow(0.5 + 0.5 * sin(TIME * 2.4 + o.x * 1.7 + o.z * 2.3), 2.0);
		p.xy += VERTEX.xy * (0.46 + 0.056 * d) * mix(1.0, 1.4, e - 1.0) * (0.70 + 0.30 * lat);
		a = (0.60 + 0.40 * lat) * smoothstep(1.4, 3.5, d) * smoothstep(33.0 * e, 24.0 * e, d); wp = o; v = VERTEX; ln = vec3(e, 0.0, 0.0);
	}
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	vec3 h = horizonte.rgb; float luz = horizonte.w; vec3 c = h; float al = 1.0;
	float arriba_cam = smoothstep(-0.15, 0.02, CAMERA_POSITION_WORLD.y);
	vec3 sun_dir = SOL_DIR;

	if (tipo == 0) {
		vec3 d = normalize(v); float y = d.y;
		// Bajo el agua: domo turquesa + ventana de Snell
		vec3 c_agua = agua_en(d);
		c_agua += vec3(0.75, 0.88, 0.80) * luz * pow(clamp(dot(d, normalize(vec3(0.35, 1.0, 0.3))), 0.0, 1.0), 18.0);

		// Sobre el agua: cielo tropical soleado + disco solar + nubes suaves + horizonte oceánico
		vec3 c_zenit = vec3(0.060, 0.190, 0.480);
		vec3 c_medio = vec3(0.170, 0.385, 0.660);
		vec3 c_horiz = vec3(0.560, 0.700, 0.780);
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
		if (y > 0.015 && arriba_cam > 0.0) {
			vec2 uv_n = d.xz / (y + 0.18) * 1.15 + vec2(TIME * 0.014, TIME * 0.006);
			float nb = fbm_nube(uv_n);
			float n_mask = smoothstep(0.49, 0.76, nb) * smoothstep(0.02, 0.22, y) * smoothstep(0.95, 0.42, y);
			float nb_luz = fbm_nube(uv_n + sun_dir.xz * 0.12);
			vec3 c_nube = mix(vec3(0.50, 0.57, 0.66), vec3(1.16, 1.11, 1.04), smoothstep(0.32, 0.74, 1.0 - nb_luz + sd * 0.35));
			c_cielo = mix(c_cielo, c_nube, n_mask * 0.78);
		}
		// Reflejo marino suave bajo el horizonte (y < 0) para unión sin cortes con el mar
		if (y < 0.0) {
			vec3 c_mar_h = mar_lejos(d);
			c_cielo = mix(c_cielo, c_mar_h, smoothstep(0.0, -0.025, y));
		}
		c = mix(c_agua, c_cielo, arriba_cam);
	} else if (tipo == 1) {
		vec3 vd = normalize(CAMERA_POSITION_WORLD - wp); float dist = length(wp.xz - CAMERA_POSITION_WORLD.xz);
		vec3 o = ola_info(wp.xz, TIME);
		// Tres trenes de olas del mismo espectro a distinta escala; de lejos los pequeños se promedian solos
		vec3 w1 = texture(olas, wp.xz * 0.021 + TIME * vec2(0.010, 0.007)).xyz; vec3 w2 = texture(olas, wp.zx * vec2(0.071, -0.071) + TIME * vec2(-0.018, 0.013)).xyz;
		vec3 w3 = texture(olas, wp.xz * 0.27 + TIME * vec2(0.055, 0.041)).xyz;
		vec2 pen = (w1.xy * 2.0 - 1.0) * 0.30 + (w2.xy * 2.0 - 1.0) * 0.27 + (w3.xy * 2.0 - 1.0) * 0.17 * smoothstep(60.0, 6.0, dist);
		vec3 wn = normalize(vec3(-o.x * 1.6 - pen.x, 1.0, -o.y * 1.6 - pen.y));
		vec3 c_bajo = vec3(0.0); float al_bajo = 0.0; vec3 c_sup = vec3(0.0); float al_sup = 0.0; // solo se calcula el lado que se ve
		if (arriba_cam < 1.0) {
		// Desde abajo: por la ventana de Snell se ve el cielo; fuera de ella la superficie es un espejo del fondo
		float k = texture(caustica, wp.xz * 0.060 + TIME * vec2(0.014, 0.010)).r;
		float ang = dot(-vd, normalize(vec3(wn.x * 1.5, 1.0, wn.z * 1.5)));
		float ventana = smoothstep(0.56, 0.76, ang);
		vec3 espejo = mix(agua_en(-vd), h * mix(0.85, 1.45, smoothstep(0.05, 0.6, ang)), smoothstep(0.02, 0.35, ang)) + vec3(0.05, 0.10, 0.10) * luz * k * k;
		c_bajo = mix(espejo, h * 1.6 + vec3(0.42, 0.62, 0.66) * luz * (0.86 + 0.28 * w2.z), ventana);
		c_bajo += vec3(1.0, 0.98, 0.88) * luz * pow(clamp(dot(-vd, normalize(vec3(0.35 + wn.x * 0.5, 1.0, 0.3 + wn.z * 0.5))), 0.0, 1.0), 60.0) * 1.6;
		al_bajo = exp(-dot(v, v) * 0.00032) * 0.96;
		}
		if (arriba_cam > 0.0) {

		// Desde arriba: lo que se ve del fondo depende de cuánta agua hay en medio; encima, el reflejo del cielo por Fresnel
		float fres = 0.02 + 0.98 * pow(1.0 - clamp(dot(wn, vd), 0.0, 1.0), 5.0); fres = min(fres, mix(1.0, 0.62, smoothstep(10.0, 70.0, dist)));
		float lv = smoothstep(0.1, 0.8, texture(vida, wp.xz / lado + 0.5).r);
		float hondo = texture(fondo, wp.xz / lado + 0.5 + pen * 0.0012).r * 24.0; float columna = hondo / max(vd.y, 0.22);
		vec3 c_prof = mix(vec3(0.030, 0.300, 0.310), vec3(0.008, 0.112, 0.168), smoothstep(1.0, 15.0, hondo)); // bajío turquesa, mar azul
		c_prof = mix(vec3(0.092, 0.112, 0.052), c_prof, lv) * (0.80 + 0.42 * w1.z);
		c_prof += vec3(0.010, 0.120, 0.105) * lv * smoothstep(0.45, 0.95, w1.z * 0.5 + w2.z * 0.5) * clamp(1.0 - vd.y, 0.0, 1.0); // la luz atraviesa las crestas
		vec3 rf = reflect(-vd, wn); float ry = clamp(rf.y, 0.0, 1.0);
		vec3 c_ref = mix(vec3(0.52, 0.66, 0.75), vec3(0.08, 0.24, 0.53), smoothstep(0.02, 0.75, ry)) * mix(vec3(0.80, 0.82, 0.70), vec3(1.0), lv);
		c_sup = mix(c_prof, c_ref, fres);
		float espuma = smoothstep(0.84, 1.00, w1.z * 0.64 + w2.z * 0.45) * smoothstep(0.50, 0.80, w3.z) * 0.34; // borreguitos
		float ribera = smoothstep(0.95, 0.10, hondo + (w2.z - 0.5) * 0.9); // la ola que llega y se deshace en la playa
		ribera *= smoothstep(0.30, 0.75, w3.z * 0.7 + 0.35 * sin(hondo * 7.0 + TIME * 1.1 + w1.z * 9.0) + ribera * 0.35);
		espuma = clamp(espuma + ribera * 0.85, 0.0, 1.0) * smoothstep(120.0, 50.0, dist);
		float brillo_sol = clamp(dot(rf, sun_dir), 0.0, 1.0); float destello = pow(brillo_sol, 420.0) * 9.0 + pow(brillo_sol, 40.0) * 0.16;
		c_sup = mix(c_sup, vec3(0.80, 0.86, 0.87), espuma) + vec3(1.18, 1.05, 0.82) * destello;
		c_sup = mix(c_sup, mar_lejos(-vd), smoothstep(38.0, 140.0, dist) * 0.96);
		al_sup = 1.0 - (1.0 - fres) * exp(-columna * mix(0.20, 0.085, lv)) * (1.0 - espuma);
		al_sup = clamp(al_sup + min(destello, 1.0) * 0.5, 0.0, 0.985) * smoothstep(0.0, 0.10, hondo + 0.04); al_sup = mix(al_sup, 1.0, smoothstep(50.0, 120.0, dist)) * smoothstep(158.0, 138.0, dist);
		}

		c = mix(c_bajo, c_sup, arriba_cam);
		al = mix(al_bajo, al_sup, arriba_cam);
	} else if (tipo == 2) {
		float s = sin(UV.x * 3.1416); c = h * 2.0 + vec3(0.30, 0.42, 0.40);
		al = s * s * sin(pow(UV.y, 0.6) * 3.1416) * fuerza * (0.6 + 0.4 * sin(TIME * 0.5 + fase)) * smoothstep(0.12, -0.35, CAMERA_POSITION_WORLD.y);
	} else if (tipo == 3) {
		c = vec3(0.85, 1.0, 0.94);
		al = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0) * a * 0.7 * smoothstep(0.05, -0.25, wp.y) * smoothstep(0.20, -0.15, CAMERA_POSITION_WORLD.y);
	} else if (tipo == 9) { // estrella de cuatro puntas: blanca al centro, dorada en los rayos; coral en los montones
		vec2 q = abs(UV - 0.5) * 2.0; float r = length(q);
		float rayo = exp(-q.x * 11.0) * smoothstep(1.0, 0.0, q.y) + exp(-q.y * 11.0) * smoothstep(1.0, 0.0, q.x);
		float centro = exp(-r * r * 26.0); float halo = exp(-r * r * 5.0) * 0.26 * smoothstep(1.0, 0.7, r);
		c = mix(mix(vec3(1.0, 0.84, 0.36), vec3(1.0, 0.56, 0.30), step(1.4, ln.x)), vec3(1.0, 0.99, 0.92), clamp(centro + rayo * 0.35, 0.0, 1.0));
		al = clamp(centro + rayo * 0.62 + halo, 0.0, 1.0) * a;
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
			al = clamp(m * fuerza, 0.0, 0.95) * mix(1.0, 0.22, es_sos);
		}
	} else if (tipo == 8) { // cono de luz de los pesqueros
		float f = abs(dot(normalize(NORMAL), normalize(VIEW)));
		c = mix(vec3(1.0, 0.93, 0.62), vec3(1.0, 0.25, 0.15), fase); al = pow(f, 2.4) * fuerza * smoothstep(1.0, 0.25, UV.y * 2.0 - 0.3) * mix(claro(length(wp - CAMERA_POSITION_WORLD)), 1.0, smoothstep(-0.1, 0.1, CAMERA_POSITION_WORLD.y));
	} else {
		c = vec3(0.85, 1.0, 1.0); al = 0.18 + 0.6 * pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.0);
		al *= smoothstep(1.2, 3.2, length(wp - CAMERA_POSITION_WORLD)) * smoothstep(0.12, -0.08, wp.y); // de cerca o fuera del agua se desvanece
	}
	ALBEDO = c; ALPHA = al;
}
