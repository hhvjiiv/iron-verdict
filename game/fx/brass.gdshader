shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
varying vec3 v_wp; varying vec3 v_n;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = normalize(mat3(MODEL_MATRIX) * NORMAL); IV_VOL(v_wp) }
void fragment() { vec3 V = normalize(CAMERA_POSITION_WORLD - v_wp); vec3 N = normalize(v_n); ALBEDO = iv_out(iv_shade(v_wp, N, V, vec3(0.78, 0.52, 0.2), 0.3, 1.0, iv_irr_sh(v_shr, v_shg, v_shb, N), v_shs, 1.0)); }
