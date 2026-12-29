shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
void fragment() { ALBEDO = iv_out(COLOR.rgb * COLOR.a * 16.0); }
