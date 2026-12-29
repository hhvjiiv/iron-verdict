shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
varying vec3 v_wp; varying vec3 v_n; varying vec3 v_c;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = mat3(MODEL_MATRIX) * NORMAL; v_c = COLOR.rgb; IV_VOL(v_wp) }
void fragment() { float d = length(CAMERA_POSITION_WORLD - v_wp); vec3 V = (CAMERA_POSITION_WORLD - v_wp) / d; vec3 N = normalize(v_n); if (dot(N, V) < 0.0) N = -N; float nl = dot(N, iv_sun_dir); vec3 c = v_c * (iv_irr_sh(v_shr, v_shg, v_shb, N) + iv_sun_col * (max(nl, 0.0) + max(-nl, 0.0) * 0.5) * v_shs); ALBEDO = iv_out(iv_fogged(c, v_wp, V, d)); }
