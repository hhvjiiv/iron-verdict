shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, fog_disabled, shadows_disabled, cull_disabled;
#include "res://world/shaders/display.gdshaderinc"
uniform vec4 col = vec4(1.0);
void fragment() { float r = length(UV - 0.5) * 2.0; float a = smoothstep(0.78, 0.86, r) * smoothstep(1.0, 0.92, r) + 0.30 * smoothstep(1.0, 0.0, r) * (0.7 + 0.3 * sin(TIME * 3.0)); ALBEDO = iv_add(col.rgb * a); }
