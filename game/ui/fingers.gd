class_name Fingers
extends RefCounted
## Tells fingers apart in a browser. iPhones number them with huge, often negative values, and with two fingers down the engine
## measures how far one moved from where the other one was. Here every finger gets a small number and its own movement.
var ids := {}; var last := {}
func press(e: InputEventScreenTouch) -> int:
	var n: int = ids.get(e.index, -1)
	if n < 0: n = 0; while last.has(n): n += 1
	ids[e.index] = n; last[n] = e.position; return n
func lift(e: InputEventScreenTouch) -> int: var n: int = ids.get(e.index, -1); ids.erase(e.index); last.erase(n); return n
func find(e: InputEventScreenDrag) -> int: return ids.get(e.index, -1)
## the way this finger went since it was last heard of
func moved(n: int, to: Vector2) -> Vector2: var d: Vector2 = to - last.get(n, to); last[n] = to; return d
func clear() -> void: ids.clear(); last.clear()
