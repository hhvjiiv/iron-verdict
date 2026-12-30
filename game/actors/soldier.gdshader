shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#include "res://world/shaders/volume.gdshaderinc"
// Soldiers of the operators and their arms in first person. skin: painted colour. mask: R gloss, G openness, B/A normal. COLOR.r material id, UV2 rest pose coordinates for the weave
uniform sampler2D skin : filter_linear_mipmap_anisotropic, repeat_disable; // raw like every colour texture, see display.gdshaderinc: with source_color the Vulkan renderer darkens it, the browser does not
uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray detail : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 par[16]; // weave layer, weave size, weave strength, roughness
uniform vec3 team = vec3(0.1, 0.4, 1.0);
uniform float fade = 1.0;
uniform float hurt = 0.0;
uniform vec4 peep = vec4(0.0); // see weapon.gdshader
uniform float fill = 0.22;
uniform float vm = 0.0;
global uniform float iv_vm_fov;
varying vec3 v_wp; varying vec3 v_n; varying vec4 v_t; varying flat float v_id; varying vec3 v_vp;
void vertex() {
	v_id = COLOR.r * 255.0; v_wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; mat3 m = mat3(MODEL_MATRIX); v_n = m * NORMAL; v_t = vec4(m * TANGENT, dot(cross(NORMAL, TANGENT), BINORMAL) < 0.0 ? -1.0 : 1.0);
	vec3 vp = vm > 0.5 ? CAMERA_POSITION_WORLD : v_wp; IV_VOL(vp)
	v_vp = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz; vec4 cp = PROJECTION_MATRIX * vec4(v_vp, 1.0); if (vm > 0.5) { cp.xy *= iv_vm_fov; cp.z = mix(cp.z, cp.w, 0.94); }
	POSITION = cp;
}
void fragment() {
	if (peep.z > 0.0 && -v_vp.z > peep.w && length(v_vp.xy / -v_vp.z - peep.xy) < peep.z) discard;
	if (fade < 0.99 && fract(52.98 * fract(dot(FRAGCOORD.xy, vec2(0.0671, 0.00584)))) > fade) discard;
	int id = int(v_id + 0.5); vec4 q = par[id]; vec4 mk = texture(mask, UV); vec3 base = texture(skin, UV).rgb;
	vec3 V0 = CAMERA_POSITION_WORLD - v_wp; float dist = length(V0); vec3 V = V0 / dist;
	vec4 d = texture(detail, vec3(UV2 * q.y, q.x)); vec3 Nv = normalize(v_n); vec3 T = normalize(v_t.xyz); vec3 B = cross(Nv, T) * v_t.w;
	vec2 nx = (mk.ba * 2.0 - 1.0) + (d.rg * 2.0 - 1.0) * 0.42 * q.z; vec3 N = normalize(T * nx.x + B * nx.y + Nv * sqrt(max(0.12, 1.0 - dot(nx, nx))));
	base *= 1.0 + (d.a - 0.5) * 0.7 * q.z; float g = smoothstep(0.06, 0.5, mk.r); float rough = clamp(mix(q.w, q.w * 0.45, g) + (d.b - 0.5) * 0.25 * q.z, 0.08, 1.0);
	float ao = mk.g; vec3 irr = iv_irr_sh(v_shr, v_shg, v_shb, N) * mix(0.40, 1.15, ao); vec2 sh = iv_shadow(vm > 0.5 ? CAMERA_POSITION_WORLD - vec3(0.0, 0.12, 0.0) : v_wp + Nv * 0.03, 0.5); float sv = iv_sh_par.x > 1.5 ? mix(v_shs, sh.x, sh.y) : min(v_shs, mix(1.0, sh.x, sh.y)); sv *= mix(0.08, 1.0, smoothstep(0.30, 0.92, ao)); // folds and gaps are finer than the shadow map
	vec3 c = iv_shade(v_wp, N, V, base, rough, 0.0, irr, sv, ao); c += iv_fill(base, N, V, vm > 0.5 ? normalize(INV_VIEW_MATRIX[1].xyz * 0.75 - INV_VIEW_MATRIX[0].xyz * 0.45 + INV_VIEW_MATRIX[2].xyz * 0.55) : normalize(vec3(0.0, 0.8, 0.0) + V * 0.6), rough, vm > 0.5 ? 0.42 : fill) * ao; float nv = max(dot(N, V), 0.0);
	if (id == 8) c += base * iv_sun_col * max(dot(N, iv_sun_dir) * 0.6 + 0.4, 0.0) * sv * vec3(0.12, 0.03, 0.015); // light that wanders under the skin
	if (vm < 0.5) c += base * pow(1.0 - nv, 4.0) * (irr * 0.6 + 0.06) * ao; // rim light keeps silhouettes readable
	c = mix(c, vec3(0.9, 0.05, 0.02), hurt * 0.35);
	ALBEDO = iv_out(vm > 0.5 ? c : iv_fogged(c, v_wp, V, dist));
}
