extends SceneTree
func _init() -> void:
	var im: Array[Image] = []
	for z in 2: im.append(Image.create_from_data(2, 2, false, Image.FORMAT_RGBAH, _half(4, [0.6, 0.0, 0.25, 0.0])))
	var t := ImageTexture3D.new(); print(t.create(Image.FORMAT_RGBAH, 2, 2, 2, false, im)); print(ResourceSaver.save(t, "res://world/tex/vol_default.res"))
	var p := Image.create(4, 2, true, Image.FORMAT_RGBAH); p.fill(Color(.5, .55, .6)); p.generate_mipmaps()
	var a := Texture2DArray.new(); print(a.create_from_images([p])); print(ResourceSaver.save(a, "res://world/tex/pano_default.res")); quit()
func _half(n: int, v: Array) -> PackedByteArray:
	var b := PackedByteArray(); b.resize(n * 8)
	for i in n: for k in 4: b.encode_half((i * 4 + k) * 2, v[k])
	return b
