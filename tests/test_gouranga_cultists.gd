extends Node2D
## Headless functional tests for the Gouranga cultist mod (run inside a Godot project
## with the patched scripts).  Exercises looks/rendering, procession spawning and
## movement, death tracking, Gouranga award rules, HUD hooks and recovery paths.

const GourangaCultists := preload("res://src/gouranga_cultists.gd")
const Body := preload("res://src/person_body.gd")
const RunStats := preload("res://src/game/run_stats.gd")
const Audio := preload("res://src/audio.gd")
const Replay := preload("res://src/replay/replay.gd")
const FakePeople := preload("res://tests/fake_people.gd")
const FakeNet := preload("res://tests/fake_net.gd")
const FakeGame := preload("res://tests/fake_game.gd")

class FakeHud:
	extends RefCounted
	var calls: Array = []

	func gouranga(text: String, sub := "", _seconds := 3.8) -> void:
		calls.append(["gouranga", text, sub])

	func alert(id: String, text: String, kind := "warn", _seconds := 3.0) -> void:
		calls.append(["alert", id, text, kind])

	func popup(pos: Vector2, text: String, _color: Color, _size := 15) -> void:
		calls.append(["popup", pos, text])

var fails := 0
var _cfg_path := ""


func check(cond: bool, msg: String) -> void:
	if cond:
		print("PASS: " + msg)
	else:
		fails += 1
		print("FAIL: " + msg)
		push_error("FAIL: " + msg)


func _ready() -> void:
	_cfg_path = ProjectSettings.globalize_path("user://test_gouranga_cultists.cfg")
	DirAccess.remove_absolute(_cfg_path)
	OS.set_environment("KD_GOURANGA_CONFIG", "user://test_gouranga_cultists.cfg")
	GourangaCultists.reload_config()
	test_look_and_art()
	test_manifest()
	test_casualties_screen()
	setup_run_stats()
	var fp := FakePeople.new()
	fp.name = "FakePeople"
	add_child(fp)
	var dozer := Node2D.new()
	dozer.name = "FakeDozer"
	fp.add_child(dozer)
	dozer.position = Vector2.ZERO
	fp._dozer = dozer
	fp.net = FakeNet.new()
	var game := FakeGame.new()
	game.name = "FakeGame"
	var hud := FakeHud.new()
	game.hud = hud
	add_child(game)
	game.add_to_group("game")
	var hk = GourangaCultists.new(fp)
	fp._cultists = hk
	hk.rng.seed = 424242
	test_procession(hk, fp, dozer)
	test_config_default()
	test_gouranga_award(hk, fp, hud)
	test_gouranga_award_enabled(hk, fp, hud)
	test_mixed_death_no_award(hk, fp)
	test_broken_procession(hk, fp)
	test_spawn_timer(hk, fp)
	if FileAccess.file_exists(_cfg_path):
		DirAccess.remove_absolute(_cfg_path)
	OS.set_environment("KD_GOURANGA_CONFIG", "")
	print("TEST RESULT: %s (%d failures)" % ["PASS" if fails == 0 else "FAIL", fails])
	get_tree().quit(0 if fails == 0 else 1)


func test_config_default() -> void:
	check(not GourangaCultists.grant_xp(), "grant_xp defaults to false")
	check(FileAccess.file_exists(_cfg_path), "default gouranga config is created")
	var text := FileAccess.get_file_as_string(_cfg_path)
	check(text.contains("[options]") and text.contains("grant_xp = false"), "default config documents options disabled")


func setup_run_stats() -> void:
	RunStats.reset()
	RunStats.active = true
	RunStats.maker = false
	RunStats.idle = false
	RunStats.unpaid = false
	Replay.playing = false
	Replay.recording = false


func test_look_and_art() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 777
	var saffron := 0
	var cream := 0
	var women := 0
	var ok := true
	for i in 60:
		var look: Dictionary = Body.make_look(rng, "gouranga_cultist", false)
		if not look.has("cultist") or look["hat"] != "" or look["hair_style"] != "bald" or look["legs"] != "skirt":
			ok = false
			print("bad look: ", look)
			break
		if look["female"]:
			women += 1
		var top: Color = look["top"]
		if top.r > 0.6 and top.g > 0.2 and top.g < 0.65 and top.b < 0.25:
			saffron += 1
		elif top.r > 0.7 and top.g > 0.7 and top.b > 0.6:
			cream += 1
	check(ok, "gouranga_cultist look has cultist flag, bald head, skirt/dhoti, no hat")
	check(saffron > 5 and cream > 5, "robes vary between saffron and cream/white (%d saffron, %d cream)" % [saffron, cream])
	check(women > 5 and women < 55, "some female cultists appear (%d/60)" % women)

	# Pose, animation and gear overlay geometry.
	var look2: Dictionary = Body.make_look(rng, "gouranga_cultist", true)
	var joints := PackedVector3Array()
	Body.pose(look2, Vector2(10, 20), 0.4, Body.Gait.WALK, 0.3, 1.0, 1.2, Body.Gesture.NONE, Vector2.ZERO, joints)
	check(joints.size() == Body.JOINTS and joints[Body.J.HEAD].z > 0.0, "Body.pose produces joints for Gouranga cultist look")
	var before := joints.duplicate()
	Body.cultist(look2, 0.4, 1.2, joints)
	var moved := false
	for i in Body.JOINTS:
		if joints[i].distance_to(before[i]) > 0.001:
			moved = true
			break
	check(moved, "Body.cultist animates cymbal-clashing arms and sway")
	check((joints[Body.J.HAND_L] - joints[Body.J.HEAD]).length() > 0.0, "Gouranga cultist hand joints are valid after animation")

	var pts := PackedVector2Array()
	var cols := PackedColorArray()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	Body.gear(look2, joints, 0.4, false, pts, cols, uvs, idx, Color.WHITE, 0.0, 0.0, 0.0)
	check(pts.size() >= 40 and idx.size() >= 60, "Gouranga cultist gear draws shikha, tilak and hand cymbals (pts=%d idx=%d)" % [pts.size(), idx.size()])
	var gold_seen := false
	for c in cols:
		if c.r > 0.8 and c.g > 0.5 and c.b < 0.35:
			gold_seen = true
			break
	check(gold_seen, "Gouranga cultist gear includes golden cymbal colours")

	# Full body emit path (native or GDScript fallback) still works with the new look.
	var p2 := PackedVector2Array()
	var c2 := PackedColorArray()
	var u2 := PackedVector2Array()
	var i2 := PackedInt32Array()
	Body.emit(look2, joints, 0.4, false, p2, c2, u2, i2, Color.WHITE, 0.0, 0, 0.0, 0.0)
	check(p2.size() > 0 and i2.size() > 0, "Body.emit renders Gouranga cultist body (native or GD fallback): pts=%d" % p2.size())


func test_manifest() -> void:
	check(Audio.EVENTS.has("cultist_chant") and Audio.EVENTS.has("kartal") and Audio.EVENTS.has("gouranga"), "Audio.EVENTS contains mod sound events")
	check(FileAccess.file_exists("res://assets/sounds/cultist_chant.ogg"), "cultist_chant.ogg exists")
	check(FileAccess.file_exists("res://assets/sounds/kartal.ogg"), "kartal.ogg exists")
	check(FileAccess.file_exists("res://assets/sounds/gouranga.ogg"), "gouranga.ogg exists")
	var js := JSON.new()
	var parsed := js.parse(FileAccess.get_file_as_string("res://assets/sounds/sounds.json")) == OK
	var events: Dictionary = js.data.get("events", {}) if parsed and js.data is Dictionary else {}
	check(parsed and events.has("cultist_chant") and events.has("kartal") and events.has("gouranga"), "sounds.json manifest registers new events")
	check(float(RunStats.XP.get("gouranga", 0.0)) == 250.0 and ("gouranga" in RunStats.XP_KEYS), "RunStats knows Gouranga XP bonus (250) and popup key")
	check(GourangaCultists.GOURANGA_XP == 250.0, "Gouranga bonus constant tuned to 250 XP")
	check(GourangaCultists.SPAWN_MIN == 50.0 and GourangaCultists.SPAWN_MAX == 180.0 and GourangaCultists.FIRST_SPAWN == 8.0 and GourangaCultists.MAX_ACTIVE == 2, "Gouranga cultist spawn cadence relaxed")


func test_casualties_screen() -> void:
	var GO = load("res://src/game/game_over.gd")
	var cols: Array = GO.columns({"counts": {"monks_enlightened": 7.0, "cyclists_killed": 1.0, "dogs_killed": 2.0}}, false)
	var col_a: String = String(cols[0]) if not cols.is_empty() else ""
	var found := false
	var val_ok := false
	for line in col_a.split("\n"):
		if line.contains("Monks enlightened"):
			found = true
			if line.contains("7"):
				val_ok = true
	check(found and val_ok, "Casualties breakdown lists 'Monks enlightened' with its count")


func _spawn(hk, fp) -> Variant:
	var before: int = fp.people.size()
	var ok: bool = hk.spawn_now()
	check(ok, "spawn_now returns true")
	check(hk._procs.size() == 1, "one procession active after spawn")
	if hk._procs.is_empty():
		return null
	var proc = hk._procs[0]
	check(proc.total == proc.members.size() and proc.total >= 6 and proc.total <= 9, "procession has %d members (6..9)" % proc.total)
	check(fp.people.size() == before + proc.total, "all members enlisted in people array")
	var good := true
	for m in proc.members:
		if not m.cultist or not m.dummy or m.state != 1 or not m.look.has("cultist") or m.ctx != "gouranga_cultist":
			good = false
			break
	check(good, "members are dummy Gouranga cultist walkers with cultist look")
	var spacing_ok := true
	for i in range(1, proc.total):
		var d: float = proc.members[i].pos.distance_to(proc.members[i - 1].pos)
		if d < proc.spacing * 0.72 or d > proc.spacing * 1.25:
			spacing_ok = false
			print("  spacing fail i=%d d=%.2f spacing=%.2f" % [i, d, proc.spacing])
			break
	check(spacing_ok, "members start in single file at ~%.1f px spacing" % proc.spacing)
	return proc


func test_procession(hk, fp, dozer) -> void:
	var proc = _spawn(hk, fp)
	if proc == null:
		return
	var n: int = proc.total
	var spacing: float = proc.spacing
	var speed: float = proc.speed
	var s0: float = proc.leader_s
	var old_pos: Array = []
	for m in proc.members:
		old_pos.append(m.pos)
	# Step half a second.
	for _i in 30:
		hk.step(1.0 / 60.0)
	var progress: float = proc.leader_s - s0
	check(absf(progress - speed * 0.5) < 0.2, "leader advances at walking pace (%.2f px in 0.5s, expected %.2f)" % [progress, speed * 0.5])
	var all_moved := true
	for i in n:
		var d: float = proc.members[i].pos.distance_to(old_pos[i])
		if d < speed * 0.5 * 0.45:
			all_moved = false
	check(all_moved, "every cultist walked forward along the route")
	var spacing_ok := true
	var no_overlap := true
	for i in range(1, n):
		var d: float = proc.members[i].pos.distance_to(proc.members[i - 1].pos)
		if d < spacing * 0.65 or d > spacing * 1.3:
			spacing_ok = false
		if d < 6.0:
			no_overlap = false
	check(spacing_ok and no_overlap, "members maintain single-file spacing while walking")
	var facing_ok := true
	for i in n:
		var m = proc.members[i]
		var fwd: Vector2 = Vector2.from_angle(m.heading)
		if i > 0:
			var delta: Vector2 = proc.members[i - 1].pos - m.pos
			if delta.length() > 0.1 and delta.normalized().dot(fwd) < 0.1:
				facing_ok = false
	check(facing_ok, "each cultist follows the one ahead (heading/facing along line)")

	# Downed/ragdolled member is skipped without breaking the others.
	var idx := 2 if n > 2 else 0
	var down = proc.members[idx]
	down.rag = RefCounted.new()
	var down_pos: Vector2 = down.pos
	var other = proc.members[0]
	var other_pos: Vector2 = other.pos
	hk.step(1.0 / 60.0)
	check(down.pos.distance_to(down_pos) < 0.01, "ragdolled cultist is not teleported by manager")
	check(other.pos.distance_to(other_pos) > 0.05, "remaining cultists keep marching while one is down")
	down.rag = null
	hk.step(1.0 / 60.0)
	check(down.pos.distance_to(down_pos) > 0.15, "cultist resumes walking slot after recovery")
	# Leave this procession at full health for award test.


func test_gouranga_award(hk, fp, hud) -> void:
	check(hk._procs.size() == 1, "procession still active before award test")
	if hk._procs.is_empty():
		return
	hud.calls.clear()
	var proc = hk._procs[0]
	var n: int = proc.total
	var xp0: float = RunStats.xp_total
	var pts0: float = RunStats.points
	var counts0: float = RunStats.n("gouranga")
	var monks0: float = RunStats.n("monks_enlightened")
	var kinds := ["dozer", "car", "runover", "endo"]
	for i in n:
		var m = proc.members[i]
		fp.kill(m, String(kinds[i % kinds.size()]))
		if i < n - 1:
			if proc.rewarded or RunStats.n("gouranga") != counts0:
				check(false, "no Gouranga before the whole procession is down")
			check(not m.cultist or m.state == 8, "dead cultist marked DEAD")
	check(proc.rewarded, "Gouranga awarded when whole procession is run over")
	check(RunStats.n("gouranga") == counts0 + 1.0, "RunStats event 'gouranga' incremented")
	check(RunStats.n("monks_enlightened") == monks0 + float(n), "every flattened cultist increments 'monks_enlightened' (%d)" % n)
	check(absf(RunStats.xp_total - xp0) < 0.01, "default disabled Gouranga grants no XP (got %.1f)" % (RunStats.xp_total - xp0))
	check(absf(RunStats.points - pts0) < 0.01, "default disabled Gouranga adds no points")
	check(hk._procs.is_empty(), "completed procession removed from active list")
	check(fp.released == 0, "dead cultists are left in the world (not released)")
	var got_banner := false
	var got_sub := false
	var got_alert := false
	var got_popup := false
	for c in hud.calls:
		if c[0] == "gouranga" and c[1] == "GOURANGA!":
			got_banner = true
			if String(c[2]).contains("ENTIRE PROCESSION FLATTENED") and not String(c[2]).contains("XP"):
				got_sub = true
		if c[0] == "alert" and c[1] == "gouranga" and c[2] == "GOURANGA!":
			got_alert = true
		if c[0] == "popup" and c[2] == "GOURANGA!":
			got_popup = true
	check(got_banner and got_alert and got_popup, "disabled Gouranga still triggers HUD banner, alert and world popup")
	check(got_sub, "disabled Gouranga banner subtitle omits XP")


func test_gouranga_award_enabled(hk, fp, hud) -> void:
	var proc = _spawn(hk, fp)
	if proc == null:
		return
	var f := FileAccess.open(_cfg_path, FileAccess.WRITE)
	if f == null:
		check(false, "could not write test config")
		return
	f.store_string("[options]\n\ngrant_xp = true\n")
	f.close()
	GourangaCultists.reload_config()
	check(GourangaCultists.grant_xp(), "grant_xp = true enables Gouranga XP")
	hud.calls.clear()
	var n: int = proc.total
	var xp0: float = RunStats.xp_total
	var pts0: float = RunStats.points
	var counts0: float = RunStats.n("gouranga")
	var monks0: float = RunStats.n("monks_enlightened")
	var kinds := ["dozer", "car", "runover", "endo"]
	for i in n:
		fp.kill(proc.members[i], String(kinds[i % kinds.size()]))
	check(proc.rewarded, "Gouranga awarded with XP enabled")
	check(RunStats.n("gouranga") == counts0 + 1.0, "RunStats event 'gouranga' incremented with XP enabled")
	check(RunStats.n("monks_enlightened") == monks0 + float(n), "cultist deaths still increment 'monks_enlightened'")
	check(absf((RunStats.xp_total - xp0) - 250.0) < 0.01, "enabled Gouranga grants +250 XP (got %.1f)" % (RunStats.xp_total - xp0))
	check(RunStats.points > pts0 + 249.0, "enabled Gouranga increases run points/score")
	check(hk._procs.is_empty(), "enabled procession removed from active list")
	var got_banner := false
	var got_sub := false
	var got_alert := false
	var got_popup := false
	for c in hud.calls:
		if c[0] == "gouranga" and c[1] == "GOURANGA!":
			got_banner = true
			if String(c[2]) == "ENTIRE PROCESSION FLATTENED  +250 XP":
				got_sub = true
		if c[0] == "alert" and c[1] == "gouranga" and c[2] == "GOURANGA!":
			got_alert = true
		if c[0] == "popup" and c[2] == "GOURANGA!":
			got_popup = true
	check(got_banner and got_alert and got_popup, "enabled Gouranga triggers HUD banner, alert and world popup")
	check(got_sub, "enabled Gouranga banner subtitle shows +250 XP")


func test_mixed_death_no_award(hk, fp) -> void:
	var proc = _spawn(hk, fp)
	if proc == null:
		return
	var n: int = proc.total
	var before_banner: int = 0
	var before_count: float = RunStats.n("gouranga")
	var monks0: float = RunStats.n("monks_enlightened")
	for c in get_node("FakeGame").hud.calls:
		if c[0] == "gouranga":
			before_banner += 1
	# one killed by explosion, rest run over
	fp.kill(proc.members[0], "dozer")
	fp.kill(proc.members[1], "blast")
	check(proc.bad, "non-runover death marks procession spoiled")
	for i in range(2, n):
		fp.kill(proc.members[i], "dozer")
	check(not proc.rewarded, "no Gouranga when a member was not run over")
	check(RunStats.n("gouranga") == before_count, "RunStats not incremented for spoiled procession")
	check(RunStats.n("monks_enlightened") == monks0 + float(n), "all Gouranga cultist deaths count, including non-runover deaths")
	var after_banner: int = 0
	for c in get_node("FakeGame").hud.calls:
		if c[0] == "gouranga":
			after_banner += 1
	check(after_banner == before_banner, "no Gouranga HUD call for spoiled procession")
	check(hk._procs.is_empty(), "spoiled finished procession cleaned up")


func test_broken_procession(hk, fp) -> void:
	var proc = _spawn(hk, fp)
	if proc == null:
		return
	var n: int = proc.total
	var rel0: int = fp.released
	var count0: float = RunStats.n("gouranga")
	var monks0: float = RunStats.n("monks_enlightened")
	var m = proc.members[1]
	fp.people.erase(m)
	hk.step(1.0 / 60.0)
	check(hk._procs.is_empty(), "procession with a vanished living member is dropped")
	check(fp.released == rel0 + n - 1, "remaining living members released cleanly (%d)" % (fp.released - rel0))
	check(RunStats.n("gouranga") == count0, "broken procession does not award Gouranga")
	check(RunStats.n("monks_enlightened") == monks0, "broken procession does not add phantom monk deaths")


func test_spawn_timer(hk, fp) -> void:
	var n0: int = hk._procs.size()
	hk._spawn_t = 0.1
	hk.step(0.2)
	check(hk._procs.size() == n0 + 1, "spawn timer automatically starts a new procession")
	check(hk._spawn_t >= GourangaCultists.SPAWN_MIN and hk._spawn_t <= GourangaCultists.SPAWN_MAX, "next spawn delay is in tuned range (%.1f s)" % hk._spawn_t)
	# Stop here; leave any spawned line as-is for teardown.
