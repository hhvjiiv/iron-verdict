shader_type spatial;
render_mode unshaded, cull_back, fog_disabled, shadows_disabled;
#include "res://world/shaders/common.gdshaderinc"
#define LM
#define GND
#include "res://world/shaders/world.gdshaderinc"
