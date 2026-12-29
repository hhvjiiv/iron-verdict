shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
uniform vec3 col = vec3(0.8);
varying vec3 v_wp; varying vec3 v_n;
void vertex() { float k = VERTEX.x + 0.75; float w = k * 0.16; float ph = k * 4.2 - TIME * 5.5 + VERTEX.y * 0.9; VERTEX.z += sin(ph) * w; VERTEX.y -= k * k * 0.07 + cos(ph) * w * 0.18; NORMAL = normalize(vec3(-cos(ph) * 4.2 * w, 0.0, 1.0)); v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; v_n = mat3(MODEL_MATRIX) * NORMAL; IV_VOL(v_wp) }
void fragment() { float d = length(CAMERA_POSITION_WORLD - v_wp); vec3 V = (CAMERA_POSITION_WORLD - v_wp) / d; vec3 N = normalize(v_n); if (dot(N, V) < 0.0) N = -N; float nl = dot(N, iv_sun_dir); vec2 q = abs(UV - 0.5); float bar = step(abs(q.x * 0.9 + (0.5 - UV.y) * 0.35 - 0.12), 0.045) * step(q.y, 0.34); vec3 b = mix(col * col * 0.75, vec3(0.85), bar * 0.9); vec3 c = b * (iv_irr_sh(v_shr, v_shg, v_shb, N) + iv_sun_col * (max(nl, 0.0) + max(-nl, 0.0) * 0.45) * v_shs) + b * 0.10 / iv_grade.x; ALBEDO = iv_out(iv_fogged(c, v_wp, V, d)); }
