shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2DArray tex_a : filter_linear_mipmap, repeat_enable;
uniform float wind = 0.0;
varying flat float v_lay; varying vec3 v_wp; varying vec3 v_n; varying vec4 v_irr;
void vertex() {
	v_lay = CUSTOM0.x * 255.0; v_n = NORMAL; v_irr = CUSTOM1; float sway = CUSTOM0.y;
	VERTEX.xz += sin(TIME * vec2(1.7, 1.3) + VERTEX.zx * 0.8) * 0.05 * sway; v_wp = VERTEX;
}
void fragment() {
	vec4 a = texture(tex_a, vec3(UV, floor(v_lay + 0.5))); ALPHA = a.a; ALPHA_SCISSOR_THRESHOLD = 0.42;
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist; vec3 N = normalize(v_n); if (dot(N, V) < 0.0) N = -N;
	vec3 base = a.rgb * COLOR.rgb * 2.0; vec3 irr = v_irr.rgb * v_irr.rgb * LM_MAX; vec2 sh = iv_shadow(v_wp, 0.5); float sv = iv_sh_par.x > 1.5 ? mix(v_irr.a, sh.x, sh.y) : min(v_irr.a, mix(1.0, sh.x, sh.y));
	float nl = dot(N, iv_sun_dir); float tr = max(nl, 0.0) + max(-nl, 0.0) * 0.45; vec3 c = base * (irr + iv_sun_col * tr * sv * 0.8);
	vec3 z = vec3(0.0); iv_point(iv_l0p, iv_l0c, v_wp, N, V, 0.8, z, z); c += base * z;
	ALBEDO = iv_out(iv_fogged(c, v_wp, V, dist));
}
