class_name BodyRig
extends SkeletonModifier3D
## Runs after the animation: turns the legs toward travel, aims the spine, shoulders the weapon and solves arms and legs.
var pitch := 0.0; var leg_yaw := 0.0; var drop := 0.0; var aim_w := 1.0; var low := 0.0; var arms_w := 1.0; var gun: GunModel; var recoil := 0.0; var reload := 0.0; var lean := 0.0; var reload_u := 0.0; var lh_off := Vector3.ZERO
var rr: ArmRig; var rl: ArmRig; var ix := {}; var legs := []; var ready_ := false
func setup(sk: Skeleton3D) -> void:
	rr = ArmRig.new().setup(sk, "r"); rl = ArmRig.new().setup(sk, "l"); for n in ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"]: ix[n] = sk.find_bone(n)
	for s in ["l", "r"]:
		var a := sk.find_bone("thigh_" + s); var b := sk.find_bone("calf_" + s); var c := sk.find_bone("foot_" + s); var pa := sk.get_bone_global_rest(a).origin; var pb := sk.get_bone_global_rest(b).origin; var pc := sk.get_bone_global_rest(c).origin; var h := Vector3(1, 0, 0)
		legs.append({"a": a, "b": b, "c": c, "l1": pa.distance_to(pb), "l2": pb.distance_to(pc), "i1": ArmRig.frame((pb - pa).normalized(), h).inverse(), "i2": ArmRig.frame((pc - pb).normalized(), h).inverse()})
	ready_ = true
func _process_modification_with_delta(_dt: float) -> void:
	if not ready_: return
	var sk := get_skeleton(); var pel: int = ix.pelvis; var pr := Basis(sk.get_bone_pose_rotation(pel)); var pp := sk.get_bone_pose_position(pel); var ry := Basis(Vector3.UP, leg_yaw)
	var feet := []
	if drop > 0.01 or absf(leg_yaw) > 0.01:
		for L in legs: feet.append(sk.get_bone_global_pose(L.c))
	var ps := Vector3(pp.x, pp.y - drop, pp.z); ps = Vector3(ry * Vector3(ps.x, 0, ps.z) + Vector3(0, ps.y, 0)); sk.set_bone_pose_position(pel, ps); var g := ry * pr; sk.set_bone_pose_rotation(pel, g.get_rotation_quaternion())
	if aim_w > 0.0:
		# spine: part of the animated sway plus the aim, spread over three bones
		var a01 := (pr * Basis(sk.get_bone_pose_rotation(ix.spine_01))).get_rotation_quaternion(); var sway := Quaternion.IDENTITY.slerp(a01, 0.30 + 0.35 * low); var par := g; var tw := deg_to_rad(-26.0) * (1.0 - low) if gun and not gun.sock.has("pistol") else 0.0; var i := 0
		for n in ["spine_01", "spine_02", "spine_03"]:
			var k: float = [0.22, 0.52, 0.86][i]; i += 1; var want := Basis(Vector3.UP, tw * k) * Basis(Vector3.RIGHT, pitch * k * 0.92 - lean * k) * Basis(sway); var b: int = ix[n]; var cur := par * Basis(sk.get_bone_pose_rotation(b)); var q := cur.get_rotation_quaternion().slerp(want.get_rotation_quaternion(), aim_w); var gb := Basis(q); sk.set_bone_pose_rotation(b, (par.inverse() * gb).get_rotation_quaternion()); par = gb
		var hb := Basis(Vector3.RIGHT, pitch * 0.9); sk.set_bone_pose_rotation(ix.neck_01, (par.inverse() * Basis(par.get_rotation_quaternion().slerp(hb.get_rotation_quaternion(), 0.5))).get_rotation_quaternion()); var gn := par * Basis(sk.get_bone_pose_rotation(ix.neck_01)); sk.set_bone_pose_rotation(ix.head, (gn.inverse() * hb).get_rotation_quaternion())
	if feet.size():
		for j in 2:
			var L: Dictionary = legs[j]; var f: Transform3D = feet[j]; var t := ry * f.origin; var hipg := sk.get_bone_global_pose(sk.get_bone_parent(L.a)); var s := hipg * sk.get_bone_pose_position(L.a); var d := t - s; var dl := clampf(d.length(), 0.12, (L.l1 + L.l2) * 0.999); var dir := d.normalized(); var ca := clampf((L.l1 * L.l1 + dl * dl - L.l2 * L.l2) / (2.0 * L.l1 * dl), -1.0, 1.0); var pole := ry * Vector3(-0.22 if j == 0 else 0.22, 0.1, -1.0); var pn := (pole - dir * dir.dot(pole)).normalized(); var knee: Vector3 = s + dir * (L.l1 * ca) + pn * (L.l1 * sqrt(1.0 - ca * ca)); var d1 := (knee - s).normalized(); var d2 := (s + dir * dl - knee).normalized(); var h := ry * Vector3(1, 0, 0); var g1: Basis = ArmRig.frame(d1, h) * L.i1; var g2: Basis = ArmRig.frame(d2, h) * L.i2
			sk.set_bone_pose_rotation(L.a, (hipg.basis.inverse() * g1).get_rotation_quaternion()); sk.set_bone_pose_rotation(L.b, (g1.inverse() * g2).get_rotation_quaternion()); sk.set_bone_pose_rotation(L.c, (g2.inverse() * (ry * f.basis)).get_rotation_quaternion())
	if gun and arms_w > 0.0: _hold(sk)
func _hold(sk: Skeleton3D) -> void:
	var ch := sk.get_bone_global_pose(ix.spine_03); var sr := sk.get_bone_global_pose(sk.get_bone_parent(rr.up)) * sk.get_bone_pose_position(rr.up); var pist: bool = gun.sock.has("pistol"); var kn := gun.id == "blade"
	var B := Basis(Vector3.RIGHT, pitch * lerpf(1.0, 0.45, low)); var W: Transform3D
	if pist or kn: B = B * Basis(Vector3.RIGHT, -low * 0.9); W = Transform3D(B, ch.origin + Vector3(0.02, 0.30, 0) + B * Vector3(0, -0.03 - 0.22 * low, -0.50 + 0.18 * low + recoil * 0.03))
	else:
		B = B * Basis(Vector3.UP, 0.75 * low) * Basis(Vector3.RIGHT, -0.50 * low) * Basis(Vector3.BACK, -0.35 * low); var bt := GunModel.v(gun.sock.get("butt", [0, -0.04, 0.34])); bt.z = minf(bt.z, 0.315); W = Transform3D(B, sr + Vector3(-0.055, 0.035, -0.075).lerp(Vector3(-0.10, -0.05, -0.10), low) - B * bt + B * Vector3(0, 0, recoil * 0.035))
	if reload > 0.0: W = W * Transform3D(Basis(Vector3.BACK, 0.35 * reload) * Basis(Vector3.RIGHT, 0.22 * reload), Vector3(-0.02, -0.05, 0.03) * reload)
	gun.transform = W; var grip := GunModel.v(gun.sock.get("grip", [0, -.08, .07])); var hd := GunModel.v(gun.sock.get("hand", [0, -.03, -.2])); var f := Vector3(-0.06, -0.30, -0.95); var rw: Vector3 = grip - f.normalized() * rr.palm * 0.93 + Vector3(0.024, 0.016, 0.0); if kn: rw = Vector3(0.02, 0.0, 0.12)
	rr.solve(W * rw, Vector3(0.55, -0.85, 0.25), W.basis * f, W.basis * Vector3(0.02, 0.94, -0.30), arms_w); rr.fingers(ArmRig.pose("trigger"), arms_w)
	if kn: return
	var lf := Vector3(0.80, 0.34, -0.50); var ll := Vector3(-0.42, 0.10, -0.90); var lw := hd - lf.normalized() * rl.palm * 0.92 + Vector3(0, -0.026, 0)
	if pist: lf = Vector3(0.80, -0.20, -0.56); ll = Vector3(0.18, 0.94, -0.08); lw = grip + Vector3(-0.060, -0.026, 0.036)
	elif gun.sock.has("vgrip") or gun.sock.get("vert", false) or gun.id == "hornet": lf = Vector3(0.42, -0.10, -0.90); ll = Vector3(0.10, 0.97, -0.05); lw = hd - lf.normalized() * rl.palm * 0.9 + Vector3(-0.022, 0, 0)
	if reload > 0.0: var mc := GunModel.v(gun.sock.get("magc", [0, -.12, -.04])); var w1 := smoothstep(0.02, 0.18, reload_u) * smoothstep(0.98, 0.84, reload_u); var dn := sin(clampf((reload_u - 0.25) / 0.42, 0.0, 1.0) * PI); lw = lw.lerp(mc - lf.normalized() * rl.palm + Vector3(-0.10 * dn, -0.05 - 0.26 * dn, 0.10 * dn), w1)
	rl.solve(W * (lw + lh_off), Vector3(-0.60, -0.80, 0.10), W.basis * lf, W.basis * ll, arms_w); rl.fingers(ArmRig.pose("support" if pist else "guard"), arms_w)
