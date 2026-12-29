class_name WeaponSkin
extends RefCounted
## Palette and material setup shared by every weapon model.
const PAL := [ # colour, roughness, metal, detail layer, detail scale, camo amount
	[Color(.058, .060, .064), .56, .0, 0, 26.0, 1.0], [Color(.105, .108, .114), .40, .45, 0, 34.0, 1.0], [Color(.135, .135, .138), .40, .62, 1, 14.0, .0], [Color(.085, .085, .09), .34, .7, 1, 16.0, .0],
	[Color(.042, .042, .044), .72, .0, 4, 24.0, .0], [Color(.27, .20, .125), .56, .0, 0, 26.0, 1.0], [Color(.78, .52, .20), .27, 1.0, 1, 12.0, .0], [Color(.185, .078, .030), .38, .0, 3, 2.6, .85],
	[Color(.016, .020, .026), .05, .0, 0, 10.0, .0], [Color(.005, .005, .005), .95, .0, 0, 10.0, .0], [Color(.50, .49, .475), .26, 1.0, 1, 16.0, .0], [Color(.02, .015, .03), .04, .0, 0, 10.0, .0],
	[Color(.42, .02, .015), .5, .0, 0, 26.0, .0], [Color(.62, .62, .6), .5, .0, 0, 26.0, .0], [Color(.05, .5, .15), .3, .0, 0, 10.0, .0], [Color(.075, .077, .082), .50, .0, 0, 26.0, 1.0]]
const CAMOS := ["woodland", "desert", "arctic", "digital", "tiger", "bluetiger", "carbon", "magma", "gold", "platinum", "diamond", "crimson"]
static func apply(m: ShaderMaterial, over := {}) -> void:
	var a := PackedVector4Array(); var b := PackedVector4Array()
	for i in PAL.size():
		var p: Array = over.get(i, PAL[i]); var c: Color = p[0]; a.append(Vector4(c.r, c.g, c.b, p[1])); b.append(Vector4(p[2], p[3], p[4], p[5]))
	m.set_shader_parameter("pal", a); m.set_shader_parameter("par", b)
static func camo_index(id: String) -> float: return float(CAMOS.find(id)) if id != "" else -1.0
