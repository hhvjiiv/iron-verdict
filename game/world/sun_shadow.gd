class_name SunShadow
extends Node
## One orthographic depth map that follows the player, 78 m up the sun ray: the compatibility renderer only keeps bytes above 56 exact,
## which leaves everything nearer than 27 m from the light camera unusable. Mode 1 holds soldiers only, mode 2 adds nearby static geometry.
static var _dm: ShaderMaterial
static func dyn_mat() -> ShaderMaterial:
	if _dm == null: _dm = ShaderMaterial.new(); _dm.shader = load("res://world/shaders/shadow_dyn.gdshader")
	return _dm
var vp: SubViewport; var cam: Camera3D; var span := 44.0; var res := 1024; var mode := 1; var skip := 0; var n := 0; var dir := Vector3.UP
func setup(sun: Vector3, m: int, r: int, sp: float, every := 1) -> void:
	mode = m; res = r; span = sp; dir = sun; skip = every
	if mode == 0: RenderingServer.global_shader_parameter_set("iv_sh_par", Vector4.ZERO); if vp: vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	if mode == 0: return
	if vp: # the quality level changed
		vp.size = Vector2i(res, res); vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if every <= 1 else SubViewport.UPDATE_DISABLED; cam.size = span; cam.cull_mask = (1 << 11) | ((1 << 10) if mode == 2 else 0); RenderingServer.global_shader_parameter_set("iv_sh_par", Vector4(float(mode), 1.0 / res, 0.0012 if mode == 1 else 0.0016, 0.0)); return
	vp = SubViewport.new(); vp.size = Vector2i(res, res); vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if every <= 1 else SubViewport.UPDATE_DISABLED; vp.msaa_3d = Viewport.MSAA_DISABLED; vp.positional_shadow_atlas_size = 0; vp.use_debanding = false; vp.gui_disable_input = true
	var hdr := RenderingServer.get_current_rendering_method() != "gl_compatibility"; vp.use_hdr_2d = hdr; add_child(vp)
	cam = Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = span; cam.near = 0.1; cam.far = 120.0; cam.cull_mask = (1 << 11) | ((1 << 10) if mode == 2 else 0); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color.WHITE; e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED; e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; cam.environment = e; vp.add_child(cam); cam.make_current()
	RenderingServer.global_shader_parameter_set("iv_shadow_tex", vp.get_texture()); RenderingServer.global_shader_parameter_set("iv_sh_par", Vector4(float(mode), 1.0 / res, 0.0012 if mode == 1 else 0.0016, 0.0))
func update(focus: Vector3) -> void:
	if mode == 0 or cam == null: return
	n += 1; if skip > 1: if n % skip != 0: return
	if skip > 1: vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	var b := Basis.looking_at(-dir, Vector3.UP); var r := b.x; var u := b.y; var f := -b.z; var tx := span / res; var x := snappedf(focus.dot(r), tx); var y := snappedf(focus.dot(u), tx); var c := r * x + u * y + f * (focus.dot(f) - 78.0); cam.global_transform = Transform3D(b, c)
	var m := Projection(Vector4(r.x / span, -u.x / span, f.x / 120.0, 0), Vector4(r.y / span, -u.y / span, f.y / 120.0, 0), Vector4(r.z / span, -u.z / span, f.z / 120.0, 0), Vector4(0.5 - c.dot(r) / span, 0.5 + c.dot(u) / span, -c.dot(f) / 120.0, 1)); RenderingServer.global_shader_parameter_set("iv_sh_mat", m)
