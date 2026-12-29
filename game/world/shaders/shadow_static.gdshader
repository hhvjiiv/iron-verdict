shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
varying float v_d;
void vertex() { v_d = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z; }
void fragment() { float z = clamp(v_d / 120.0, 0.0, 0.9999); ALBEDO = vec3(floor(z * 255.0) / 255.0, fract(z * 255.0), 0.0); }
