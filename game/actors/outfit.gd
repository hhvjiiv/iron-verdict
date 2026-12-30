class_name Outfit
extends RefCounted
## The roster. Material ids: cloth vest pouch strap helmet rubber boot glove skin lens metal scarf plastic patch light hair
const OPERATORS := {
	"vanguard": {"title": "HALVORSEN", "faction": "Vanguard Corps", "model": "vanguard", "price": 0},
	"spectre": {"title": "NIGHTJAR", "faction": "Vanguard Corps", "model": "spectre", "price": 2400},
	"crimson": {"title": "RASK", "faction": "Crimson Order", "model": "crimson", "price": 0},
	"warlord": {"title": "KOVACH", "faction": "Crimson Order", "model": "warlord", "price": 2400},
	"recon": {"title": "OSPREY", "faction": "Vanguard Corps", "model": "recon", "price": 1800},
	"frost": {"title": "VINTER", "faction": "Vanguard Corps", "model": "frost", "price": 3200}}
## weave layer, size, strength and roughness of each material on the soldiers, see soldier.gdshader
static func weave() -> PackedVector4Array: return PackedVector4Array([Vector4(5, 9, .8, .88), Vector4(5, 13, .8, .86), Vector4(5, 14, .8, .86), Vector4(7, 16, .4, .80), Vector4(5, 11, .7, .86), Vector4(4, 9, .6, .72), Vector4(6, 9, .6, .72), Vector4(6, 9, .5, .80), Vector4(0, 8, .35, .56), Vector4(0, 4, 0, .10), Vector4(0, 8, .5, .46), Vector4(5, 7, .9, .90), Vector4(0, 12, .5, .56), Vector4(5, 12, .8, .86), Vector4(0, 4, 0, .5), Vector4(0, 9, .5, .66)])
