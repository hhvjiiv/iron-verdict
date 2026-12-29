shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
// instance data: rows = start, end, (birth, speed, width)
uniform float now = 0.0;
varying float v_e; varying float v_s;
void vertex() {
	vec3 a = vec3(MODEL_MATRIX[0].x, MODEL_MATRIX[1].x, MODEL_MATRIX[2].x); vec3 b = vec3(MODEL_MATRIX[0].y, MODEL_MATRIX[1].y, MODEL_MATRIX[2].y); vec3 p = vec3(MODEL_MATRIX[0].z, MODEL_MATRIX[1].z, MODEL_MATRIX[2].z); float L = length(b - a); vec3 d = (b - a) / max(L, 0.01); float t = (now - p.x) * p.y; float len = min(9.0, L); float h1 = clamp(t, 0.0, L); float h0 = clamp(t - len, 0.0, L);
	if (h1 - h0 < 0.01 || now < p.x) { POSITION = vec4(2.0, 2.0, 2.0, 1.0); }
	else { vec3 m = a + d * mix(h0, h1, UV.y); vec3 s = normalize(cross(d, CAMERA_POSITION_WORLD - m)); float w = p.z * (0.5 + 0.012 * length(CAMERA_POSITION_WORLD - m) * 2.0); POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(m + s * (UV.x - 0.5) * 2.0 * w, 1.0)); }
	v_e = UV.x; v_s = UV.y;
}
void fragment() { float e = 1.0 - abs(v_e - 0.5) * 2.0; ALBEDO = vec3(1.0, 0.72, 0.36) * (e * e) * v_s * v_s * 1.15; ALBEDO = iv_add(ALBEDO); }
