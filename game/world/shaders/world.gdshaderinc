// Static world surface. Variants: LM (lightmap), GND (two blended layers), VB (vertex lighting), PROP
uniform sampler2DArray tex_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray tex_n : filter_linear_mipmap, repeat_enable;
#ifdef LM
uniform sampler2D lm_a : filter_linear, repeat_disable;
uniform sampler2D lm_b : filter_linear, repeat_disable;
#endif
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float detail_normal = 1.0;
varying flat vec4 v_lay; varying vec3 v_wp; varying vec3 v_n; varying vec4 v_t;
#ifndef LM
varying vec4 v_irr; varying vec3 v_dir;
#endif
void vertex() {
	v_lay = CUSTOM0 * 255.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_n = MODEL_NORMAL_MATRIX * NORMAL; v_t = vec4(mat3(MODEL_MATRIX) * TANGENT, dot(cross(NORMAL, TANGENT), BINORMAL) < 0.0 ? -1.0 : 1.0);
#ifndef LM
	v_irr = CUSTOM1; v_dir = CUSTOM2.xyz * 2.0 - 1.0;
#endif
}
void fragment() {
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist;
	float la = floor(v_lay.x + 0.5);
	vec4 a = texture(tex_a, vec3(UV, la)); vec4 n = texture(tex_n, vec3(UV, la));
	vec3 an = abs(v_n); vec4 mac = texture(noise, (an.y > 0.6 ? v_wp.xz : (an.x > an.z ? v_wp.zy : v_wp.xy)) * 0.047 + 0.31);
#ifdef LM
	float wet = v_lay.z * 0.0039216;
#else
	float wet = v_lay.y * 0.0039216; // vertex lit surfaces have no second layer
#endif
#ifdef GND
	float lb = floor(v_lay.y + 0.5);
	vec4 a2 = texture(tex_a, vec3(UV * 0.83 + 0.37, lb)); vec4 n2 = texture(tex_n, vec3(UV * 0.83 + 0.37, lb));
	float w = smoothstep(0.32, 0.68, COLOR.a + (mac.g - 0.5) * 0.55 + (a.a - a2.a) * 0.25);
	a = mix(a, a2, w); n = mix(n, n2, w);
#endif
	vec3 base = a.rgb * COLOR.rgb * 2.0 * (0.80 + 0.40 * mac.r);
	float rough = clamp(n.b + (mac.b - 0.5) * 0.12, 0.05, 1.0), metal = n.a;
	rough = mix(rough, 0.16, wet); base *= 1.0 - 0.45 * wet;
	vec3 Nv = normalize(v_n); vec3 T = normalize(v_t.xyz); vec3 B = cross(Nv, T) * v_t.w;
	vec2 nx = (n.xy * 2.0 - 1.0) * detail_normal * (1.0 - 0.7 * wet) * 1.15; vec3 N = normalize(T * nx.x + B * nx.y + Nv * sqrt(max(0.05, 1.0 - dot(nx, nx))));
#ifdef LM
	vec4 l0 = texture(lm_a, UV2); vec4 l1 = texture(lm_b, UV2); vec3 irr = l0.rgb * l0.rgb * LM_MAX; vec3 dir = l1.xyz * 2.0 - 1.0; float sv = l1.a;
#else
	vec3 irr = v_irr.rgb * v_irr.rgb * LM_MAX; vec3 dir = v_dir; float sv = v_irr.a;
#endif
	irr *= clamp((0.30 + dot(N, dir)) / (0.30 + max(dot(Nv, dir), 0.05)), 0.25, 1.9);
	float ndl = max(dot(Nv, iv_sun_dir), 0.0); vec2 sh = iv_shadow(v_wp + Nv * 0.02, ndl);
	sv = iv_sh_par.x > 1.5 ? mix(sv, sh.x, sh.y) : min(sv, mix(1.0, sh.x, sh.y));
	vec3 c = iv_shade(v_wp, N, V, base, rough, metal, irr, sv, 1.0);
	ALBEDO = iv_out(iv_fogged(c, v_wp, V, dist));
}
