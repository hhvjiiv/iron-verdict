shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
// mask: R edge wear, G occlusion, B/A bevel normal. COLOR.r: palette id
uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray camos : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 pal[16];   // rgb (linear), roughness
uniform vec4 par[16];   // metal, detail layer, detail scale (1/m), camo amount
uniform float camo = -1.0;
uniform float camo_scale = 9.0;
uniform float wear : hint_range(0.0, 1.5) = 0.75;
uniform float vm = 0.0;      // 1: first person model, own field of view and depth slice
uniform float glow = 0.0;
uniform vec4 peep = vec4(0.0); // looking through a magnifier: disc centre (tangent), radius (tangent), depth of the eyepiece
uniform float fill = 0.12;
global uniform float iv_vm_fov;
varying vec3 v_wp; varying vec3 v_n; varying vec4 v_t; varying vec3 v_o; varying vec3 v_on; varying flat float v_id; varying vec3 v_vp;
void vertex() {
	v_id = COLOR.r * 255.0; v_o = VERTEX; v_on = NORMAL;
	v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; mat3 m = mat3(MODEL_MATRIX); v_n = m * NORMAL; v_t = vec4(m * TANGENT, dot(cross(NORMAL, TANGENT), BINORMAL) < 0.0 ? -1.0 : 1.0);
	vec3 vp = vm > 0.5 ? CAMERA_POSITION_WORLD : v_wp; IV_VOL(vp)
	v_vp = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz; vec4 cp = PROJECTION_MATRIX * vec4(v_vp, 1.0);
	if (vm > 0.5) { cp.xy *= iv_vm_fov; cp.z = mix(cp.z, cp.w, 0.94); }
	POSITION = cp;
}
void fragment() {
	if (peep.z > 0.0 && -v_vp.z > peep.w && length(v_vp.xy / -v_vp.z - peep.xy) < peep.z) discard;
	int id = int(v_id + 0.5); vec4 p = pal[id]; vec4 q = par[id]; vec4 mk = texture(mask, UV);
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist;
	vec3 an = abs(v_on); vec2 duv = an.x > an.y && an.x > an.z ? v_o.zy : (an.y > an.z ? v_o.zx : v_o.xy);
	vec4 d = texture(detail, vec3(duv * q.z, q.y)); vec4 sc = texture(detail, vec3(duv * 6.5 + 0.3, 2.0));
	vec3 Nv = normalize(v_n); vec3 T = normalize(v_t.xyz); vec3 B = cross(Nv, T) * v_t.w;
	vec2 nx = (mk.ba * 2.0 - 1.0); vec2 dn = (d.rg * 2.0 - 1.0) * 0.75; nx.y = -nx.y;
	vec3 N = normalize(T * (nx.x + dn.x) + B * (-nx.y + dn.y) + Nv * sqrt(max(0.1, 1.0 - dot(nx, nx))));
	vec3 base = p.rgb * (0.62 + 0.76 * d.a); float rough = clamp(p.a + (d.b - 0.5) * 0.34, 0.06, 1.0); float metal = q.x;
	if (camo > -0.5 && q.w > 0.01) {
		vec4 c = texture(camos, vec3(v_o.zy * camo_scale + v_o.x * 2.0, camo)); base = mix(base, c.rgb * (0.75 + 0.5 * d.a), q.w); metal = mix(metal, c.a, q.w); rough = mix(rough, mix(0.46, 0.24, c.a) + (d.b - 0.5) * 0.25, q.w);
		base += c.rgb * glow * step(0.6, c.r) * q.w;
	}
	float ed = mk.r * 1.25 + (sc.a - 0.42) * 0.55 + (d.a - 0.5) * 0.25; float w = smoothstep(0.46, 0.86, ed) * wear * step(v_id, 5.5 + 10.0 * step(14.5, v_id));
	base = mix(base, vec3(0.33, 0.32, 0.31), w * 0.72); rough = mix(rough, 0.36, w * 0.6); metal = mix(metal, 0.85, w * 0.8);
	float ao = mk.g; rough = min(1.0, rough + (1.0 - ao) * 0.18); base *= mix(0.55, 1.0, ao);
	vec3 irr = iv_irr_sh(v_shr, v_shg, v_shb, N) * mix(0.35, 1.0, ao); vec2 sh = iv_shadow(vm > 0.5 ? CAMERA_POSITION_WORLD - vec3(0.0, 0.12, 0.0) : v_wp, 0.6); float sv = iv_sh_par.x > 1.5 ? mix(v_shs, sh.x, sh.y) : min(v_shs, mix(1.0, sh.x, sh.y));
	vec3 c = iv_shade(v_wp, N, V, base, rough, metal, irr, sv * mix(0.5, 1.0, ao), ao);
	c += iv_fill(base + (vm > 0.5 ? 0.020 : 0.0), N, V, vm > 0.5 ? normalize(INV_VIEW_MATRIX[1].xyz * 0.75 - INV_VIEW_MATRIX[0].xyz * 0.45 + INV_VIEW_MATRIX[2].xyz * 0.55) : vec3(0.0, 1.0, 0.0), rough, vm > 0.5 ? 0.62 : fill) * ao;
	if (vm > 0.5) { float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * max(dot(N, INV_VIEW_MATRIX[0].xyz) * 0.6 + 0.4, 0.0); c += vec3(0.055, 0.058, 0.064) * rim * ao / iv_grade.x; } // thin cool edge separates the gun from dark rooms
	if (id == 14) c += vec3(0.05, 1.6, 0.35);
	if (id == 11) c += vec3(0.10, 0.03, 0.16) * pow(1.0 - max(dot(N, V), 0.0), 1.5) * (0.4 + dot(irr, vec3(0.4)));
	ALBEDO = iv_out(vm > 0.5 ? c : iv_fogged(c, v_wp, V, dist));
}
