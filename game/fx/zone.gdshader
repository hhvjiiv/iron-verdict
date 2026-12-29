shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
uniform vec3 col = vec3(1.0); uniform float busy = 0.0; varying float v_d;
void vertex() { v_d = length(CAMERA_POSITION_WORLD - (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz); }
void fragment() { float y = 1.0 - UV.y; float a = pow(1.0 - UV.y, 2.6) * 0.42 + smoothstep(0.05, 0.0, UV.y) * 1.1; float s = step(0.5, fract(UV.x * 0.9 + UV.y * 0.55 - TIME * (0.25 + busy))); a *= 0.55 + 0.45 * s; ALBEDO = col * col * a * (0.75 + 0.25 * sin(TIME * (3.0 + 6.0 * busy))) * smoothstep(0.4, 2.5, v_d) * smoothstep(90.0, 30.0, v_d); ALBEDO = iv_add(ALBEDO); }
