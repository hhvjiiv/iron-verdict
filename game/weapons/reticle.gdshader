shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
// Collimated reticle: stays on the bore line whatever the eye position. kind 0 dot, 1 holographic ring, 2 prism chevron
uniform int kind = 0;
uniform vec3 tint = vec3(1.0, 0.08, 0.04);
uniform float ads = 0.0;
global uniform float iv_vm_fov;
varying vec3 v_f; varying vec3 v_p;
void vertex() {
	v_f = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, -1.0, 0.0)).xyz); v_p = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 cp = PROJECTION_MATRIX * vec4(v_p, 1.0); cp.xy *= iv_vm_fov; cp.z = mix(cp.z, cp.w, 0.94); POSITION = cp;
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0; float r = length(q); if (r > 1.0) discard;
	vec3 d = normalize(v_p); vec2 o = (d.xy / -d.z - v_f.xy / -v_f.z) * 1000.0; float m = length(o); float aa = 0.9; float a = 0.0;
	if (kind == 0) a = smoothstep(2.4 + aa, 2.4 - aa, m) + 0.35 * smoothstep(9.0, 0.0, m);
	else if (kind == 1) { a = smoothstep(1.5 + aa, 1.5 - aa, m) + smoothstep(1.4 + aa, 1.4 - aa, abs(m - 21.0)); a += smoothstep(1.2 + aa, 1.2 - aa, min(abs(o.x), abs(o.y))) * step(19.0, m) * step(m, 27.0); a += 0.2 * smoothstep(8.0, 0.0, abs(m - 21.0)); }
	else { float c = abs(o.y + abs(o.x) * 1.25) - 1.5; a = smoothstep(aa, -aa, c) * step(abs(o.x), 7.0); a += smoothstep(1.0 + aa, 1.0 - aa, abs(o.x)) * step(o.y, -13.0) * step(-34.0, o.y) * 0.8; a += smoothstep(1.0 + aa, 1.0 - aa, abs(o.y + 20.0)) * step(abs(o.x), 6.0) * 0.8; }
	float glass = 0.05 + 0.18 * smoothstep(0.72, 1.0, r); vec3 gc = kind == 2 ? vec3(0.02, 0.03, 0.04) : vec3(0.10, 0.16, 0.22);
	if (kind == 2) { glass = 0.02 + 0.95 * smoothstep(0.80, 0.99, r); gc = vec3(0.004, 0.005, 0.006); } // scope shadow at the rim
	a = clamp(a, 0.0, 1.0); ALBEDO = iv_disp(mix(gc, tint, a)); ALPHA = clamp(max(a, glass), 0.0, 1.0);
}
