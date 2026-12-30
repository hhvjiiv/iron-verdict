class_name Contact
extends MultiMeshInstance3D
## Soft dark patches where bodies meet the ground. The sun shadow only exists in sunlight (and not at all on Low); without these a soldier in the shade seems to hover.
## All soldiers share one draw call. Every frame: begin(), body() for each of them, finish().
const PER := 4 # both feet, pelvis, chest
var n := 0; var most := 0
static func make(count: int) -> Contact:
	var c := Contact.new(); c.most = count * PER; var x := MultiMesh.new(); x.transform_format = MultiMesh.TRANSFORM_3D; x.use_colors = true; var q := QuadMesh.new(); q.size = Vector2(2, 2); q.orientation = PlaneMesh.FACE_Y; x.mesh = q; x.instance_count = c.most; x.visible_instance_count = 0; c.multimesh = x
	var mt := ShaderMaterial.new(); mt.shader = load("res://fx/contact.gdshader"); mt.render_priority = 1; c.material_override = mt; c.custom_aabb = AABB(Vector3(-600, -100, -600), Vector3(1200, 500, 1200)); c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; return c
func begin() -> void: n = 0
func finish() -> void: if multimesh.visible_instance_count != n: multimesh.visible_instance_count = n
## o, up: a point of the ground below the body and its normal
func body(rig: BodyRig, o: Vector3, up: Vector3, k: float) -> void:
	if n + PER > most or k < 0.02: return
	var gt := rig.get_skeleton().global_transform; var f := -gt.basis.z; var P: Array = []
	for j in PER: P.append(gt * rig.touching(j))
	for j in 2: # a boot: the patch fades and widens as the foot lifts
		var h := _over(P[j], o, up) - rig.sole; var a := k * 0.92 * clampf(1.0 - h / 0.34, 0.0, 1.0); var d := (gt.basis * rig.toe(j)).slide(up); d = d.normalized() if d.length() > 0.05 else f; _put(P[j] + d * 0.07, o, up, d, 0.115 + maxf(h, 0.0) * 0.25, 0.215 + maxf(h, 0.0) * 0.25, a)
	var s: Vector3 = (P[3] - P[2]).slide(up); var e := clampf(s.length() / 0.35, 0.0, 1.0); var ax := s.normalized() if s.length() > 0.05 else f
	for j in [2, 3]: # the trunk: broad and faint when upright, dense when lying down
		var h := maxf(0.0, _over(P[j], o, up)); var r := 0.34 + 0.22 * h; _put(P[j], o, up, ax, r * (1.0 - 0.1 * e), r * (1.0 + 0.45 * e), k * 0.66 * exp(-h * 0.95))
static func _over(p: Vector3, o: Vector3, up: Vector3) -> float: return (p - o).dot(up)
func _put(p: Vector3, o: Vector3, up: Vector3, ax: Vector3, rx: float, rz: float, a: float) -> void:
	if a < 0.015: return
	var q := p - up * (_over(p, o, up) - 0.012); multimesh.set_instance_transform(n, Transform3D(Basis(up.cross(ax) * rx, up, ax * rz), q)); multimesh.set_instance_color(n, Color(0, 0, 0, a)); n += 1
