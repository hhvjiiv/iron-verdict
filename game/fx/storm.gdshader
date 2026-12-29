shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://world/shaders/display.gdshaderinc"
uniform float rad = 100.0; varying vec3 wp; varying vec2 u;
float n(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)), dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + vec2(1.0), vec2(127.1, 311.7)))) * 43758.5); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; u = vec2(UV.x * rad * 0.25, wp.y * 0.05); }
void fragment() { float a = n(u + vec2(TIME * 0.7, TIME * 0.35)) * 0.6 + n(u * 2.7 - vec2(TIME * 0.9, 0.0)) * 0.4; float d = length(CAMERA_POSITION_WORLD - wp); float g = smoothstep(150.0, -4.0, wp.y); float e = smoothstep(0.42, 0.9, a); ALBEDO = mix(vec3(0.10, 0.22, 0.75), vec3(0.45, 0.70, 1.0), e); ALBEDO = iv_disp(ALBEDO); ALPHA = (0.20 + 0.42 * e) * g * smoothstep(0.5, 9.0, d); }
