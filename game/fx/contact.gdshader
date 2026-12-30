shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;
// Soft dark patch where a body meets the ground (fx/contact.gd). colour alpha carries its strength
varying float v_a;
void vertex() {
	vec4 p = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); p.xyz *= 1.0 - 0.012 / max(0.1, length(p.xyz)); // a touch toward the eye, so uneven floors do not swallow it
	v_a = COLOR.a; POSITION = PROJECTION_MATRIX * p;
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float k = max(0.0, 1.0 - dot(p, p)); float a = v_a * k * sqrt(k); ALBEDO = vec3(0.0);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALPHA = a;
#else
	ALPHA = 1.0 - pow(1.0 - a, 2.2); // blended in linear light there
#endif
}
