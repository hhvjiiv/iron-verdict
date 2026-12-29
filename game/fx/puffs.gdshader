shader_type spatial;
render_mode unshaded, cull_disabled, blend_premul_alpha, depth_draw_never, fog_disabled, shadows_disabled;
// Every particle in the game. The instance matrix is raw data: rows hold origin, velocity, sizes+gravity, birth+life+type.
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2D atlas : filter_linear_mipmap, repeat_disable;
uniform float now = 0.0;
varying vec4 v_col; varying vec2 v_uv; varying float v_k; varying vec3 v_wp; varying float v_add;
float h(float n) { return fract(sin(n * 91.345) * 47453.5453); }
void vertex() {
	vec3 org = vec3(MODEL_MATRIX[0].x, MODEL_MATRIX[1].x, MODEL_MATRIX[2].x); vec3 vel = vec3(MODEL_MATRIX[0].y, MODEL_MATRIX[1].y, MODEL_MATRIX[2].y); vec3 sg = vec3(MODEL_MATRIX[0].z, MODEL_MATRIX[1].z, MODEL_MATRIX[2].z); vec3 bt = MODEL_MATRIX[3].xyz;
	float age = now - bt.x; float k = age / max(bt.y, 0.001); float type = floor(bt.z); float stretch = fract(bt.z) * 10.0; float id = float(INSTANCE_ID);
	if (k < 0.0 || k > 1.0) { POSITION = vec4(2.0, 2.0, 2.0, 1.0); }
	else {
		float drag = type < 8.0 || type > 13.5 ? 3.2 : 0.6; vec3 p = org + vel * ((1.0 - exp(-age * drag)) / drag) + vec3(0.0, -0.5 * sg.z * age * age, 0.0); float sz = mix(sg.x, sg.y, type < 8.0 ? 1.0 - pow(1.0 - k, 2.6) : k);
		vec3 cr = INV_VIEW_MATRIX[0].xyz; vec3 cu = INV_VIEW_MATRIX[1].xyz; float a = h(id) * 6.283 + (type < 8.0 ? (h(id + 3.0) - 0.5) * age * 0.9 : age * 9.0 * (h(id + 5.0) - 0.5) * step(9.5, type) * step(type, 11.5)); vec2 q = VERTEX.xy * 2.0; vec3 wp;
		if (stretch > 0.5) { vec3 d = vel * exp(-age * drag) + vec3(0.0, -sg.z * age, 0.0); float dl = length(d); d /= max(dl, 0.001); vec3 s = normalize(cross(d, CAMERA_POSITION_WORLD - p)); wp = p + s * q.x * sz + d * q.y * sz * stretch * clamp(dl * 0.25, 1.0, 9.0); }
		else { vec2 r = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a)); wp = p + (cr * r.x + cu * r.y) * sz; }
		POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(wp, 1.0)); v_wp = wp;
	}
	float cell = type; v_uv = (vec2(mod(cell, 4.0), floor(cell / 4.0)) + clamp(UV, 0.01, 0.99)) * 0.25; v_k = k; v_col = COLOR; v_add = step(3.5, type) * step(type, 9.5) + step(11.5, type) * step(type, 13.5) + step(14.5, type);
}
void fragment() {
	vec4 t = texture(atlas, v_uv); float fade = smoothstep(0.0, 0.06, v_k) * (1.0 - smoothstep(0.35, 1.0, v_k)); float dist = length(CAMERA_POSITION_WORLD - v_wp); float nearf = smoothstep(0.15, 0.7, dist);
	float a = t.a * v_col.a * nearf; vec3 c;
	if (v_add > 0.5) { a *= 1.0 - smoothstep(0.2, 1.0, v_k); c = iv_out(v_col.rgb * t.r * 6.0) * a; a *= 0.12; }
	else { a *= fade; c = iv_out(v_col.rgb * (0.55 + 0.75 * t.r)) * a; }
	ALBEDO = c; ALPHA = a; if (a < 0.003) discard;
}
