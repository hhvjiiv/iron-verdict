// Shared lighting for every Iron Verdict surface: baked GI + sun with a compact dynamic shadow map,
// probe volumes, roughness-mipped reflection panoramas, three dynamic lights and height fog.
#include "res://world/shaders/display.gdshaderinc"
global uniform vec3 iv_sun_dir;
global uniform vec3 iv_sun_col;
global uniform vec4 iv_fog;    // rgb, density
global uniform vec4 iv_fog2;   // sun scatter rgb, height falloff
global uniform mat4 iv_sh_mat;
global uniform vec4 iv_sh_par; // x mode (0 off, 1 dynamic only, 2 full), y texel, z bias, w fade
global uniform sampler2D iv_shadow_tex : filter_nearest, repeat_disable;
global uniform sampler2DArray iv_pano : filter_linear_mipmap, repeat_disable;
global uniform vec4 iv_pano_i;  // layer a, layer b, blend, intensity
global uniform vec4 iv_l0p; global uniform vec3 iv_l0c;
global uniform vec4 iv_l1p; global uniform vec3 iv_l1c;
global uniform vec4 iv_l2p; global uniform vec3 iv_l2c;
global uniform vec4 iv_grade; // exposure, saturation, contrast, shadow gamma (below 1 opens dark interiors)
global uniform vec3 iv_tint;  // split toning: colour of the bright parts ...
global uniform vec4 iv_shade_tint; // ... and of the dark ones, w: haze that lifts the blacks
global uniform vec4 iv_q; // what the graphics level allows. x: fine surface grain, y: relief that shifts with the eye
const float LM_MAX = 4.0;

float iv_sh_tap(vec2 uv) { vec4 t = textureLod(iv_shadow_tex, uv, 0.0); return t.r + t.g / 255.0; }

// returns x: visibility, y: coverage of the shadow map at P
vec2 iv_shadow(vec3 P, float ndl) {
	if (iv_sh_par.x < 0.5) return vec2(1.0, 0.0);
	vec3 q = (iv_sh_mat * vec4(P, 1.0)).xyz;
	vec2 e = abs(q.xy - 0.5) * 2.0;
	float m = max(e.x, e.y);
	if (m > 0.98 || q.z < 0.0 || q.z > 1.0) return vec2(1.0, 0.0);
	float d = q.z - iv_sh_par.z * (1.0 + 2.0 * (1.0 - ndl));
	float tx = iv_sh_par.y;
	vec2 st = q.xy / tx - 0.5; vec2 f = fract(st); vec2 b = (floor(st) + 0.5) * tx;
	float s00 = step(d, iv_sh_tap(b)), s10 = step(d, iv_sh_tap(b + vec2(tx, 0.0)));
	float s01 = step(d, iv_sh_tap(b + vec2(0.0, tx))), s11 = step(d, iv_sh_tap(b + vec2(tx, tx)));
	float v = mix(mix(s00, s10, f.x), mix(s01, s11, f.x), f.y);
	return vec2(v, smoothstep(0.98, 0.86, m));
}

vec3 iv_pano_s(vec3 d, float rough) {
	vec2 uv = vec2(atan(d.x, -d.z) * 0.15915494 + 0.5, acos(clamp(d.y, -1.0, 1.0)) * 0.31830989);
	float l = rough * 6.0;
	vec3 a = textureLod(iv_pano, vec3(uv, iv_pano_i.x), l).rgb;
	if (iv_pano_i.z > 0.01) a = mix(a, textureLod(iv_pano, vec3(uv, iv_pano_i.y), l).rgb, iv_pano_i.z);
	return a * iv_pano_i.w;
}

vec3 iv_env_brdf(vec3 f0, float rough, float nv) {
	vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
	float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
	vec2 ab = vec2(-1.04, 1.04) * a + r.zw;
	return f0 * ab.x + ab.y;
}

float iv_ggx(vec3 N, vec3 V, vec3 L, float rough) {
	vec3 H = normalize(V + L); float a = max(rough * rough, 0.012); float a2 = a * a;
	float nh = max(dot(N, H), 0.0), lh = max(dot(L, H), 0.1); float d = nh * nh * (a2 - 1.0) + 1.0;
	return min(a2 / (d * d * lh * lh * (rough * 4.0 + 2.0)) * 0.318, 24.0);
}

void iv_point(vec4 p, vec3 c, vec3 P, vec3 N, vec3 V, float rough, inout vec3 dif, inout vec3 spc) {
	vec3 d = p.xyz - P; float r2 = dot(d, d); float k = max(0.0, 1.0 - r2 * p.w); if (k <= 0.0) return;
	vec3 L = d * inversesqrt(max(r2, 0.0001)); float nl = max(dot(N, L) * 0.85 + 0.15, 0.0) * k * k / (r2 * 0.35 + 0.4);
	dif += c * nl; spc += c * nl * iv_ggx(N, V, L, rough);
}

vec3 iv_shade(vec3 P, vec3 N, vec3 V, vec3 base, float rough, float metal, vec3 irr, float sun_vis, float ao) {
	float nl = max(dot(N, iv_sun_dir), 0.0), nv = max(dot(N, V), 0.001);
	irr = mix(vec3(dot(irr, vec3(0.30, 0.50, 0.20))), irr, 0.72) * 1.32; // softer bounce colour, readable shade
	vec3 sun = iv_sun_col * (nl * sun_vis);
	vec3 dif = irr * ao + sun; vec3 spc = vec3(0.0);
	vec3 f0 = mix(vec3(0.04), base, metal);
	if (nl * sun_vis > 0.001) spc += sun * iv_ggx(N, V, iv_sun_dir, rough);
	if (iv_l0p.w > 0.0) iv_point(iv_l0p, iv_l0c, P, N, V, rough, dif, spc);
	if (iv_l1p.w > 0.0) iv_point(iv_l1p, iv_l1c, P, N, V, rough, dif, spc);
	if (iv_l2p.w > 0.0) iv_point(iv_l2p, iv_l2c, P, N, V, rough, dif, spc);
	vec3 R = reflect(-V, N); vec3 env = iv_pano_s(R, rough);
	// tie reflections to local light so interiors do not mirror a bright sky
	float occ = clamp(dot(irr, vec3(0.45, 0.55, 0.3)) * 1.6 + 0.05 + 0.35 * sun_vis, 0.0, 1.0);
	vec3 c = base * (1.0 - metal) * dif + env * iv_env_brdf(f0, rough, nv) * occ * ao + spc * f0 * 1.0;
	return c;
}

// constant on-screen fill for weapons and soldiers so silhouettes read in any light. L in world space
vec3 iv_fill(vec3 base, vec3 N, vec3 V, vec3 L, float rough, float k) {
	float w = dot(N, L) * 0.5 + 0.5; float s = pow(max(dot(N, normalize(V + L)), 0.0), mix(90.0, 8.0, rough)) * mix(0.35, 0.03, rough);
	return (base * w * w + s) * (k / iv_grade.x);
}

vec3 iv_fogged(vec3 c, vec3 P, vec3 V, float dist) {
	float h = exp(-max(P.y, 0.0) * iv_fog2.w);
	float f = 1.0 - exp(-dist * iv_fog.w * h);
	float s = pow(max(dot(-V, iv_sun_dir), 0.0), 8.0);
	return mix(c, iv_fog.rgb + iv_fog2.rgb * s, f);
}

// filmic curve applied per material: identical output on the Vulkan and GLES renderers and no HDR target needed
vec3 iv_out(vec3 c) {
	vec3 x = max(c * iv_grade.x * 2.5, vec3(0.0));
	x = min(x * (1.0 + x * 0.032) / (1.0 + x * 0.94), vec3(1.0)); // extended Reinhard, linear toe keeps shade detail
	float l = dot(x, vec3(0.2126, 0.7152, 0.0722)); x = mix(vec3(l), x, iv_grade.y);
	x = mix(x, x * x * (3.0 - 2.0 * x), iv_grade.z);
	x = clamp(x * mix(iv_shade_tint.rgb, iv_tint, l * (2.0 - l)) + iv_shade_tint.rgb * (iv_shade_tint.w * (1.0 - l)), 0.0, 1.0);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return pow(x, vec3(iv_grade.w));
#else
	return pow(x, vec3(iv_grade.w * 2.2)); // display.gdshaderinc: cancels the sRGB curve applied later
#endif
}
