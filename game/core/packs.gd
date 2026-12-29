extends Node
## Maps ship inside the app on phones and servers. The web build fetches each one the first time it is played.
const WEB := ["lobby", "kasir", "meridian", "proving", "foundry", "whiteout"]
var progress := 0.0; var busy := {}; var err := ""
func has(map: String) -> bool: return ResourceLoader.exists("res://maps/%s/%s.scn" % [map, map])
## true when the map can be played, even if it still has to be downloaded
func available(map: String) -> bool: return has(map) or (OS.has_feature("web") and map in WEB)
func list() -> Array: return DB.MP_MAPS.filter(func(k: String) -> bool: return available(k))
func ensure(map: String) -> bool:
	if has(map): progress = 1.0; return true
	if not OS.has_feature("web"): return false
	while busy.has(map): await get_tree().process_frame
	if has(map): return true
	busy[map] = true; progress = 0.0; var ok := false; var file := "/tmp/%s.pck" % map; DirAccess.make_dir_recursive_absolute("/tmp")
	var known := int(JavaScriptBridge.eval("(window.IV_SIZES||{})['maps/%s.pck']||0" % map, true))
	for attempt in 3:
		var h := HTTPRequest.new(); h.download_file = file; h.use_threads = false; h.download_chunk_size = 1 << 20; add_child(h); var url: String = JavaScriptBridge.eval("new URL('maps/%s.pck', document.baseURI).href" % map, true)
		if h.request(url) == OK:
			var done := [false, 0, 0]; h.request_completed.connect(func(r: int, c: int, _h: PackedStringArray, _b: PackedByteArray) -> void: done[0] = true; done[1] = r; done[2] = c)
			while not done[0]:
				var n := h.get_body_size(); if n <= 0: n = known
				progress = clampf(h.get_downloaded_bytes() / float(maxi(1, n if n > 0 else 30000000)), 0.0, 1.0); await get_tree().process_frame
			ok = done[1] == HTTPRequest.RESULT_SUCCESS and done[2] == 200; err = "download failed (%d/%d)" % [done[1], done[2]]
		h.queue_free(); if ok: break
		await get_tree().create_timer(0.8 * (attempt + 1)).timeout
	if ok: ok = ProjectSettings.load_resource_pack(file) and has(map); err = "" if ok else "pack could not be opened"
	busy.erase(map); progress = 1.0; return ok
