class_name NetLink
extends RefCounted
## Byte pipe between a host and its clients. Peer 1 is always the host. Wraps any MultiplayerPeer; other transports subclass it.
signal joined(peer: int)
signal left(peer: int)
signal opened
signal failed(why: String)
var peer: MultiplayerPeer; var host := false; var ready_ := false; var bytes_in := 0; var bytes_out := 0; var t0 := 0; var label := ""; var held: Array = []; var there := {}; static var sim := Vector3.ZERO     # test only: one way delay s, jitter s, loss 0..1
static func serve(kind: String, port: int, maxp := 64) -> NetLink:
	var l := NetLink.new(); l.host = true; l.label = kind; var e := FAILED
	if kind == "ws": var w := WebSocketMultiplayerPeer.new(); w.inbound_buffer_size = 1 << 17; w.outbound_buffer_size = 1 << 19; w.max_queued_packets = 2048; e = w.create_server(port); l.peer = w
	else: var n := ENetMultiplayerPeer.new(); e = n.create_server(port, maxp, 2); l.peer = n
	if e != OK: push_error("cannot listen on %s port %d (%s)" % [kind, port, error_string(e)]); return null
	l._wire(); l.ready_ = true; return l
static func dial(url: String) -> NetLink:
	## ws://host:port, wss://host/path or udp://host:port
	var l := NetLink.new(); l.t0 = Time.get_ticks_msec(); var e := FAILED
	if url.begins_with("udp://"): var hp := url.substr(6).split(":"); var n := ENetMultiplayerPeer.new(); e = n.create_client(hp[0], int(hp[1]) if hp.size() > 1 else 8910, 2); l.peer = n; l.label = "udp"
	else: var w := WebSocketMultiplayerPeer.new(); w.inbound_buffer_size = 1 << 19; w.outbound_buffer_size = 1 << 17; w.max_queued_packets = 4096; e = w.create_client(url); l.peer = w; l.label = "ws"
	if e != OK: return null
	l._wire(); return l
# the engine reports peers from inside its own poll(). Reacting there could free the connection while it is still running, so note them and act afterwards
var events: Array = []
func _wire() -> void:
	var ev := events; peer.peer_connected.connect(func(p: int) -> void: ev.append([p, true])); peer.peer_disconnected.connect(func(p: int) -> void: ev.append([p, false]))
func poll() -> void:
	if peer == null: return
	var q := peer; q.poll()
	while events.size():
		var e: Array = events.pop_front()
		if e[1]: there[e[0]] = true; joined.emit(e[0])
		else: there.erase(e[0]); left.emit(e[0])
		if peer == null: events.clear(); return
	if host: return
	var s := q.get_connection_status()
	if not ready_ and s == MultiplayerPeer.CONNECTION_CONNECTED: ready_ = true; opened.emit()
	elif not ready_ and (s == MultiplayerPeer.CONNECTION_DISCONNECTED or Time.get_ticks_msec() - t0 > 9000): peer = null; failed.emit("no answer")
	elif ready_ and s == MultiplayerPeer.CONNECTION_DISCONNECTED: peer = null; left.emit(1)
func send(to: int, b: PackedByteArray, reliable := true) -> void:
	if peer == null or not ready_ or host and not there.has(to): return
	peer.set_target_peer(to); peer.transfer_mode = MultiplayerPeer.TRANSFER_MODE_RELIABLE if reliable else MultiplayerPeer.TRANSFER_MODE_UNRELIABLE; peer.transfer_channel = 0; if peer.put_packet(b) == OK: bytes_out += b.size()
func take() -> Array:
	var o: Array = []; if peer == null: return o
	while peer.get_available_packet_count() > 0:
		var f := peer.get_packet_peer(); var rel := peer.get_packet_mode() == MultiplayerPeer.TRANSFER_MODE_RELIABLE; var b := peer.get_packet(); bytes_in += b.size()
		if sim == Vector3.ZERO: o.append([f, b])
		elif rel or randf() > sim.z: held.append([Time.get_ticks_msec() * 0.001 + sim.x * 2.0 + randf() * sim.y, f, b, rel])
	if held.size():
		var now := Time.get_ticks_msec() * 0.001; var keep: Array = []; var block := false
		for q in held:
			if q[0] <= now and not (q[3] and block): o.append([q[1], q[2]])
			else: keep.append(q); block = block or q[3]
		held = keep
	return o
func kick(p: int) -> void: if peer and there.has(p): peer.disconnect_peer(p)
func close() -> void: if peer: peer.close(); peer = null
