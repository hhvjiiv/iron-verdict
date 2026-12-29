shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
varying float a;
void vertex() { vec3 o = MODEL_MATRIX[3].xyz; float s = float(INSTANCE_ID); o += vec3(mod(TIME * 0.10 + s * 0.37, 6.0) - 3.0, sin(TIME * 0.23 + s) * 0.35, cos(TIME * 0.19 + s * 1.7) * 0.4); vec3 w = o + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * (0.6 + fract(s * 0.618)); POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w, 1.0)); a = (0.4 + 0.6 * sin(TIME * 0.9 + s * 2.0)) * smoothstep(0.4, 1.6, length(CAMERA_POSITION_WORLD - w)); }
void fragment() { float r = length(UV - 0.5) * 2.0; ALBEDO = vec3(1.0, 0.82, 0.58) * smoothstep(1.0, 0.0, r) * max(a, 0.0) * 0.55; ALBEDO = iv_add(ALBEDO); }
