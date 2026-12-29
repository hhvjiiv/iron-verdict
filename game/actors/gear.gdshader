shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
// Soldiers and first person arms. mask: R edge, G occlusion, B/A normal. COLOR.r palette id, UV2 rest pose camo coordinates
uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray camos : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 pal[16];
uniform vec4 par[16];
uniform float camo = -1.0;
uniform float camo_scale = 1.7;
uniform vec3 team = vec3(0.1, 0.4, 1.0);
uniform float vm = 0.0;
uniform float fade = 1.0;
uniform float hurt = 0.0;
uniform vec4 peep = vec4(0.0); // see weapon.gdshader
uniform float fill = 0.22;
global uniform float iv_vm_fov;
varying vec3 v_wp; varying vec3 v_n; varying vec4 v_t; varying flat float v_id; varying vec3 v_vp;
void vertex() {
	v_id = COLOR.r * 255.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; mat3 m = mat3(MODEL_MATRIX); v_n = m * NORMAL; v_t = vec4(m * TANGENT, dot(cross(NORMAL, TANGENT), BINORMAL) < 0.0 ? -1.0 : 1.0);
	vec3 vp = vm > 0.5 ? CAMERA_POSITION_WORLD : v_wp; IV_VOL(vp)
	v_vp = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz; vec4 cp = PROJECTION_MATRIX * vec4(v_vp, 1.0);
	if (vm > 0.5) { cp.xy *= iv_vm_fov; cp.z = mix(cp.z, cp.w, 0.94); }
	POSITION = cp;
}
void fragment() {
	if (peep.z > 0.0 && -v_vp.z > peep.w && length(v_vp.xy / -v_vp.z - peep.xy) < peep.z) discard;
	int id = int(v_id + 0.5); vec4 p = pal[id]; vec4 q = par[id]; vec4 mk = texture(mask, UV);
	if (fade < 0.99 && fract(52.98 * fract(dot(FRAGCOORD.xy, vec2(0.0671, 0.00584)))) > fade) discard;
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist;
	vec4 d = texture(detail, vec3(UV2 * q.z, q.y));
	vec3 Nv = normalize(v_n); vec3 T = normalize(v_t.xyz); vec3 B = cross(Nv, T) * v_t.w;
	vec2 nx = (mk.ba * 2.0 - 1.0) + (d.rg * 2.0 - 1.0) * 0.42; vec3 N = normalize(T * nx.x + B * nx.y + Nv * sqrt(max(0.12, 1.0 - dot(nx, nx))));
	vec3 base = p.rgb * (0.60 + 0.80 * d.a); float rough = clamp(p.a + (d.b - 0.5) * 0.3, 0.06, 1.0); float metal = q.x;
	if (camo > -0.5 && q.w > 0.01) { vec4 c = texture(camos, vec3(UV2 * camo_scale, camo)); base = mix(base, c.rgb * (0.70 + 0.6 * d.a), q.w); }
	float ed = smoothstep(0.35, 0.9, mk.r + (d.a - 0.5) * 0.4); base = mix(base, base * 1.55 + 0.025, ed * 0.55 * step(v_id, 7.5)); rough = mix(rough, rough * 0.85, ed);
	float ao = mk.g; base *= mix(0.6, 1.0, ao);
	vec3 irr = iv_irr_sh(v_shr, v_shg, v_shb, N) * mix(0.35, 1.15, ao); vec2 sh = iv_shadow(vm > 0.5 ? CAMERA_POSITION_WORLD - vec3(0.0, 0.12, 0.0) : v_wp + Nv * 0.03, 0.5); float sv = iv_sh_par.x > 1.5 ? mix(v_shs, sh.x, sh.y) : min(v_shs, mix(1.0, sh.x, sh.y));
	vec3 c = iv_shade(v_wp, N, V, base, rough, metal, irr, sv * mix(0.45, 1.0, ao), ao);
	c += iv_fill(base, N, V, vm > 0.5 ? normalize(INV_VIEW_MATRIX[1].xyz * 0.75 - INV_VIEW_MATRIX[0].xyz * 0.45 + INV_VIEW_MATRIX[2].xyz * 0.55) : normalize(vec3(0.0, 0.8, 0.0) + V * 0.6), rough, vm > 0.5 ? 0.42 : fill) * ao;
	float nv = max(dot(N, V), 0.0);
	if (id == 8) { float w = max(dot(N, iv_sun_dir) * 0.6 + 0.4, 0.0) * sv; c += base * iv_sun_col * w * vec3(0.20, 0.05, 0.03); }
	if (id == 9) c += vec3(0.10, 0.06, 0.02) * pow(1.0 - nv, 2.0);
	if (id == 14) c += team * 2.5;
	if (vm < 0.5) c += base * pow(1.0 - nv, 3.0) * (irr * 1.6 + 0.10); // rim light keeps silhouettes readable
	c = mix(c, vec3(0.9, 0.05, 0.02), hurt * 0.35);
	ALBEDO = iv_out(vm > 0.5 ? c : iv_fogged(c, v_wp, V, dist));
}
