class_name Pace
extends RefCounted
## Keeps a match smooth. When frames take too long it lowers the resolution and then checks whether that helped. A device held up by something
## else gets its sharp picture back and gives up effects instead, and one that will not go faster whatever happens (battery saver) is left alone.
const LOW := 0.62 ## a softer picture than this is worse than a slower one
var want := 1.0 / 60.0 ## seconds a frame may take
var scale := 1.0 ## share of the resolution the player chose
var tier := 0 ## quality level, 0 to 3. the owner reads both after every step
var rest := false ## nothing left to try in this match
var _sum := 0.0; var _n := 0; var _worst := 0.0; var _calm := 1.0; var _was := 1.0; var _sharp := 1.0; var _before := 0.0; var _trial := ""; var _vain := 0; var _good := 0.0; var _ceil := 1.01; var _patience := 5.0; var _first := 0; var _tier_vain := 0; var _slow := 0.0
static var _limit := 0.0 ## frame time this device would not go below, whatever was tried
func start(frame: float, level: int, known: float) -> void: want = frame; tier = level; _first = level; scale = clampf(known, LOW, 1.0); _sharp = scale; _calm = 1.0; rest = false; _trial = ""; _vain = 0; _tier_vain = 0; _slow = 0.0; _ceil = 1.01; _good = 0.0; if _limit > 0.0: rest = true
## the player picked another level: judge it afresh
func chosen(level: int) -> void: if level != tier: start(want, level, 1.0)
## one frame has passed. true when scale or tier changed
func step(dt: float) -> bool:
	if _calm > 0.0: _calm -= minf(dt, 0.1); return false # the frames right after a change say nothing
	_sum += dt; _n += 1; _worst = maxf(_worst, dt); if _sum < 0.8 or _n < 12: return false
	var avg := (_sum - _worst) / (_n - 1); var span := _sum; _sum = 0.0; _n = 0; _worst = 0.0 # a single hitch is not a slow device
	if avg <= want * 1.14: return _smooth(span)
	_good = 0.0; if rest: if _limit > 0.0 and avg > _limit * 1.2: rest = false; _limit = 0.0
	if rest: return false
	if _trial == "" and _slow == 0.0: _slow = avg
	match _trial:
		"up": _ceil = scale - 0.01; _patience = minf(_patience * 2.0, 60.0); _trial = ""; return _use(_was) # that was too much, do not try it again soon
		"res": _vain = _vain + 1 if (_before - avg) / _before < 0.25 * (1.0 - pow(scale / _was, 2.0)) else 0; if _vain == 0: _sharp = scale
		"tier": if (_before - avg) / _before < 0.06: _tier_vain += 1; if _tier_vain >= 2 or tier == 0: return _give_up(avg)
	if _trial == "res" and (_vain >= 2 or (_vain == 1 and scale <= LOW)): # fewer pixels made no difference
		_vain = 0; if tier == 0: return _give_up(avg)
		return _drop(avg, _sharp)
	if scale <= LOW: return _drop(avg, scale) if tier > 0 else _stop()
	_trial = "res"; _before = avg; _was = scale; return _use(maxf(LOW, scale * clampf(sqrt(want / avg), 0.80, 0.94)))
func _smooth(span: float) -> bool:
	_good += span; if _trial != "up": _sharp = scale
	_vain = 0; _tier_vain = 0; _slow = 0.0; if _trial != "up" or _good > 3.0: _trial = ""
	if scale >= 1.0 or _good < _patience or scale + 0.06 >= _ceil: return false
	_good = 0.0; _was = scale; _trial = "up"; return _use(minf(1.0, scale + 0.06))
func _use(s: float) -> bool: var same := is_equal_approx(s, scale); scale = s; _calm = 0.4; return not same
func _drop(avg: float, s: float) -> bool: _trial = "tier"; _before = avg; tier -= 1; _ceil = 1.01; _use(s); _calm = 0.9; return true
func _stop() -> bool: rest = true; return false
## neither pixels nor effects are the cause: put everything back, unless giving them up bought something after all
func _give_up(avg: float) -> bool:
	rest = true; if avg < _slow * 0.9: return false
	_limit = avg; tier = _first; _use(1.0); return true
func settled() -> bool: return rest or _good > 2.5
