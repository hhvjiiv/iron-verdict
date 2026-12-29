class_name ArmRig
extends RefCounted
## Analytic limb IK and hand posing on the soldier skeleton. Every bone rests with identity rotation, so global pose rotations are
## plain offsets from the rest pose and can be composed directly in model space.
const FINGERS := ["thumb", "index", "middle", "ring", "pinky"]
var sk: Skeleton3D
var side := "r"
var clav := -1; var up := -1; var lo := -1; var hand := -1
var a := 0.3; var b := 0.3
var r1 := Vector3.DOWN; var r2 := Vector3.DOWN
var inv1 := Basis(); var inv2 := Basis(); var invh := Basis()
var fing := []            # [bone index, axis, parent chain depth]
var palm := 0.09          # wrist to palm centre
var pn := Vector3.ZERO    # palm normal in rest pose, pointing out of the palm

static func frame(x: Vector3, h: Vector3) -> Basis:
	x = x.normalized(); h = (h - x * x.dot(h)).normalized(); return Basis(x, h, x.cross(h))

func setup(skeleton: Skeleton3D, s: String) -> ArmRig:
	sk = skeleton; side = s; var g := func(n: String) -> Vector3: return sk.get_bone_global_rest(sk.find_bone(n + "_" + s)).origin
	up = sk.find_bone("upperarm_" + s); lo = sk.find_bone("lowerarm_" + s); hand = sk.find_bone("hand_" + s); clav = sk.find_bone("clavicle_" + s)
	var pu: Vector3 = g.call("upperarm"); var pl: Vector3 = g.call("lowerarm"); var ph: Vector3 = g.call("hand"); a = pu.distance_to(pl); b = pl.distance_to(ph); r1 = (pl - pu) / a; r2 = (ph - pl) / b
	var h := r1.cross(r2).normalized(); inv1 = frame(r1, h).inverse(); inv2 = frame(r2, h).inverse()
	var mid: Vector3 = g.call("middle_01"); var idx: Vector3 = g.call("index_01"); var pky: Vector3 = g.call("pinky_01"); var f0 := (mid - ph).normalized(); var l0 := (idx - pky).normalized(); invh = frame(f0, l0).inverse(); palm = ph.distance_to(mid) * 0.86
	pn = f0.cross(l0).normalized() * (1.0 if s == "r" else -1.0)
	for f in FINGERS:
		var p: Array[Vector3] = [g.call(f + "_01"), g.call(f + "_02"), g.call(f + "_03")]; var d := (p[1] - p[0]).normalized(); var d2 := (p[2] - p[1]).normalized()
		for k in 3:
			var dir := d if k == 0 else d2; var ax := dir.cross(pn).normalized() if f != "thumb" else dir.cross((l0 * -0.55 + pn * 0.85).normalized()).normalized(); fing.append([sk.find_bone("%s_0%d_%s" % [f, k + 1, s]), ax])
	return self

## place the wrist at t (model space), fingers along f with the index side toward l
func solve(t: Vector3, pole: Vector3, f: Vector3, l: Vector3, w := 1.0) -> void:
	var par := sk.get_bone_parent(up); var pg := sk.get_bone_global_pose(par); var s := pg * sk.get_bone_pose_position(up); var d := t - s; var dl := clampf(d.length(), 0.08, (a + b) * 0.998); var dir := d.normalized()
	var ca := clampf((a * a + dl * dl - b * b) / (2.0 * a * dl), -1.0, 1.0); var pp := (pole - dir * dir.dot(pole)).normalized(); var elbow := s + dir * (a * ca) + pp * (a * sqrt(1.0 - ca * ca)); var tt := s + dir * dl
	var d1 := (elbow - s) / a; var d2 := (tt - elbow).normalized(); var h := d1.cross(d2); if h.length_squared() < 1e-6: h = d1.cross(pp)
	h = h.normalized(); var gu := frame(d1, h) * inv1; var gl := frame(d2, h) * inv2; var gh := frame(f, l) * invh
	# share the wrist twist with the forearm so the cuff does not collapse
	var q := (gl.inverse() * gh).get_rotation_quaternion(); var tw := _twist(q, r2); gl = gl * Basis(Quaternion.IDENTITY.slerp(tw, 0.55))
	_bone(up, pg.basis, gu, w); var pu := pg.basis * Basis(sk.get_bone_pose_rotation(up)) if w < 1.0 else gu; _bone(lo, pu, gl, w); var pl2 := pu * Basis(sk.get_bone_pose_rotation(lo)) if w < 1.0 else gl; _bone(hand, pl2, gh, w)

static func _twist(q: Quaternion, ax: Vector3) -> Quaternion:
	var p := ax * ax.dot(Vector3(q.x, q.y, q.z)); var t := Quaternion(p.x, p.y, p.z, q.w); return t.normalized() if t.length_squared() > 1e-8 else Quaternion.IDENTITY

func _bone(i: int, parent: Basis, g: Basis, w: float) -> void:
	var q := (parent.inverse() * g).get_rotation_quaternion(); sk.set_bone_pose_rotation(i, q if w >= 1.0 else sk.get_bone_pose_rotation(i).slerp(q, w))

## curls: thumb index middle ring pinky, three joints each, degrees; blended by w
func fingers(c: PackedFloat32Array, w := 1.0) -> void:
	for i in 15:
		var q := Quaternion(fing[i][1], deg_to_rad(c[i])); sk.set_bone_pose_rotation(fing[i][0], q if w >= 1.0 else sk.get_bone_pose_rotation(fing[i][0]).slerp(q, w))

const POSE := {
	"grip": [18, 22, 18, 22, 30, 24, 62, 58, 34, 66, 60, 36, 70, 62, 38], "trigger": [18, 22, 18, 34, 46, 30, 62, 58, 34, 66, 60, 36, 70, 62, 38],
	"guard": [10, 12, 10, 34, 44, 28, 38, 46, 30, 42, 48, 32, 46, 50, 34], "vert": [24, 26, 20, 58, 62, 36, 62, 64, 38, 64, 64, 38, 66, 64, 38], "mag": [22, 20, 14, 40, 46, 26, 44, 48, 28, 46, 50, 30, 48, 50, 30],
	"open": [4, 6, 4, 12, 14, 8, 14, 16, 10, 16, 18, 12, 20, 22, 14], "pinch": [30, 26, 20, 52, 48, 30, 58, 54, 34, 66, 60, 36, 70, 62, 38], "fist": [34, 36, 24, 72, 82, 46, 74, 84, 48, 76, 84, 48, 78, 84, 48], "support": [14, 16, 10, 50, 54, 30, 54, 56, 32, 56, 58, 34, 58, 58, 34]}
static var _cache := {}
static func pose(n: String) -> PackedFloat32Array:
	if not _cache.has(n): _cache[n] = PackedFloat32Array(POSE[n])
	return _cache[n]
static func mix_pose(p: String, q: String, t: float) -> PackedFloat32Array:
	var x := pose(p).duplicate(); var y := pose(q)
	for i in 15: x[i] = lerpf(x[i], y[i], t)
	return x
