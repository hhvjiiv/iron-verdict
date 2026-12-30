class_name BodyRig
extends SkeletonModifier3D
## Runs after the animation: turns the legs toward travel, aims the spine, shoulders the weapon and solves arms and legs.
var pitch := 0.0; var leg_yaw := 0.0; var drop := 0.0; var aim_w := 1.0; var low := 0.0; var arms_w := 1.0; var gun: GunModel; var recoil := 0.0; var reload := 0.0; var lean := 0.0; var reload_u := 0.0; var lh_off := Vector3.ZERO
var rr: ArmRig; var rl: ArmRig; var ix := {}; var legs := []; var ready_ := false; var sole := 0.09; var spots := [Transform3D(), Transform3D(), Transform3D(), Transform3D()]; var toes := [Vector3.FORWARD, Vector3.FORWARD]
func setup(sk: Skeleton3D) -> void:
	rr = ArmRig.new().setup(sk, "r"); rl = ArmRig.new().setup(sk, "l"); for n in ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"]: ix[n] = sk.find_bone(n)
	for s in ["l", "r"]:
		var a := sk.find_bone("thigh_" + s); var b := sk.find_bone("calf_" + s); var c := sk.find_bone("foot_" + s); var pa := sk.get_bone_global_rest(a).origin; var pb := sk.get_bone_global_rest(b).origin; var pc := sk.get_bone_global_rest(c).origin; var h := Vector3(1, 0, 0)
		legs.append({"a": a, "b": b, "c": c, "l1": pa.distance_to(pb), "l2": pb.distance_to(pc), "i1": ArmRig.frame((pb - pa).normalized(), h).inverse(), "i2": ArmRig.frame((pc - pb).normalized(), h).inverse()})
	sole = sk.get_bone_global_rest(legs[0].c).origin.y; for j in 2: toes[j] = sk.get_bone_global_rest(legs[j].c).basis.inverse() * Vector3.FORWARD # which way the boot points, seen from the ankle
	ready_ = true
## where feet, pelvis and chest are after the aiming below (a skeleton only hands out the plain animation): fx/contact.gd
func touching(j: int) -> Vector3: return spots[j].origin if active else get_skeleton().get_bone_global_pose(_spot(j)).origin
func toe(j: int) -> Vector3: return (spots[j].basis if active else get_skeleton().get_bone_global_pose(_spot(j)).basis) * toes[j]
func _spot(j: int) -> int: return legs[j].c if j < 2 else ix.pelvis if j == 2 else ix.spine_03
func _process_modification_with_delta(_dt: float) -> void:
	if not ready_: return
	var sk := get_skeleton(); var pel: int = ix.pelvis; var pr := Basis(sk.get_bone_pose_rotation(pel)); var pp := sk.get_bone_pose_position(pel); var ry := Basis(Vector3.UP, leg_yaw)
	var feet := []
	if drop > 0.01 or absf(leg_yaw) > 0.01:
		for L in legs: feet.append(sk.get_bone_global_pose(L.c))
	var ps := Vector3(pp.x, pp.y - drop, pp.z); ps = Vector3(ry * Vector3(ps.x, 0, ps.z) + Vector3(0, ps.y, 0)); sk.set_bone_pose_position(pel, ps); var g := ry * pr; sk.set_bone_pose_rotation(pel, g.get_rotation_quaternion())
	if aim_w > 0.0:
		# spine: part of the animated sway plus the aim, spread over three bones
		var a01 := (pr * Basis(sk.get_bone_pose_rotation(ix.spine_01))).get_rotation_quaternion(); var sway := Quaternion.IDENTITY.slerp(a01, 0.30 + 0.35 * low); var par := g; var ck := (1.0 - low) * aim_w * (0.0 if gun == null or gun.id == "blade" else 0.35 if gun.sock.has("pistol") else 1.0); var tw := deg_to_rad(-26.0) * (1.0 - low) if gun and not gun.sock.has("pistol") else 0.0; var i := 0 # ck: cheek on the stock
		for n in ["spine_01", "spine_02", "spine_03"]:
			var k: float = [0.22, 0.52, 0.86][i]; i += 1; var want := Basis(Vector3.UP, tw * k) * Basis(Vector3.RIGHT, pitch * k * 0.92 - (lean + 0.13 * ck) * k) * Basis(sway); var b: int = ix[n]; var cur := par * Basis(sk.get_bone_pose_rotation(b)); var q := cur.get_rotation_quaternion().slerp(want.get_rotation_quaternion(), aim_w); var gb := Basis(q); sk.set_bone_pose_rotation(b, (par.inverse() * gb).get_rotation_quaternion()); par = gb
		var hb := Basis(Vector3.RIGHT, pitch * 0.9) * Basis(Vector3.BACK, -0.17 * ck) * Basis(Vector3.RIGHT, -0.05 * ck); sk.set_bone_pose_rotation(ix.neck_01, (par.inverse() * Basis(par.get_rotation_quaternion().slerp(hb.get_rotation_quaternion(), 0.5)) * Basis(Vector3.RIGHT, -0.42 * ck)).get_rotation_quaternion()); var gn := par * Basis(sk.get_bone_pose_rotation(ix.neck_01)); sk.set_bone_pose_rotation(ix.head, (gn.inverse() * hb).get_rotation_quaternion())
	if feet.size():
		for j in 2:
			var L: Dictionary = legs[j]; var f: Transform3D = feet[j]; var t := ry * f.origin; var hipg := sk.get_bone_global_pose(sk.get_bone_parent(L.a)); var s := hipg * sk.get_bone_pose_position(L.a); var d := t - s; var dl := clampf(d.length(), 0.12, (L.l1 + L.l2) * 0.999); var dir := d.normalized(); var ca := clampf((L.l1 * L.l1 + dl * dl - L.l2 * L.l2) / (2.0 * L.l1 * dl), -1.0, 1.0); var pole := ry * Vector3(-0.22 if j == 0 else 0.22, 0.1, -1.0); var pn := (pole - dir * dir.dot(pole)).normalized(); var knee: Vector3 = s + dir * (L.l1 * ca) + pn * (L.l1 * sqrt(1.0 - ca * ca)); var d1 := (knee - s).normalized(); var d2 := (s + dir * dl - knee).normalized(); var h := ry * Vector3(1, 0, 0); var g1: Basis = ArmRig.frame(d1, h) * L.i1; var g2: Basis = ArmRig.frame(d2, h) * L.i2
			sk.set_bone_pose_rotation(L.a, (hipg.basis.inverse() * g1).get_rotation_quaternion()); sk.set_bone_pose_rotation(L.b, (g1.inverse() * g2).get_rotation_quaternion()); sk.set_bone_pose_rotation(L.c, (g2.inverse() * (ry * f.basis)).get_rotation_quaternion())
	if gun and arms_w > 0.0: _hold(sk)
	rr.settle(); rl.settle(); for j in 4: spots[j] = sk.get_bone_global_pose(_spot(j))
## how a lowered long gun hangs in front of the chest: barrel, top rail, and where the grip sits, all seen from the chest
static var carry := [Vector3(-0.78, -0.46, -0.32), Vector3(-0.45, 0.86, -0.06), Vector3(0.118, 0.07, -0.255)]
static var pole_l := [Vector3(-0.62, -0.78, 0.05), Vector3(-0.35, -0.90, 0.30)] # where the left elbow points: aiming, lowered
static var pole_r := [Vector3(0.80, -0.62, 0.15), Vector3(0.90, -0.42, 0.40)]
static func along(barrel: Vector3, top: Vector3) -> Basis: var z := -barrel.normalized(); var x := top.cross(z).normalized(); return Basis(x, z.cross(x), z)
func _hold(sk: Skeleton3D) -> void:
	var ch := sk.get_bone_global_pose(ix.spine_03); var sr := sk.get_bone_global_pose(sk.get_bone_parent(rr.up)) * sk.get_bone_pose_position(rr.up); var pist: bool = gun.sock.has("pistol"); var kn := gun.id == "blade"
	var B := Basis(Vector3.RIGHT, pitch); var W: Transform3D; var grip := GunModel.v(gun.sock.get("grip", [0, -.08, .07]))
	if pist or kn: B = Basis(Vector3.RIGHT, pitch * lerpf(1.0, 0.45, low) - low * 0.9); W = Transform3D(B, ch.origin + Vector3(0.02, 0.30, 0) + B * Vector3(0, -0.03 - 0.22 * low, -0.50 + 0.18 * low + recoil * 0.03))
	else:
		var bt := GunModel.v(gun.sock.get("butt", [0, -0.04, 0.34])); W = Transform3D(B, sr + Vector3(-0.055, 0.075, -0.105) - B * bt + B * Vector3(0, 0, recoil * 0.035))
		if low > 0.0: var C := ch.basis * along(carry[0], carry[1]); W = W.interpolate_with(Transform3D(C, ch.origin + ch.basis * carry[2] - C * grip), low)
	var part := "m" if ArmRig.has_fit(gun.id, "m") else "t"; var over := part == "t" and ArmRig.has_fit(gun.id, "t") # over: the magazine lies on top
	if reload > 0.0: W = W * Transform3D(Basis(Vector3.BACK, (-0.25 if over else 0.35) * reload) * Basis(Vector3.RIGHT, 0.22 * reload), (Vector3(0.02, -0.17, -0.06) if over else Vector3(-0.02, -0.05, 0.03)) * reload)
	gun.transform = W; var r := ArmRig.fit(gun.id, "r", rr.palm)
	rr.solve(W * (r[0] as Vector3), pole_r[0].lerp(pole_r[1], low), W.basis * r[1], W.basis * r[2], arms_w); rr.fingers(ArmRig.mix_pose(r[3], r[4], low), arms_w)
	if kn: return
	var l := ArmRig.support(gun, rl.palm, true); var lw: Vector3 = l[0]; var pl := pole_l[0].lerp(pole_l[1], low) as Vector3
	if reload > 0.0: # to the magazine, down to a pouch and back
		var w1 := smoothstep(0.02, 0.18, reload_u) * smoothstep(0.98, 0.84, reload_u); var dn := sin(clampf((reload_u - 0.25) / 0.42, 0.0, 1.0) * PI); var dip := Vector3(-0.10, -0.26, 0.10) * dn; pl = pl.lerp(Vector3(-0.95, -0.30, 0.10) if over else Vector3(-0.92, -0.40, 0.18), w1 if over else w1 * 0.75)
		if ArmRig.has_fit(gun.id, part): var m := ArmRig.fit(gun.id, part, rl.palm); lw = lw.lerp((m[0] as Vector3) + dip, w1); l = [lw, (l[1] as Vector3).lerp(m[1], w1), (l[2] as Vector3).lerp(m[2], w1), ArmRig.mix_pose(l[3], m[3], w1)]
		else: lw = lw.lerp(GunModel.v(gun.sock.get("magc", [0, -.12, -.04])) - (l[1] as Vector3).normalized() * rl.palm + Vector3(0, -0.05, 0) + dip, w1)
	rl.solve(W * (lw + lh_off), pl, W.basis * l[1], W.basis * l[2], arms_w); rl.fingers(l[3], arms_w)
