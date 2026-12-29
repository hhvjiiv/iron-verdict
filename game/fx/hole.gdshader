shader_type spatial;
render_mode unshaded, cull_back, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
varying vec3 v_wp; varying vec3 v_n; varying vec2 v_uv; varying float v_a;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = normalize(mat3(MODEL_MATRIX) * vec3(0.0, 0.0, 1.0)); IV_VOL(v_wp) v_uv = (vec2(mod(COLOR.r * 4.0 + 0.1, 2.0) - mod(mod(COLOR.r * 4.0 + 0.1, 2.0), 1.0), floor((COLOR.r * 4.0 + 0.1) / 2.0)) + UV) * 0.5; v_a = COLOR.a; }
void fragment() { vec4 t = texture(tex, v_uv); vec3 irr = iv_irr_sh(v_shr, v_shg, v_shb, v_n); irr = mix(vec3(dot(irr, vec3(0.30, 0.50, 0.20))), irr, 0.72) * 1.32; // same bounce treatment as the wall around it
	 float nl = max(dot(v_n, iv_sun_dir), 0.0); float d = length(CAMERA_POSITION_WORLD - v_wp); vec3 V = (CAMERA_POSITION_WORLD - v_wp) / d; ALBEDO = iv_out(iv_fogged(t.rgb * (irr + iv_sun_col * nl * v_shs), v_wp, V, d)); ALPHA = t.a * v_a; }
