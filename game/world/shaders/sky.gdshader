shader_type sky;
#include "res://world/shaders/common.gdshaderinc"
uniform sampler2D tex : filter_linear, repeat_enable;
uniform float vmax = 0.56; uniform float gain = 1.0; uniform vec3 sun_dir; uniform vec3 sun_col; uniform float sun_size = 0.9995;
uniform vec4 haze = vec4(0.7, 0.75, 0.8, 0.0);
void sky() {
	vec2 uv = vec2(atan(EYEDIR.x, -EYEDIR.z) * 0.15915494 + 0.5, acos(clamp(EYEDIR.y, -1.0, 1.0)) * 0.31830989 / vmax);
	vec3 c = textureLod(tex, vec2(uv.x, min(uv.y, 0.995)), 0.0).rgb; c = c * c * 4.0 * gain;
	float s = dot(EYEDIR, sun_dir); c += sun_col * (smoothstep(sun_size, mix(sun_size, 1.0, 0.5), s) * 6.0 + pow(max(s, 0.0), 220.0) * 0.35);
	COLOR = iv_out(mix(c, haze.rgb, haze.a * exp(-max(EYEDIR.y, 0.0) * 14.0)));
}
