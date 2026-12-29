class_name Cmd
extends RefCounted
## One tick of player intent. Bots, touch, pads and the network all produce these.
const FIRE := 1; const ADS := 2; const JUMP := 4; const CROUCH := 8; const PRONE := 16; const SPRINT := 32; const RELOAD := 64; const SWAP := 128; const MELEE := 256
const LETHAL := 512; const TACT := 1024; const USE := 2048; const MODE := 4096; const INSPECT := 8192; const HEAL := 16384
var seq := 0
var b := 0
var mx := 0.0
var mz := 0.0      # forward is positive
var yaw := 0.0
var pitch := 0.0
var t := 0.0       # server time the client was looking at, for lag compensation
func copy() -> Cmd:
	var c := Cmd.new(); c.seq = seq; c.b = b; c.mx = mx; c.mz = mz; c.yaw = yaw; c.pitch = pitch; c.t = t; return c
