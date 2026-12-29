class_name Outfit
extends RefCounted
## Operator palettes. ids: cloth vest pouch strap helmet rubber boot glove skin lens metal scarf plastic patch light hair
const BASE := [
	[Color(.30, .24, .16), .86, .0, 5, 9.0, 1.0], [Color(.225, .175, .11), .84, .0, 5, 13.0, .0], [Color(.25, .195, .125), .86, .0, 5, 14.0, .0], [Color(.165, .13, .085), .82, .0, 7, 16.0, .0],
	[Color(.27, .215, .145), .62, .0, 0, 9.0, .0], [Color(.045, .045, .047), .72, .0, 4, 9.0, .0], [Color(.17, .115, .068), .62, .0, 6, 9.0, .0], [Color(.085, .080, .072), .74, .0, 6, 9.0, .0],
	[Color(.50, .30, .20), .52, .0, 0, 8.0, .0], [Color(.02, .017, .013), .07, .0, 0, 4.0, .0], [Color(.38, .37, .36), .32, 1.0, 1, 8.0, .0], [Color(.26, .21, .145), .90, .0, 5, 7.0, .0],
	[Color(.05, .051, .054), .52, .0, 0, 12.0, .0], [Color(.075, .13, .22), .85, .0, 5, 12.0, .0], [Color(.1, .4, 1.0), .4, .0, 0, 4.0, .0], [Color(.03, .02, .015), .7, .0, 3, 9.0, .0]]
const OPERATORS := {
	"vanguard": {"title": "HALVORSEN", "faction": "Vanguard Corps", "model": "vanguard", "camo": "desert", "price": 0, "over": {}},
	"spectre": {"title": "NIGHTJAR", "faction": "Vanguard Corps", "model": "spectre", "camo": "digital", "price": 2400, "over": {1: Color(.085, .09, .085), 2: Color(.095, .10, .092), 3: Color(.06, .064, .06), 4: Color(.10, .105, .10), 6: Color(.05, .048, .045), 11: Color(.08, .083, .08), 13: Color(.15, .16, .15)}},
	"crimson": {"title": "RASK", "faction": "Crimson Order", "model": "crimson", "camo": "", "price": 0, "over": {0: Color(.062, .060, .062), 1: Color(.075, .068, .060), 2: Color(.090, .078, .062), 3: Color(.045, .042, .040), 6: Color(.040, .036, .033), 7: Color(.05, .045, .042), 11: Color(.30, .028, .022), 13: Color(.45, .03, .02)}},
	"warlord": {"title": "KOVACH", "faction": "Crimson Order", "model": "warlord", "camo": "tiger", "price": 2400, "over": {1: Color(.10, .085, .055), 2: Color(.12, .10, .065), 11: Color(.24, .05, .035), 13: Color(.42, .04, .03), 8: Color(.40, .235, .15)}},
	"recon": {"title": "OSPREY", "faction": "Vanguard Corps", "model": "recon", "camo": "woodland", "price": 1800, "over": {1: Color(.085, .10, .058), 2: Color(.10, .115, .066), 3: Color(.06, .068, .042), 4: Color(.10, .115, .07), 11: Color(.09, .10, .06), 6: Color(.07, .058, .042)}},
	"frost": {"title": "VINTER", "faction": "Vanguard Corps", "model": "spectre", "camo": "arctic", "price": 3200, "over": {1: Color(.42, .44, .47), 2: Color(.50, .52, .55), 3: Color(.34, .36, .39), 4: Color(.62, .64, .67), 6: Color(.16, .165, .17), 7: Color(.22, .23, .24), 11: Color(.55, .57, .60)}}}
static func apply(m: ShaderMaterial, op: String, camo := "") -> void:
	var o: Dictionary = OPERATORS.get(op, OPERATORS["vanguard"]); var a := PackedVector4Array(); var b := PackedVector4Array()
	for i in BASE.size():
		var p: Array = BASE[i]; var c: Color = o.over.get(i, p[0]); a.append(Vector4(c.r, c.g, c.b, p[1])); b.append(Vector4(p[2], p[3], p[4], p[5]))
	m.set_shader_parameter("pal", a); m.set_shader_parameter("par", b); m.set_shader_parameter("camo", WeaponSkin.camo_index(camo if camo != "" else String(o.camo)))
