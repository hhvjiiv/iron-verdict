shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
uniform vec4 col = vec4(0.2, 0.2, 0.2, 1.0); uniform float mark = 0.0;
varying vec3 v_wp; varying vec3 v_n; varying vec3 v_o; varying vec3 v_on;
void vertex() { v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = normalize(mat3(MODEL_MATRIX) * NORMAL); v_o = VERTEX; v_on = NORMAL; IV_VOL(v_wp) }
void fragment() { float d = length(CAMERA_POSITION_WORLD - v_wp); vec3 V = (CAMERA_POSITION_WORLD - v_wp) / d; vec3 N = normalize(v_n); vec3 c = col.rgb; vec3 s = abs(fract(v_o * 9.0) - 0.5); float seam = step(0.46, max(s.x * (1.0 - abs(v_on.x)), s.z * (1.0 - abs(v_on.z)))); c *= 1.0 - 0.35 * seam; if (mark > 0.5 && v_on.y > 0.5) { vec2 q = abs(v_o.xz); if (max(q.x, q.y) < 0.075 && min(q.x, q.y) < 0.022) c = vec3(0.85); } ALBEDO = iv_out(iv_fogged(iv_shade(v_wp, N, V, c, 0.55, 0.0, iv_irr_sh(v_shr, v_shg, v_shb, N), v_shs, 1.0), v_wp, V, d)); }
