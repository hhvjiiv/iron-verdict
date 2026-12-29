shader_type canvas_item;
// full screen feedback: vignette, low health, flash, scope tube and speed lines without reading the screen back
uniform float hurt = 0.0; uniform float low = 0.0; uniform float flash = 0.0; uniform float scope = 0.0; uniform float vign = 0.32; uniform float aspect = 2.2; uniform float heal = 0.0; uniform float now = 0.0; uniform int style = 0; uniform vec3 zone = vec3(0.0);
float n2(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 45758.5453); }
void fragment() {
	vec2 q = (UV - 0.5) * vec2(aspect, 1.0); float r = length((UV - 0.5) * vec2(1.25, 1.15)); vec3 c = vec3(0.0); float a = smoothstep(0.42, 0.98, r) * vign;
	float e = smoothstep(0.30, 0.80, r); float pulse = 0.82 + 0.18 * sin(now * 6.6); float red = clamp(max(hurt, low * pulse) * e * 1.25, 0.0, 0.92); c = mix(c, vec3(0.42, 0.015, 0.01), clamp(red * 1.4, 0.0, 1.0)); a = max(a, red);
	a = max(a, heal * e * 0.5); c = mix(c, vec3(0.55, 0.9, 0.35), heal * e * 0.6); a = max(a, zone.b * e * 0.6); c = mix(c, vec3(0.15, 0.35, 0.95), zone.b * e * 0.8);
	if (scope > 0.001) {
		float R = 0.455; float d = length(q); float edge = smoothstep(R - 0.004, R + 0.004, d); float shade = smoothstep(R * 0.80, R, d) * 0.62; float t = 0.0; float px = 0.0011; float th = d > 0.20 ? 0.0032 : px;
		t = max(t, step(abs(q.x), th) * step(d, R)); t = max(t, step(abs(q.y), th) * step(d, R)); vec2 m = abs(fract(q / 0.035 + 0.5) - 0.5) * 0.035; if (d < 0.20) { t = max(t, step(m.x, px) * step(abs(q.y), 0.006)); t = max(t, step(m.y, px) * step(abs(q.x), 0.006)); }
		float dotc = smoothstep(0.0032, 0.0016, d); float k = max(max(edge, shade), t * 0.92); vec3 sc = mix(vec3(0.0), vec3(1.0, 0.1, 0.05), dotc * (1.0 - edge)); c = mix(c, sc, scope); a = mix(a, max(k, dotc), scope); a = max(a, (1.0 - scope) * scope * 1.6 * edge);
	}
	a = mix(a, 1.0, flash); c = mix(c, vec3(1.0, 1.0, 0.97), clamp(flash * 1.6, 0.0, 1.0)); COLOR = vec4(c, a);
}
