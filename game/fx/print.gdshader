shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
// Boot print seen by operators with the Tracker perk. colour alpha carries its age
varying float v_a;
void vertex() { v_a = COLOR.a; if (v_a <= 0.004) POSITION = vec4(2.0, 2.0, 2.0, 1.0); else POSITION = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)); }
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float sole = 1.0 - smoothstep(0.80, 1.0, length((p - vec2(0.0, -0.34)) * vec2(1.35, 1.65))); float heel = 1.0 - smoothstep(0.80, 1.0, length((p - vec2(0.0, 0.66)) * vec2(1.60, 3.1)));
	float tread = 0.45 + 0.55 * step(0.42, fract(p.y * 5.5)); ALBEDO = vec3(1.0, 0.24, 0.10) * max(sole, heel) * tread * v_a; ALBEDO = iv_add(ALBEDO);
}
