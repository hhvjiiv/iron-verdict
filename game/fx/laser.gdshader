shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
// Aiming laser. rows = start, end, (width, kind, strength); kind 0 beam, 1 dot where it lands
varying float v_k; varying float v_i;
void vertex() {
	vec3 a = vec3(MODEL_MATRIX[0].x, MODEL_MATRIX[1].x, MODEL_MATRIX[2].x); vec3 b = vec3(MODEL_MATRIX[0].y, MODEL_MATRIX[1].y, MODEL_MATRIX[2].y); vec3 p = vec3(MODEL_MATRIX[0].z, MODEL_MATRIX[1].z, MODEL_MATRIX[2].z);
	if (p.z <= 0.004) POSITION = vec4(2.0, 2.0, 2.0, 1.0);
	else if (p.y < 0.5) { vec3 d = normalize(b - a + vec3(1e-4)); vec3 m = mix(a, b, UV.y); vec3 s = normalize(cross(d, CAMERA_POSITION_WORLD - m)); float w = p.x * (0.8 + 0.34 * length(CAMERA_POSITION_WORLD - m)); POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(m + s * (UV.x - 0.5) * 2.0 * w, 1.0)); }
	else { vec4 c = VIEW_MATRIX * vec4(b, 1.0); float r = p.x * (0.6 + 0.30 * -c.z); POSITION = PROJECTION_MATRIX * vec4(c.xy + (UV - 0.5) * 2.0 * r, c.z + r * 0.6, 1.0); }
	v_k = p.y; v_i = p.z;
}
void fragment() {
	float e = 1.0 - abs(UV.x - 0.5) * 2.0; float r = length(UV - 0.5) * 2.0;
	float a = v_k < 0.5 ? e * e * mix(0.75, 0.16, UV.y) : smoothstep(0.34, 0.16, r) + 0.60 * pow(max(0.0, 1.0 - r), 2.2);
	ALBEDO = mix(vec3(1.0, 0.05, 0.03), vec3(1.0, 0.62, 0.55), v_k < 0.5 ? 0.0 : smoothstep(0.26, 0.0, r)) * a * v_i; ALBEDO = iv_add(ALBEDO);
}
