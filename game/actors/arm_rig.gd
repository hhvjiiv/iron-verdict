class_name ArmRig
extends RefCounted
## Analytic limb IK and hand posing on the soldier skeleton. Every bone rests with identity rotation, so global pose rotations are
## plain offsets from the rest pose and can be composed directly in model space.
const FINGERS := ["thumb", "index", "middle", "ring", "pinky"]
var sk: Skeleton3D
var side := "r"
var clav := -1; var up := -1; var lo := -1; var hand := -1; var free := -1; var tw1 := -1; var tw2 := -1 # the last three only carry the twist of the skin
var a := 0.3; var b := 0.3
var r1 := Vector3.DOWN; var r2 := Vector3.DOWN
var inv1 := Basis(); var inv2 := Basis(); var invh := Basis()
var fing := []            # [bone index, axis it bends about], for the thumb the direction it points at rest
var f0 := Vector3.DOWN; var l0 := Vector3.FORWARD # along the fingers and toward the index side, at rest
var palm := 0.09          # wrist to palm centre
var pn := Vector3.ZERO    # palm normal in rest pose, pointing out of the palm

static func frame(x: Vector3, h: Vector3) -> Basis:
	x = x.normalized(); h = (h - x * x.dot(h)).normalized(); return Basis(x, h, x.cross(h))

func setup(skeleton: Skeleton3D, s: String) -> ArmRig:
	sk = skeleton; side = s; var g := func(n: String) -> Vector3: return sk.get_bone_global_rest(sk.find_bone(n + "_" + s)).origin
	up = sk.find_bone("upperarm_" + s); lo = sk.find_bone("lowerarm_" + s); hand = sk.find_bone("hand_" + s); clav = sk.find_bone("clavicle_" + s); free = sk.find_bone("upperarm_free_" + s); tw1 = sk.find_bone("lowerarm_twist_01_" + s); tw2 = sk.find_bone("lowerarm_twist_02_" + s)
	var pu: Vector3 = g.call("upperarm"); var pl: Vector3 = g.call("lowerarm"); var ph: Vector3 = g.call("hand"); a = pu.distance_to(pl); b = pl.distance_to(ph); r1 = (pl - pu) / a; r2 = (ph - pl) / b
	var h := r1.cross(r2).normalized(); inv1 = frame(r1, h).inverse(); inv2 = frame(r2, h).inverse()
	var mid: Vector3 = g.call("middle_01"); var idx: Vector3 = g.call("index_01"); var pky: Vector3 = g.call("pinky_01"); f0 = (mid - ph).normalized(); l0 = idx - pky; l0 = (l0 - f0 * f0.dot(l0)).normalized(); invh = frame(f0, l0).inverse(); palm = ph.distance_to(mid) * 0.86
	pn = f0.cross(l0).normalized() * (-1.0 if s == "r" else 1.0)
	for f in FINGERS:
		var p: Array[Vector3] = [g.call(f + "_01"), g.call(f + "_02"), g.call(f + "_03")]; var d := (p[1] - p[0]).normalized(); var d2 := (p[2] - p[1]).normalized()
		for k in 3:
			var dir := d if k == 0 else d2; fing.append([sk.find_bone("%s_0%d_%s" % [f, k + 1, s]), dir if f == "thumb" else dir.cross(pn).normalized()])
	return self

## where a hand holds a weapon, in its own space: wrist, along the fingers, toward the index finger, finger pose. The same in first and third person
static var _fit := {}
static func fit(id: String, part: String, palm_: float) -> Array:
	if id == "blade": return [Vector3(0.02, 0.0, 0.12), Vector3(-0.06, -0.30, -0.95), Vector3(0.02, 0.94, -0.30), pose("fist"), pose("fist")]
	var k := id + part
	if not _fit.has(k):
		var g: Dictionary = Grips.G.get(id, Grips.G["raven"]); var e: Array = g[part] if g.has(part) else g["l"]; var c := PackedFloat32Array(e[3]); var s := c.duplicate(); if e.size() > 4: for i in 3: s[9 + i] = e[4][i]
		_fit[k] = [GunModel.v(e[0]), GunModel.v(e[1]), GunModel.v(e[2]), c, s]
	var q: Array = _fit[k]; return [q[0] - q[1] * palm_ * 0.92, q[1], q[2], q[3], q[4]]
static func has_fit(id: String, part: String) -> bool: return (Grips.G.get(id, {}) as Dictionary).has(part)
static func support(gun: GunModel, palm_: float, whole := false) -> Array: return fit(gun.id, "body" if whole and has_fit(gun.id, "body") else gun.sock.get("fit", "l"), palm_) # whole: a soldier seen from outside
## palm up under something at p
static func cup(p: Vector3, palm_: float) -> Array: var f := Vector3(0.797, 0.339, -0.498); return [p - f * palm_ * 0.92 + Vector3(0.0, -0.026, 0.0), f, Vector3(-0.42, 0.10, -0.90)]

## place the wrist at t (model space), fingers along f with the index side toward l
func solve(t: Vector3, pole: Vector3, f: Vector3, l: Vector3, w := 1.0) -> void:
	var par := sk.get_bone_parent(up); var pg := sk.get_bone_global_pose(par); var s := pg * sk.get_bone_pose_position(up); var d := t - s; var dl := clampf(d.length(), 0.08, (a + b) * 0.998); var dir := d.normalized()
	var ca := clampf((a * a + dl * dl - b * b) / (2.0 * a * dl), -1.0, 1.0); var pp := (pole - dir * dir.dot(pole)).normalized(); var elbow := s + dir * (a * ca) + pp * (a * sqrt(1.0 - ca * ca)); var tt := s + dir * dl
	var d1 := (elbow - s) / a; var d2 := (tt - elbow).normalized(); var h := d1.cross(d2); if h.length_squared() < 1e-6: h = d1.cross(pp)
	h = h.normalized(); var gu := frame(d1, h) * inv1; var gl := frame(d2, h) * inv2; var gh := frame(f, l) * invh
	_bone(up, pg.basis, gu, w); var pu := pg.basis * Basis(sk.get_bone_pose_rotation(up)) if w < 1.0 else gu; _bone(lo, pu, gl, w); var pl2 := pu * Basis(sk.get_bone_pose_rotation(lo)) if w < 1.0 else gl; _bone(hand, pl2, gh, w)

## spreads the turn of the hand over the forearm and keeps the shoulder from turning with the upper arm. The elbow is left with nothing but its bend
func settle() -> void:
	var l := sk.get_bone_pose_rotation(lo); var t := _twist(l, r2); var h := t * sk.get_bone_pose_rotation(hand); sk.set_bone_pose_rotation(lo, l * t.inverse()); sk.set_bone_pose_rotation(hand, h)
	var w := _twist(h, r2); sk.set_bone_pose_rotation(tw1, Quaternion.IDENTITY.slerp(w, 0.5)); sk.set_bone_pose_rotation(tw2, w); sk.set_bone_pose_rotation(free, _twist(sk.get_bone_pose_rotation(up), r1).inverse())

static func _twist(q: Quaternion, ax: Vector3) -> Quaternion:
	var p := ax * ax.dot(Vector3(q.x, q.y, q.z)); var t := Quaternion(p.x, p.y, p.z, q.w); return t.normalized() if t.length_squared() > 1e-8 else Quaternion.IDENTITY

func _bone(i: int, parent: Basis, g: Basis, w: float) -> void:
	var q := (parent.inverse() * g).get_rotation_quaternion(); sk.set_bone_pose_rotation(i, q if w >= 1.0 else sk.get_bone_pose_rotation(i).slerp(q, w))

## c: where the three parts of the thumb point (along the fingers, toward the index finger, out of the palm), then how far index, middle, ring and pinky
## bend at each of their three joints, in degrees; blended by w
func fingers(c: PackedFloat32Array, w := 1.0) -> void:
	var g := Quaternion.IDENTITY
	for i in 15:
		var q: Quaternion
		if i < 3: q = Quaternion(fing[i][1], g.inverse() * (f0 * c[i * 3] + l0 * c[i * 3 + 1] + pn * c[i * 3 + 2]).normalized()); g *= q
		else: q = Quaternion(fing[i][1], deg_to_rad(c[i + 6]))
		sk.set_bone_pose_rotation(fing[i][0], q if w >= 1.0 else sk.get_bone_pose_rotation(fing[i][0]).slerp(q, w))

const POSE := {
	"grip": [.56, .04, .81, .86, .09, .50, .98, .15, .04, 22, 30, 24, 62, 58, 34, 66, 60, 36, 70, 62, 38], "trigger": [.56, .04, .81, .86, .09, .50, .98, .15, .04, 34, 46, 30, 62, 58, 34, 66, 60, 36, 70, 62, 38],
	"guard": [.89, .42, .13, .77, .64, .06, .72, .69, .04, 34, 44, 28, 38, 46, 30, 42, 48, 32, 46, 50, 34], "vert": [.55, .25, .80, .80, .05, .60, .90, -.10, .40, 58, 62, 36, 62, 64, 38, 64, 64, 38, 66, 64, 38],
	"mag": [.55, .45, .70, .45, .35, .82, .50, .20, .85, 40, 46, 26, 44, 48, 28, 46, 50, 30, 48, 50, 30], "open": [.72, .48, .50, .80, .33, .50, .84, .25, .48, 12, 14, 8, 14, 16, 10, 16, 18, 12, 20, 22, 14],
	"pinch": [.60, .25, .76, .85, .12, .51, .95, .05, .30, 52, 48, 30, 58, 54, 34, 66, 60, 36, 70, 62, 38], "fist": [.55, .20, .81, .70, -.25, .67, .65, -.55, .52, 72, 82, 46, 74, 84, 48, 76, 84, 48, 78, 84, 48],
	"support": [.85, .45, .28, .88, .45, .10, .90, .43, .0, 50, 54, 30, 54, 56, 32, 56, 58, 34, 58, 58, 34]}
static var _cache := {}
static func pose(n: String) -> PackedFloat32Array:
	if not _cache.has(n): _cache[n] = PackedFloat32Array(POSE[n])
	return _cache[n]
static func mix_pose(p: PackedFloat32Array, q: PackedFloat32Array, t: float) -> PackedFloat32Array:
	if t <= 0.0: return p
	var x := p.duplicate(); var y := q
	for i in x.size(): x[i] = lerpf(x[i], y[i], t)
	return x
