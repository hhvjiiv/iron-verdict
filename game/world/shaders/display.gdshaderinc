#ifndef IV_DISPLAY_INC
#define IV_DISPLAY_INC
// Every material here is unshaded and hands over the colour it wants to see on screen.
// The Compatibility renderer shows that value as is, the Vulkan renderers apply the sRGB curve afterwards, so undo it for them.
// Colour textures are sampled raw for the same reason: no source_color hints, the lighting is tuned on display values.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
vec3 iv_disp(vec3 c) { return c; }
vec3 iv_add(vec3 c) { return c; }
#else
vec3 iv_disp(vec3 c) { return pow(max(c, vec3(0.0)), vec3(2.2)); }
vec3 iv_add(vec3 c) { return iv_disp(c) * 1.4 + c * c * 0.22; } // additive light blends in linear space there and would look weak
#endif
#endif
