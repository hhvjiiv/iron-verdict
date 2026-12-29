global uniform sampler3D iv_vol_r : filter_linear, repeat_disable;
global uniform sampler3D iv_vol_g : filter_linear, repeat_disable;
global uniform sampler3D iv_vol_b : filter_linear, repeat_disable;
global uniform sampler3D iv_vol_s : filter_linear, repeat_disable;
global uniform vec3 iv_vol_org;
global uniform vec3 iv_vol_inv;
varying vec4 v_shr; varying vec4 v_shg; varying vec4 v_shb; varying float v_shs;
vec3 iv_vol_uv(vec3 P) { return clamp((P - iv_vol_org) * iv_vol_inv, vec3(0.0), vec3(1.0)); }
#define IV_VOL(P) v_shr = textureLod(iv_vol_r, iv_vol_uv(P), 0.0); v_shg = textureLod(iv_vol_g, iv_vol_uv(P), 0.0); v_shb = textureLod(iv_vol_b, iv_vol_uv(P), 0.0); v_shs = textureLod(iv_vol_s, iv_vol_uv(P), 0.0).r;
vec3 iv_irr_sh(vec4 r, vec4 g, vec4 b, vec3 N) { vec4 n = vec4(1.0, N * 0.62); return max(vec3(dot(r, n), dot(g, n), dot(b, n)), vec3(0.004)); }
