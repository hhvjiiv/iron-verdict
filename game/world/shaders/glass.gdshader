shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_draw_never, blend_mix, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
varying vec3 v_wp; varying vec3 v_n;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = MODEL_NORMAL_MATRIX * NORMAL; }
void fragment() {
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist; vec3 N = normalize(v_n); if (dot(N, V) < 0.0) N = -N;
	vec4 nz = texture(noise, v_wp.xy * 0.35 + v_wp.zy * 0.27); float nv = max(dot(N, V), 0.0); float f = 0.05 + 0.95 * pow(1.0 - nv, 5.0);
	vec3 r = iv_pano_s(reflect(-V, N), 0.05); float d = COLOR.a * smoothstep(0.35, 0.8, nz.g) * 0.55;
	ALPHA = clamp(f * 1.4 + d + 0.10, 0.0, 0.92); ALBEDO = iv_out(iv_fogged(mix(r * (f + 0.12) / max(ALPHA, 0.05), vec3(0.32, 0.30, 0.26), d), v_wp, V, dist));
}
