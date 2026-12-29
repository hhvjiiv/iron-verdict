shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, depth_draw_never, blend_mix, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2DArray tex_a : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D lm_a : filter_linear, repeat_disable;
uniform sampler2D lm_b : filter_linear, repeat_disable;
varying flat float v_lay; varying vec3 v_wp; varying vec3 v_n;
void vertex() { v_lay = CUSTOM0.x * 255.0; v_wp = VERTEX; v_n = NORMAL; }
void fragment() {
	float li = floor(v_lay + 0.5); vec4 a = texture(tex_a, vec3(UV, li));
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist; vec3 N = normalize(v_n);
	vec4 l0 = texture(lm_a, UV2); vec4 l1 = texture(lm_b, UV2); vec3 irr = l0.rgb * l0.rgb * LM_MAX; float sv = l1.a; vec2 sh = iv_shadow(v_wp + N * 0.02, max(dot(N, iv_sun_dir), 0.0));
	sv = iv_sh_par.x > 1.5 ? mix(sv, sh.x, sh.y) : min(sv, mix(1.0, sh.x, sh.y));
	float puddle = step(21.5, li) * step(li, 22.5);
	vec3 c = iv_shade(v_wp, N, V, a.rgb * COLOR.rgb * 2.0, mix(0.85, 0.06, puddle), 0.0, irr, sv, 1.0);
	ALPHA = a.a * COLOR.a; ALBEDO = iv_out(iv_fogged(c, v_wp, V, dist));
}
