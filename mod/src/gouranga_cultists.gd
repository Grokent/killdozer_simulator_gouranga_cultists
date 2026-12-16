extends RefCounted
## Gouranga cultist processions: single-file lines of cultists that march along the
## sidewalk graph.  Running over every member of one procession with a vehicle
## awards the GTA-style "Gouranga!" bonus.  XP for the bonus is opt-in via
## user://gouranga_cultists.cfg (grant_xp = true) and off by default.

const Body := preload("res://src/person_body.gd")
const Audio := preload("res://src/audio.gd")
const RunStats := preload("res://src/game/run_stats.gd")

const ST_WALK := 1
const ST_DOWN := 7
const ST_DEAD := 8

const GOURANGA_XP := 250.0
const CONFIG_PATH := "user://gouranga_cultists.cfg"
const RUNOVER_KINDS := ["dozer", "car", "runover", "endo"]

const SPAWN_MIN := 50.0
const SPAWN_MAX := 180.0
const FIRST_SPAWN := 8.0
const MAX_ACTIVE := 2
const MAX_AGE := 130.0
const MAX_EXTENDS := 7
const DESPAWN_RADIUS := 1380.0
const EXTEND_AHEAD := 190.0
const MEMBERS_MIN := 6
const MEMBERS_MAX := 9

class Procession:
	var id := 0
	var members: Array = []
	var total := 0
	var dead_count := 0
	var bad := false
	var rewarded := false
	var done := false
	var leader_s := 0.0
	var spacing := 14.0
	var speed := 11.0
	var pts := PackedVector2Array()
	var cum := PackedFloat64Array()
	var length := 0.0
	var end_node := -1
	var ext := 0
	var age := 0.0
	var chant_t := 0.0
	var clink_t := 0.0
	var last_pos := Vector2.ZERO

var people
var rng := RandomNumberGenerator.new()
var _procs: Array = []
var _next_proc_id := 0
var _spawn_t := FIRST_SPAWN
static var _config_loaded := false
static var _config_grant_xp := false


static func config_path() -> String:
	var override := OS.get_environment("KD_GOURANGA_CONFIG")
	if override != "":
		return override
	return CONFIG_PATH


static func reload_config() -> void:
	_config_loaded = false
	_config_grant_xp = false


static func ensure_config() -> bool:
	return grant_xp()


static func grant_xp() -> bool:
	if not _config_loaded:
		_load_config()
	return _config_grant_xp


static func _load_config() -> void:
	_config_loaded = true
	_config_grant_xp = false
	var path := config_path()
	if not FileAccess.file_exists(path):
		_write_default_config(path)
		return
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		push_warning("[gouranga_cultists] could not read %s; XP stays disabled" % path)
		return
	_config_grant_xp = bool(cfg.get_value("options", "grant_xp", false))


static func _write_default_config(path: String) -> void:
	var global := ProjectSettings.globalize_path(path)
	var folder := global.get_base_dir()
	if folder != "" and not DirAccess.dir_exists_absolute(folder):
		DirAccess.make_dir_recursive_absolute(folder)
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_warning("[gouranga_cultists] could not create %s; XP stays disabled" % path)
		return
	f.store_string("; Killdozer Simulator - Gouranga Cultists options\n; Set grant_xp = true to award bonus XP for flattening an entire procession.\n[options]\n\ngrant_xp = false\n")
	f.close()
	print("[gouranga_cultists] created default config at %s (grant_xp = false)" % global)


func _init(owner_people = null) -> void:
	grant_xp()
	people = owner_people
	rng.randomize()


func step(delta: float) -> void:
	if people == null or not is_instance_valid(people):
		return
	if not people.is_inside_tree():
		return
	var dozer = people._dozer
	if dozer == null or not is_instance_valid(dozer):
		return
	var dz: Vector2 = dozer.global_position
	for proc in _procs.duplicate():
		_step_proc(proc, delta, dz)
	var can_spawn := true
	var game = _game()
	if game != null:
		var st: int = int(game.get("state"))
		# State.PLAYING == 0, State.INTRO == 6
		if st != 0 and st != 6:
			can_spawn = false
	if can_spawn:
		_spawn_t -= delta
		if _spawn_t <= 0.0:
			_spawn_t = rng.randf_range(SPAWN_MIN, SPAWN_MAX)
			if _procs.size() < MAX_ACTIVE:
				_try_spawn(dz)


## Pop a procession immediately (handy for tests and scripted events).
func spawn_now() -> bool:
	if people == null or not is_instance_valid(people):
		return false
	var dozer = people._dozer
	if dozer == null or not is_instance_valid(dozer):
		return false
	return _try_spawn(dozer.global_position)


## Called from people._die for every person that dies.
func person_died(p, kind: String) -> void:
	for proc in _procs:
		if not proc.members.has(p):
			continue
		proc.dead_count += 1
		RunStats.add("monks_enlightened", 1.0, p.pos)
		if not (kind in RUNOVER_KINDS):
			proc.bad = true
		if proc.dead_count >= proc.total:
			if not proc.bad and not proc.rewarded:
				_award(proc, p.pos)
			elif proc.bad:
				print("[gouranga_cultists] procession #%d wiped out, but not all by runover (%s) - no Gouranga" % [proc.id, kind])
			_drop_proc(proc, false)
		return


func _game():
	if people == null or not is_instance_valid(people) or not people.is_inside_tree():
		return null
	return people.get_tree().get_first_node_in_group("game")


func _award(proc: Procession, pos: Vector2) -> void:
	proc.rewarded = true
	var at := pos
	if not at.is_finite():
		at = proc.last_pos
	var xp := GOURANGA_XP if grant_xp() else 0.0
	RunStats.event("gouranga", at, 1.0, xp)
	Audio.play("gouranga", at, 1.0)
	var game = _game()
	if game != null:
		var hud = game.get("hud")
		if hud != null and is_instance_valid(hud):
			if hud.has_method("gouranga"):
				var sub := "ENTIRE PROCESSION FLATTENED"
				if xp > 0.0:
					sub += "  +%d XP" % int(xp)
				hud.call("gouranga", "GOURANGA!", sub, 3.8)
			if hud.has_method("alert"):
				hud.call("alert", "gouranga", "GOURANGA!", "good", 5.0)
			if hud.has_method("popup"):
				hud.call("popup", at, "GOURANGA!", Color(1.0, 0.78, 0.12), 26)
	var xp_trace := " (+%d XP)" % int(xp) if xp > 0.0 else ""
	print("[gouranga_cultists] GOURANGA! %d-member procession flattened%s" % [proc.total, xp_trace])


func _drop_proc(proc: Procession, release_alive: bool) -> void:
	if release_alive:
		for p in proc.members:
			if p == null:
				continue
			if p.state != ST_DEAD:
				if people.people.has(p):
					people.release(p)
	proc.done = true
	_procs.erase(proc)


func _step_proc(proc: Procession, delta: float, dz: Vector2) -> void:
	proc.age += delta
	# A living member that vanished (e.g. dropped far away by crowd culling) breaks the line.
	for p in proc.members:
		if p.state == ST_DEAD:
			continue
		if not people.people.has(p):
			_drop_proc(proc, true)
			return
	proc.leader_s += proc.speed * delta
	var guard := 0
	while proc.length - proc.leader_s < EXTEND_AHEAD and proc.ext < MAX_EXTENDS and guard < 4:
		guard += 1
		if not _extend(proc):
			break
	var any_alive := false
	for i in proc.members.size():
		var p = proc.members[i]
		if p.state == ST_DEAD:
			continue
		any_alive = true
		if p.rag != null or p.stagger > 0.0 or p.state >= ST_DOWN:
			continue
		var s: float = proc.leader_s - float(i) * proc.spacing
		var smp := _sample(proc, maxf(s, 0.0), p.cultist_idx)
		p.cultist_idx = int(smp[2])
		p.pos = smp[0]
		proc.last_pos = p.pos
		var head: float = smp[1]
		var turn := wrapf(head - p.heading, -PI, PI)
		p.heading = wrapf(p.heading + clampf(turn, -8.0 * delta, 8.0 * delta), -PI, PI)
		p.speed = proc.speed
		p.want = proc.speed
		p.gait = Body.Gait.WALK
		p.blend = move_toward(p.blend, 1.0, delta * 4.0)
		var h: float = float(p.look["height"])
		var walk: float = maxf(float(p.look["walk"]), 0.1)
		var stride: float = h * 0.5 * (0.85 + 0.15 * clampf(proc.speed / walk, 0.5, 1.5))
		p.phase = fposmod(p.phase + proc.speed * delta / maxf(stride, 0.01), 1.0)
		p.state = ST_WALK
		p.dummy = true
		p.cultist = true
		p.gesture = Body.Gesture.NONE
		p.look_dir = Vector2.ZERO
	if not any_alive:
		_drop_proc(proc, false)
		return
	# Chanting and cymbals while the line is near the player.
	var near_any := false
	for p in proc.members:
		if p.state == ST_DEAD:
			continue
		if p.pos.distance_squared_to(dz) < 1250.0 * 1250.0:
			near_any = true
			break
	if near_any:
		proc.chant_t -= delta
		if proc.chant_t <= 0.0:
			proc.chant_t = rng.randf_range(6.5, 10.0)
			var at := proc.last_pos
			for p in proc.members:
				if p.state != ST_DEAD and p.rag == null:
					at = p.pos
					break
			Audio.play("cultist_chant", at, 0.62)
		proc.clink_t -= delta
		if proc.clink_t <= 0.0:
			proc.clink_t = rng.randf_range(0.70, 0.95)
			var live: Array = []
			for p in proc.members:
				if p.state != ST_DEAD and p.rag == null:
					live.append(p)
			if not live.is_empty():
				var q = live[rng.randi() % live.size()]
				Audio.play("kartal", q.pos, 0.36, rng.randf_range(0.94, 1.06))
	# Despawn gracefully if the line wanders away or overstays.
	var leader_pos: Vector2 = _point_at(proc, proc.leader_s)
	if leader_pos.distance_squared_to(dz) > DESPAWN_RADIUS * DESPAWN_RADIUS \
			or proc.age > MAX_AGE or (proc.leader_s >= proc.length - 1.0 and proc.ext >= MAX_EXTENDS):
		_drop_proc(proc, true)


func _extend(proc: Procession) -> bool:
	var net = people.net
	if net == null or proc.pts.is_empty():
		return false
	if net.astar.get_point_count() == 0:
		return false
	var dz: Vector2 = people._dozer.global_position
	var last: Vector2 = proc.pts[proc.pts.size() - 1]
	var from: int = net.nearest(last)
	if from < 0 or not net.astar.has_point(from):
		return false
	var chosen := PackedVector2Array()
	for attempt in 12:
		var goal: int = -1
		if attempt < 8:
			goal = net.random_point(dz, 120.0, 950.0, rng)
		else:
			goal = net.random_point(last, 260.0, 850.0, rng)
		if goal < 0 or goal == from or not net.astar.has_point(goal):
			continue
		var r = net.route(from, goal)
		var pts: PackedVector2Array = r[0]
		if pts.size() < 2:
			continue
		var length := _points_len(pts)
		if pts[pts.size() - 1].distance_to(last) < 110.0 and attempt < 11:
			continue
		if length < 80.0 and attempt < 11:
			continue
		chosen = pts
		break
	if chosen.is_empty():
		# Fallback: pick any reachable node in the live AStar graph.
		var ids: PackedInt64Array = net.astar.get_point_ids()
		if ids.is_empty():
			return false
		for attempt in 14:
			var goal2: int = int(ids[rng.randi() % ids.size()])
			if goal2 == from or not net.astar.has_point(goal2):
				continue
			var r2 = net.route(from, goal2)
			var pts2: PackedVector2Array = r2[0]
			if pts2.size() < 2:
				continue
			if pts2[pts2.size() - 1].distance_to(last) < 110.0:
				continue
			if _points_len(pts2) < 80.0:
				continue
			chosen = pts2
			break
	if chosen.is_empty():
		return false
	var before := proc.length
	_append_pts(proc, chosen)
	if proc.length <= before + 1.0:
		return false
	proc.ext += 1
	return true


func _try_spawn(dz: Vector2) -> bool:
	var net = people.net
	if net == null or people.people == null:
		return false
	if net.astar.get_point_count() < 16:
		return false
	var best_score := INF
	var best_pts := PackedVector2Array()
	var best_end := -1
	var attempts := 0
	for a_try in 18:
		var a: int = net.random_point(dz, 480.0, 880.0, rng)
		if a < 0 or not net.astar.has_point(a) or net._crossing.has(a):
			continue
		var pa: Vector2 = net.astar.get_point_position(a)
		var da := pa.distance_to(dz)
		if da < 380.0 or da > 980.0:
			continue
		attempts += 1
		for b_try in 5:
			var b: int
			if b_try < 3:
				b = net.random_point(dz, 120.0, 600.0, rng)
			else:
				var opp: Vector2 = dz + (dz - pa).normalized() * rng.randf_range(180.0, 460.0)
				b = net.nearest(opp)
			if b < 0 or b == a or not net.astar.has_point(b) or net._crossing.has(b):
				continue
			var r = net.route(a, b)
			var pts: PackedVector2Array = r[0]
			if pts.size() < 5:
				continue
			var length := _points_len(pts)
			if length < 420.0:
				continue
			var near := INF
			for q in pts:
				var dq := q.distance_squared_to(dz)
				if dq < near:
					near = dq
			near = sqrt(near)
			var score := near + length * 0.04
			if length > 1500.0:
				score += (length - 1500.0) * 0.12
			if near > 450.0:
				score += (near - 450.0) * 0.6
			if score < best_score:
				best_score = score
				best_pts = pts
				best_end = b
			if near < 160.0 and length >= 450.0 and length <= 1400.0:
				break
		if best_score < 120.0:
			break
		if attempts >= 10 and best_end >= 0 and best_score < 350.0:
			break
	if best_end < 0 or best_pts.size() < 3:
		for attempt in 16:
			var a2: int = net.random_point(dz, 320.0, 900.0, rng)
			var b2: int = net.random_point(dz, 150.0, 800.0, rng)
			if a2 < 0 or b2 < 0 or a2 == b2:
				continue
			if not net.astar.has_point(a2) or not net.astar.has_point(b2):
				continue
			if net._crossing.has(a2) or net._crossing.has(b2):
				continue
			var r2 = net.route(a2, b2)
			var pts2: PackedVector2Array = r2[0]
			if pts2.size() < 4:
				continue
			var len2 := _points_len(pts2)
			if len2 < 260.0:
				continue
			var near2 := INF
			for q in pts2:
				var dq2 := q.distance_squared_to(dz)
				if dq2 < near2:
					near2 = dq2
			var sc2 := sqrt(near2) + len2 * 0.03
			if sc2 < best_score:
				best_score = sc2
				best_pts = pts2
				best_end = b2
	if best_end < 0 or best_pts.size() < 3:
		return false
	var proc := Procession.new()
	_next_proc_id += 1
	proc.id = _next_proc_id
	proc.end_node = best_end
	_append_pts(proc, best_pts)
	if proc.length < 80.0:
		return false
	var n := rng.randi_range(MEMBERS_MIN, MEMBERS_MAX)
	proc.spacing = rng.randf_range(13.5, 15.0)
	proc.speed = rng.randf_range(10.2, 12.0)
	var lead_s := float(n - 1) * proc.spacing + 6.0
	if proc.length < lead_s + 40.0:
		n = maxi(3, int((proc.length - 30.0) / proc.spacing) + 1)
		lead_s = float(n - 1) * proc.spacing + 6.0
		if proc.length < lead_s + 10.0:
			lead_s = maxf(proc.length - 20.0, 0.0)
	proc.leader_s = minf(lead_s, maxf(proc.length - 16.0, 0.0))
	proc.total = n
	for i in n:
		var s_i: float = maxf(proc.leader_s - float(i) * proc.spacing, 0.0)
		var smp := _sample(proc, s_i, 0)
		var p = _make_member(proc, i, smp[0], smp[1])
		p.cultist_idx = int(smp[2])
		proc.members.append(p)
	proc.last_pos = proc.members[0].pos
	proc.chant_t = rng.randf_range(0.4, 1.8)
	proc.clink_t = 0.35
	_procs.append(proc)
	print("[gouranga_cultists] procession #%d spawned near %s: %d walkers, %.0f px route" % [proc.id, str(dz.round()), n, proc.length])
	return true


func _make_member(proc: Procession, index: int, at: Vector2, heading: float):
	var lrng := RandomNumberGenerator.new()
	lrng.seed = rng.randi()
	var p = people._new_person(null)
	p.look = Body.make_look(lrng, "gouranga_cultist", false)
	p.look["cultist"] = true
	p.look["cultist_seed"] = lrng.randf_range(0.0, 10.0)
	p.ctx = "gouranga_cultist"
	p.dummy = true
	p.cultist = true
	p.cultist_id = proc.id
	p.cultist_slot = index
	p.state = ST_WALK
	p.pos = at
	p.heading = heading
	p.wait = 1e9
	p.nerve = 1.0
	p.curious = 0.0
	p.gesture = Body.Gesture.NONE
	p.pose_g = Body.Gesture.NONE
	p.look_dir = Vector2.ZERO
	p.speed = proc.speed
	p.want = proc.speed
	p.gait = Body.Gait.WALK
	p.blend = 1.0
	p.phase = fposmod(lrng.randf(), 1.0)
	p.t = lrng.randf_range(0.0, 10.0)
	p.threat = Vector2.INF
	p.task = "cultist"
	p.then = ""
	p.path = PackedVector2Array()
	p.pace = 0.0
	p.hp = 1.0
	people.people.append(p)
	return p


func _append_pts(proc: Procession, src: PackedVector2Array) -> void:
	for q in src:
		if proc.pts.is_empty():
			proc.pts.append(q)
			proc.cum.append(0.0)
			continue
		var last: Vector2 = proc.pts[proc.pts.size() - 1]
		var d := last.distance_to(q)
		if d < 0.5:
			continue
		proc.pts.append(q)
		proc.cum.append(proc.cum[proc.cum.size() - 1] + d)
	if not proc.cum.is_empty():
		proc.length = proc.cum[proc.cum.size() - 1]


func _points_len(src: PackedVector2Array) -> float:
	var total := 0.0
	for i in range(1, src.size()):
		total += src[i - 1].distance_to(src[i])
	return total


func _point_at(proc: Procession, s: float) -> Vector2:
	if proc.pts.is_empty():
		return proc.last_pos
	if proc.pts.size() == 1:
		return proc.pts[0]
	var smp := _sample(proc, s, 0)
	return smp[0]


func _sample(proc: Procession, s: float, from_idx: int) -> Array:
	var n := proc.pts.size()
	if n == 0:
		return [proc.last_pos, 0.0, 0]
	if n == 1:
		return [proc.pts[0], 0.0, 0]
	s = clampf(s, 0.0, proc.length)
	var i: int = clampi(from_idx, 0, n - 2)
	if i > 0 and s < proc.cum[i]:
		i = 0
	while i < n - 2 and proc.cum[i + 1] < s:
		i += 1
	while i > 0 and proc.cum[i] > s:
		i -= 1
	var a: Vector2 = proc.pts[i]
	var b: Vector2 = proc.pts[i + 1]
	var seg: float = proc.cum[i + 1] - proc.cum[i]
	var k: float = clampf((s - proc.cum[i]) / seg, 0.0, 1.0) if seg > 0.0001 else 0.0
	var pos := a.lerp(b, k)
	var dir := b - a
	var heading := dir.angle() if dir.length_squared() > 0.0001 else 0.0
	return [pos, heading, i]
