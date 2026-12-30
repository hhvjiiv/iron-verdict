shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2DArray tex_a : filter_linear_mipmap, repeat_enable;
varying flat vec2 v_lay; varying vec3 v_wp; varying vec3 v_n; varying vec4 v_irr;
void vertex() {
	v_lay = vec2(floor(CUSTOM0.x * 255.0 + 0.5), CUSTOM0.z); v_n = NORMAL; v_irr = CUSTOM1; float sway = CUSTOM0.y * COLOR.a;
	VERTEX.xz += (sin(TIME * vec2(1.7, 1.3) + VERTEX.zx * 0.8) + 0.35 * sin(TIME * vec2(4.1, 4.7) + VERTEX.xz * 3.1)) * 0.05 * sway; v_wp = VERTEX;
}
void fragment() {
	// far away the picture is averaged down and would thin out: keep its coverage
	vec2 ts = vec2(textureSize(tex_a, 0).xy), gx = dFdx(UV) * ts, gy = dFdy(UV) * ts; float lod = 0.5 * log2(max(max(dot(gx, gx), dot(gy, gy)), 1.0));
	vec4 a = texture(tex_a, vec3(UV, v_lay.x)); vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist;
	float al = a.a * (1.0 + min(lod, 5.0) * 0.07);
	if (v_lay.y > 0.9) al *= smoothstep(0.05, 0.30, abs(dot(normalize(cross(dFdx(v_wp), dFdy(v_wp))), V))); // a card seen edge on gives way to the ones across
	ALPHA = al; ALPHA_SCISSOR_THRESHOLD = 0.42;
	 vec3 base = a.rgb * COLOR.rgb * 2.0; vec3 irr = v_irr.rgb * v_irr.rgb * LM_MAX;
	vec2 sh = iv_shadow(v_wp, 0.5); float sv = iv_sh_par.x > 1.5 ? mix(v_irr.a, sh.x, sh.y) : min(v_irr.a, mix(1.0, sh.x, sh.y)); vec3 N, lit;
	if (v_lay.y > 0.4) { // plants: the card stands for a round body. its normals point sideways at the edges, the middle faces the eye
		N = normalize(v_n + V * sqrt(max(0.02, 1.0 - dot(v_n, v_n)))); float nl = dot(N, iv_sun_dir), thr = max(dot(-V, iv_sun_dir), 0.0);
		lit = irr + iv_sun_col * sv * (0.66 * clamp((nl + 0.75) / 1.75, 0.0, 1.0) + vec3(0.26, 0.25, 0.12) * thr * thr * thr); // light shining through
	} else { N = normalize(v_n); if (dot(N, V) < 0.0) N = -N; float nl = dot(N, iv_sun_dir); lit = irr + iv_sun_col * sv * 0.8 * (max(nl, 0.0) + max(-nl, 0.0) * 0.45); }
	vec3 c = base * lit, z = vec3(0.0); iv_point(iv_l0p, iv_l0c, v_wp, N, V, 0.8, z, z); c += base * z;
	ALBEDO = iv_out(iv_fogged(c, v_wp, V, dist));
}
