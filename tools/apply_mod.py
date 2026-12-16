#!/usr/bin/env python3
"""Build the Gouranga cultist mod project from the pristine extracted game.

Copies extracted_game/ -> build_game/, applies script patches, installs mod
sources/sounds and updates the sound manifest.  The result in build_game/ is a
complete runnable Godot project and the input for tools/build_gouranga.py.
"""
from __future__ import annotations

import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRISTINE = os.path.join(ROOT, "extracted_game")
BUILD = os.path.join(ROOT, "build_game")
MOD = os.path.join(ROOT, "mod")

NEW_SOUNDS = {
    "cultist_chant": {
        "lufs": -22.0, "alarm": None, "dist": 1500.0, "max": 2, "gap": 1.5,
        "pv": 0.04, "prio": 2,
    },
    "kartal": {
        "lufs": -24.0, "alarm": None, "dist": 900.0, "max": 4, "gap": 0.1,
        "pv": 0.08, "prio": 1,
    },
    "gouranga": {
        "lufs": -13.0, "alarm": None, "dist": 4000.0, "max": 1, "gap": 1.0,
        "pv": 0.0, "prio": 4,
    },
}
SOUND_LOUDNESS = {"cultist_chant": -18.0, "kartal": -20.0, "gouranga": -15.0}


def replace_once(path: str, old: str, new: str, label: str) -> None:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"[patch error] {label}: expected 1 match in {os.path.relpath(path, BUILD)}, got {count}")
    text = text.replace(old, new, 1)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def patch_people(p: str) -> None:
    # preload manager
    replace_once(
        p,
        'const ScootersScript := preload("res://src/scooters.gd")\n',
        'const ScootersScript := preload("res://src/scooters.gd")\n'
        'const GourangaCultists := preload("res://src/gouranga_cultists.gd")\n',
        "people preload",
    )
    # Person fields
    replace_once(
        p,
        '\tvar ctx := ""\n',
        '\tvar ctx := ""\n'
        '\tvar cultist := false\n'
        '\tvar cultist_id := 0\n'
        '\tvar cultist_slot := 0\n'
        '\tvar cultist_idx := 0\n',
        "person cultist fields",
    )
    # manager field
    replace_once(
        p,
        'var net: WalkNet\nvar people: Array[Person] = []\n',
        'var net: WalkNet\nvar _cultists\nvar people: Array[Person] = []\n',
        "people manager field",
    )
    # init manager in _ready
    replace_once(
        p,
        '\t_spill = SpillScript.new()\n\t_spill.name = "Spill"\n\tadd_child(_spill)\n',
        '\t_spill = SpillScript.new()\n\t_spill.name = "Spill"\n\tadd_child(_spill)\n'
        '\t_cultists = GourangaCultists.new(self)\n',
        "people manager init",
    )
    # step manager every physics tick, before people loop
    replace_once(
        p,
        '\tvar us := Time.get_ticks_usec()\n\tif _off_owed:\n\t\t_off_work()\n\tAlarm.step(delta)\n',
        '\tvar us := Time.get_ticks_usec()\n\tif _off_owed:\n\t\t_off_work()\n'
        '\tif _cultists != null:\n\t\t_cultists.step(delta)\n'
        '\tAlarm.step(delta)\n',
        "people physics step hook",
    )
    # _move early return for cultists (manager drives them)
    replace_once(
        p,
        'func _move(p: Person, delta: float) -> void:\n\tif p.bike != null:\n\t\treturn\n',
        'func _move(p: Person, delta: float) -> void:\n'
        '\tif p.cultist:\n'
        '\t\tif p.stagger > 0.0:\n'
        '\t\t\t_staggering(p, delta)\n'
        '\t\treturn\n'
        '\tif p.bike != null:\n\t\treturn\n',
        "people _move early return",
    )
    # _die notification
    replace_once(
        p,
        '\tstats_dead += 1\n\tif p.last_hurt in NOT_PLAYERS:\n\t\treturn\n\tRunStats.kill(p.last_hurt, p.pos, p.was_armed, p.fought_as, p.last_by)\n',
        '\tstats_dead += 1\n'
        '\tif p.cultist and _cultists != null:\n'
        '\t\t_cultists.person_died(p, p.last_hurt)\n'
        '\tif p.last_hurt in NOT_PLAYERS:\n\t\treturn\n\tRunStats.kill(p.last_hurt, p.pos, p.was_armed, p.fought_as, p.last_by)\n',
        "people _die hook",
    )
    # _pose cultist animation
    replace_once(
        p,
        '\t\t\tif p.look.has("mime"):\n\t\t\t\tBody.mime(p.look, p.heading, p.t, p.joints)\n',
        '\t\t\tif p.look.has("mime"):\n\t\t\t\tBody.mime(p.look, p.heading, p.t, p.joints)\n'
        '\t\t\tif p.look.has("cultist"):\n\t\t\t\tBody.cultist(p.look, p.heading, p.t, p.joints)\n',
        "people _pose cultist",
    )
    # gear overlay call sites (living, lying, batch prep)
    replace_once(
        p,
        '\t\t\t\tif p.look.has("gear"):\n',
        '\t\t\t\tif p.look.has("gear") or p.look.has("cultist"):\n',
        "people lying gear condition",
    )
    replace_once(
        p,
        '\tif shown_cuts(p) == 0 and p.look.has("gear"):\n',
        '\tif shown_cuts(p) == 0 and (p.look.has("gear") or p.look.has("cultist")):\n',
        "people emit_over gear condition",
    )
    replace_once(
        p,
        '\t\tif not p.paint.is_empty() or (cuts == 0 and p.look.has("gear")):\n',
        '\t\tif not p.paint.is_empty() or (cuts == 0 and (p.look.has("gear") or p.look.has("cultist"))):\n',
        "people batch gear condition",
    )


def patch_body(p: str) -> None:
    # female chance
    replace_once(
        p,
        '{"biker": 0.12, "sanitation": 0.04, "police": 0.13, "swat": 0.03, "dummy": 0.0, "inmate": 0.14}',
        '{"biker": 0.12, "sanitation": 0.04, "police": 0.13, "swat": 0.03, "dummy": 0.0, "inmate": 0.14, "gouranga_cultist": 0.34}',
        "body female chance",
    )
    # age branch
    replace_once(
        p,
        '\telif context == "staff_clown":\n\t\tage = rng.randi_range(19, 29) if rng.randf() < 0.7 else rng.randi_range(30, 66)\n\telif context == "staff_mime":\n',
        '\telif context == "staff_clown":\n\t\tage = rng.randi_range(19, 29) if rng.randf() < 0.7 else rng.randi_range(30, 66)\n'
        '\telif context == "gouranga_cultist":\n\t\tage = rng.randi_range(19, 34) if rng.randf() < 0.62 else rng.randi_range(35, 62)\n'
        '\telif context == "staff_mime":\n',
        "body age branch",
    )
    # look branch after UNIFORMS
    replace_once(
        p,
        '\tif UNIFORMS.has(context):\n\t\tvar u: Array = UNIFORMS[context]\n\t\ttop = u[0]\n\t\tbottom = u[1]\n\t\tsleeve = "short"\n\t\tlegs = "shorts" if context == "parcel" and rng.randf() < 0.55 else "pants"\n\t\that = ""\n',
        '\tif UNIFORMS.has(context):\n\t\tvar u: Array = UNIFORMS[context]\n\t\ttop = u[0]\n\t\tbottom = u[1]\n\t\tsleeve = "short"\n\t\tlegs = "shorts" if context == "parcel" and rng.randf() < 0.55 else "pants"\n\t\that = ""\n'
        '\tif context == "gouranga_cultist":\n'
        '\t\that = ""\n'
        '\t\tstyle = "bald"\n'
        '\t\thair = Color(0.07, 0.06, 0.06).darkened(rng.randf_range(0.0, 0.2))\n'
        '\t\tsleeve = "long" if rng.randf() < 0.78 else "short"\n'
        '\t\tlegs = "skirt"\n'
        '\t\tvest = Color(0, 0, 0, 0)\n'
        '\t\tgloves = Color(0, 0, 0, 0)\n'
        '\t\tvar saffron := Color(0.93, 0.42, 0.05) if rng.randf() < 0.55 else Color(0.88, 0.31, 0.04)\n'
        '\t\tvar cream := Color(0.94, 0.90, 0.80)\n'
        '\t\tvar white := Color(0.92, 0.92, 0.90)\n'
        '\t\tif f:\n'
        '\t\t\tvar sari := saffron if rng.randf() < 0.55 else (cream if rng.randf() < 0.6 else Color(0.86, 0.30, 0.36))\n'
        '\t\t\ttop = sari\n'
        '\t\t\tbottom = white if rng.randf() < 0.45 else sari\n'
        '\t\t\tvest = Color(0.98, 0.80, 0.22) if rng.randf() < 0.35 else Color(0, 0, 0, 0)\n'
        '\t\telse:\n'
        '\t\t\tvar top_roll := rng.randf()\n'
        '\t\t\tif top_roll < 0.62:\n'
        '\t\t\t\ttop = saffron\n'
        '\t\t\t\tbottom = cream if rng.randf() < 0.72 else white\n'
        '\t\t\telif top_roll < 0.86:\n'
        '\t\t\t\ttop = cream\n'
        '\t\t\t\tbottom = saffron\n'
        '\t\t\telse:\n'
        '\t\t\t\ttop = Color(0.97, 0.95, 0.89)\n'
        '\t\t\t\tbottom = Color(0.95, 0.93, 0.86)\n'
        '\t\t\t\tvest = saffron if rng.randf() < 0.55 else Color(0, 0, 0, 0)\n',
        "body cultist look branch",
    )
    # out flags
    replace_once(
        p,
        '\tif context == "staff_mime":\n\t\tout["mime"] = _weighted(rng, [[MIME_BOX, 38], [MIME_WIND, 26], [MIME_ROPE, 22], [MIME_NONE, 14]])\n\treturn out\n',
        '\tif context == "staff_mime":\n\t\tout["mime"] = _weighted(rng, [[MIME_BOX, 38], [MIME_WIND, 26], [MIME_ROPE, 22], [MIME_NONE, 14]])\n'
        '\tif context == "gouranga_cultist":\n'
        '\t\tout["cultist"] = true\n'
        '\t\tout["cultist_seed"] = rng.randf_range(0.0, 10.0)\n'
        '\treturn out\n',
        "body cultist out flags",
    )
    # bmi
    replace_once(
        p,
        'static func _bmi_for(rng: RandomNumberGenerator, context: String, f: bool, age: int, group: String) -> float:\n\tmatch context:\n\t\t"jog":\n',
        'static func _bmi_for(rng: RandomNumberGenerator, context: String, f: bool, age: int, group: String) -> float:\n\tmatch context:\n'
        '\t\t"gouranga_cultist":\n\t\t\treturn clampf(rng.randfn(22.0, 2.3), 17.8, 27.5)\n'
        '\t\t"jog":\n',
        "body cultist bmi",
    )
    # shoes
    replace_once(
        p,
        'static func _shoes(rng: RandomNumberGenerator, context: String) -> Color:\n\tmatch context:\n\t\t"biker", "sanitation":\n',
        'static func _shoes(rng: RandomNumberGenerator, context: String) -> Color:\n\tmatch context:\n'
        '\t\t"gouranga_cultist":\n\t\t\treturn Color(0.36, 0.23, 0.12) if rng.randf() < 0.65 else Color(0.72, 0.60, 0.42)\n'
        '\t\t"biker", "sanitation":\n',
        "body cultist shoes",
    )
    # gear guard
    replace_once(
        p,
        '\tvar g := int(look.get("gear", 0))\n\tif g == 0 or j.size() != JOINTS or burnt > 0.6:\n\t\treturn\n',
        '\tvar g := int(look.get("gear", 0))\n'
        '\tvar cultist: bool = look.has("cultist")\n'
        '\tif (g == 0 and not cultist) or j.size() != JOINTS or burnt > 0.6:\n\t\treturn\n',
        "body gear guard",
    )
    # cultist gear call after mask block
    mask_tail = '\t\t_capsule(at - side * rh * 0.6, at + side * rh * 0.6, rh * 0.2, _kit_color(cage, blood * 0.3, burnt, glow, tint), pts, cols, uvs, idx)\n'
    replace_once(
        p,
        mask_tail,
        mask_tail + '\tif cultist:\n\t\t_cultist_on(look, j, heading, lying, pts, cols, uvs, idx, tint, blood, glow)\n',
        "body gear cultist call",
    )
    # _cultist_on helper before _mime_on
    cultist_on = '''static func _cultist_on(look: Dictionary, j: PackedVector3Array, heading: float, lying: bool, pts: PackedVector2Array,
		cols: PackedColorArray, uvs: PackedVector2Array, idx: PackedInt32Array, tint: Color, blood: float, glow: float) -> void:
	var r: Dictionary = look["r"]
	var fwd := Vector2.from_angle(heading)
	var rhh: float = r["head"]
	var head := Vector2(j[J.HEAD].x, j[J.HEAD].y)
	var neck := Vector2(j[J.NECK].x, j[J.NECK].y)
	var face := -(neck - head).normalized() if neck.distance_to(head) > 0.05 else fwd
	if lying:
		face = fwd
	var side := face.orthogonal()
	# shaved head with a small dark shikha tuft at the back
	var tuft := -face
	var hair := Color(0.07, 0.06, 0.06)
	_capsule(head + tuft * rhh * 0.86, head + tuft * rhh * 1.38, rhh * 0.18, _clown_col(hair, blood * 0.5, glow, tint), pts, cols, uvs, idx)
	# white U tilak with a red clay dot on the forehead
	var fore := head + face * rhh * 0.52
	var white := _clown_col(Color(0.96, 0.95, 0.92), blood * 0.6, glow, tint)
	var red := _clown_col(Color(0.86, 0.14, 0.08), blood * 0.5, glow, tint)
	_capsule(fore - side * rhh * 0.25, fore - side * rhh * 0.08 + face * rhh * 0.32, rhh * 0.11, white, pts, cols, uvs, idx)
	_capsule(fore + side * rhh * 0.25, fore + side * rhh * 0.08 + face * rhh * 0.32, rhh * 0.11, white, pts, cols, uvs, idx)
	_capsule(fore - side * rhh * 0.17 + face * rhh * 0.30, fore + side * rhh * 0.17 + face * rhh * 0.30, rhh * 0.10, white, pts, cols, uvs, idx)
	var dot := fore + face * rhh * 0.04
	_capsule(dot, dot, rhh * 0.15, red, pts, cols, uvs, idx)
	# golden kartal hand cymbals
	var gold := _clown_col(Color(0.96, 0.74, 0.17), blood * 0.35, glow, tint)
	var gold_hi := _clown_col(Color(1.0, 0.90, 0.48), blood * 0.2, glow, tint)
	var gold_dk := _clown_col(Color(0.68, 0.45, 0.06), blood * 0.4, glow, tint)
	for side_j: int in [J.HAND_L, J.HAND_R]:
		var hand := Vector2(j[side_j].x, j[side_j].y)
		var elb_idx: int = J.ELB_L if side_j == J.HAND_L else J.ELB_R
		var elb := Vector2(j[elb_idx].x, j[elb_idx].y)
		var d := (hand - elb).normalized() if hand.distance_to(elb) > 0.05 else face
		var perp := d.orthogonal()
		var rc := float(r["hand"]) * 2.35
		var at := hand + d * rc * 0.22
		_capsule(at - perp * rc * 0.92, at + perp * rc * 0.92, rc * 0.82, gold_dk, pts, cols, uvs, idx)
		_capsule(at - perp * rc * 0.72, at + perp * rc * 0.72, rc * 0.66, gold, pts, cols, uvs, idx)
		_capsule(at - perp * rc * 0.3 - d * rc * 0.12, at + perp * rc * 0.3 - d * rc * 0.12, rc * 0.42, gold_hi, pts, cols, uvs, idx)


'''
    replace_once(p, 'static func _mime_on(', cultist_on + 'static func _mime_on(', "body _cultist_on helper")
    # cultist animation before _clown_col
    cultist_anim = '''static func cultist(look: Dictionary, heading: float, t: float, out: PackedVector3Array) -> void:
	if out.size() != JOINTS:
		return
	var h: float = look["height"]
	if h <= 0.0:
		return
	var fwd := Vector2.from_angle(heading)
	var right := right_of(fwd)
	var F := Vector3(fwd.x, fwd.y, 0.0)
	var S := Vector3(right.x, right.y, 0.0)
	var U := Vector3(0.0, 0.0, 1.0)
	var ph: float = t * 4.4 + float(look.get("cultist_seed", 0.0))
	var sway := sin(ph * 0.5) * 0.022 * h
	var lean := sin(ph * 0.5) * 0.05
	for jj: int in [J.PELVIS, J.CHEST, J.NECK, J.HEAD, J.SHO_L, J.ELB_L, J.HAND_L, J.SHO_R, J.ELB_R, J.HAND_R]:
		var up := clampf((out[jj].z / h - 0.45) / 0.4, 0.0, 1.0)
		out[jj] += S * sway * (0.35 + 0.65 * up) + F * h * lean * 0.045 * up
	# gentle nodding while chanting
	out[J.HEAD] += F * h * 0.012 * sin(ph * 2.0) - U * h * 0.008 * maxf(sin(ph * 2.0), 0.0)
	# cultists hold golden hand cymbals up and clash them in rhythm
	for side: float in [-1.0, 1.0]:
		var sho_j: int = J.SHO_R if side > 0.0 else J.SHO_L
		var elb_j: int = J.ELB_R if side > 0.0 else J.ELB_L
		var hand_j: int = J.HAND_R if side > 0.0 else J.HAND_L
		var sh: Vector3 = out[sho_j]
		var beat := ph + (0.0 if side > 0.0 else PI * 0.55)
		var clash := 0.5 + 0.5 * sin(beat)
		var hand: Vector3 = sh + F * h * (0.105 + 0.018 * sin(beat * 2.0)) + S * (-side * 0.018 * h) + U * h * (0.045 + 0.045 * clash)
		var elb: Vector3 = sh + F * h * 0.045 + S * (side * 0.105 * h) - U * h * (0.05 - 0.025 * clash) + S * (-side * 0.012 * h)
		out[hand_j] = hand
		out[elb_j] = elb


'''
    replace_once(p, 'static func _clown_col(', cultist_anim + 'static func _clown_col(', "body cultist pose helper")


def patch_run_stats(p: str) -> None:
    replace_once(p, 'const XP_KEYS := ["grudge"]\n', 'const XP_KEYS := ["grudge", "gouranga"]\n', "run_stats XP_KEYS")
    replace_once(
        p,
        'const XP := {\n\t"kill": 15.0,\n',
        'const XP := {\n\t"kill": 15.0,\n\t"gouranga": 250.0,\n',
        "run_stats XP gouranga",
    )


def patch_audio(p: str) -> None:
    old = '\t"amb_dog": {"lufs": -40.0, "dist": 3000.0, "max": 1, "gap": 10.0, "pv": 0.05, "bus": "Amb", "att": 0.4},\n}'
    new = ('\t"amb_dog": {"lufs": -40.0, "dist": 3000.0, "max": 1, "gap": 10.0, "pv": 0.05, "bus": "Amb", "att": 0.4},\n'
           '\t"cultist_chant": {"lufs": -22.0, "alarm": null, "dist": 1500.0, "max": 2, "gap": 1.5, "pv": 0.04, "prio": 2},\n'
           '\t"kartal": {"lufs": -24.0, "alarm": null, "dist": 900.0, "max": 4, "gap": 0.1, "pv": 0.08, "prio": 1},\n'
           '\t"gouranga": {"lufs": -13.0, "alarm": null, "dist": 4000.0, "max": 1, "gap": 1.0, "pv": 0.0, "prio": 4},\n'
           '}')
    replace_once(p, old, new, "audio EVENTS")


def patch_hud(p: str) -> None:
    replace_once(
        p,
        'var _alerts: Array = []\nvar _alert_n := 0\nvar _popups: Array = []\n',
        'var _alerts: Array = []\nvar _alert_n := 0\n'
        'var _gouranga_age := -1.0\nvar _gouranga_text := "GOURANGA!"\nvar _gouranga_sub := ""\nvar _gouranga_life := 3.8\n'
        'var _popups: Array = []\n',
        "hud gouranga fields",
    )
    replace_once(
        p,
        'func flash(kind: String) -> void:\n\t_flash[kind] = 1.0\n',
        'func flash(kind: String) -> void:\n\t_flash[kind] = 1.0\n\n\n\n'
        'func gouranga(text := "GOURANGA!", sub := "", seconds := 3.8) -> void:\n'
        '\t_gouranga_age = 0.0\n\t_gouranga_text = text\n\t_gouranga_sub = sub\n\t_gouranga_life = maxf(seconds, 0.5)\n\t_flash["chain"] = 1.0\n',
        "hud gouranga method",
    )
    replace_once(
        p,
        'func _process(delta: float) -> void:\n\tif game == null or game.systems == null:\n\t\treturn\n',
        'func _process(delta: float) -> void:\n\tif game == null or game.systems == null:\n\t\treturn\n'
        '\tif _gouranga_age >= 0.0:\n'
        '\t\t_gouranga_age += delta\n'
        '\t\tif _gouranga_age > _gouranga_life:\n'
        '\t\t\t_gouranga_age = -1.0\n',
        "hud gouranga aging",
    )
    alert_tail = '\t\t_text(ci, r.position + Vector2(40, 21), text, size, Color(col, alpha), _heavy, HORIZONTAL_ALIGNMENT_LEFT, w - 52.0, 0.45)\n\treturn end\n'
    draw_fn = '''

func _draw_gouranga(ci: CanvasItem, sz: Vector2) -> void:
	if _gouranga_age < 0.0 or _gouranga_age > _gouranga_life:
		return
	var t: float = _gouranga_age
	var a := smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(_gouranga_life - 0.55, _gouranga_life, t))
	if a <= 0.01:
		return
	var pop := 1.0 + 0.14 * exp(-t * 10.0) * sin(t * 30.0)
	var pulse := 1.0 + 0.03 * sin(t * 9.0)
	var big := int(clampf(minf(sz.x * 0.105, 84.0) * pop * pulse, 22.0, 120.0))
	var y := sz.y * 0.27
	var sub_h := float(big) * (1.38 if _gouranga_sub != "" else 1.02)
	var w := minf(sz.x * 0.86, 760.0)
	var top := y - float(big) * 0.86
	var r := Rect2(Vector2(round((sz.x - w) * 0.5), top), Vector2(w, sub_h))
	_owner = Rect2()
	ci.draw_rect(r, Color(0.09, 0.04, 0.01, 0.58 * a))
	ci.draw_rect(Rect2(r.position, Vector2(r.size.x, 2.0)), Color(1.0, 0.78, 0.16, 0.8 * a))
	ci.draw_rect(Rect2(r.position + Vector2(0.0, r.size.y - 2.0), Vector2(r.size.x, 2.0)), Color(1.0, 0.78, 0.16, 0.8 * a))
	_text(ci, Vector2(0.0, y), _gouranga_text, big, Color(1.0, 0.80, 0.16, a), _heavy, HORIZONTAL_ALIGNMENT_CENTER, sz.x, 0.55)
	if _gouranga_sub != "":
		_text(ci, Vector2(0.0, y + float(big) * 0.46), _gouranga_sub, maxi(int(float(big) * 0.23), 12), Color(1.0, 0.93, 0.76, a), _caps, HORIZONTAL_ALIGNMENT_CENTER, sz.x, 0.3)
'''
    replace_once(
        p,
        alert_tail,
        '\t\t_text(ci, r.position + Vector2(40, 21), text, size, Color(col, alpha), _heavy, HORIZONTAL_ALIGNMENT_LEFT, w - 52.0, 0.45)\n'
        '\tif not weapon and _gouranga_age >= 0.0:\n'
        '\t\t_draw_gouranga(ci, sz)\n'
        '\treturn end\n' + draw_fn,
        "hud gouranga draw",
    )


def patch_game_over(p: str) -> None:
    replace_once(
        p,
        '\tA += _line(L.n("Pit bulls killed") if Critters.form() == Critters.DOG else Critters.killed(), n.call("dogs_killed"))\n',
        '\tA += _line(L.n("Pit bulls killed") if Critters.form() == Critters.DOG else Critters.killed(), n.call("dogs_killed"))\n'
        '\tA += _line(L.n("Monks enlightened"), n.call("monks_enlightened"))\n',
        "game_over casualties monks enlightened line",
    )


def patch_achievements(p: str) -> None:
    replace_once(
        p,
        '\t["FIRST_GRUDGE", "count", "grudge", 1, "FIRST GRUDGE", "Destroy your first grudge target."],\n',
        '\t["FIRST_GRUDGE", "count", "grudge", 1, "FIRST GRUDGE", "Destroy your first grudge target."],\n'
        '\t["GOURANGA", "count", "gouranga", 1, "GOURANGA", "Run over an entire Gouranga cultist procession."],\n',
        "achievements gouranga row",
    )


def main() -> None:
    if not os.path.isdir(PRISTINE):
        raise SystemExit(f"missing pristine extracted game at {PRISTINE}")
    if os.path.exists(BUILD):
        shutil.rmtree(BUILD)
    shutil.copytree(PRISTINE, BUILD)
    # patch scripts
    patch_people(os.path.join(BUILD, "src", "people.gd"))
    patch_body(os.path.join(BUILD, "src", "person_body.gd"))
    patch_run_stats(os.path.join(BUILD, "src", "game", "run_stats.gd"))
    patch_audio(os.path.join(BUILD, "src", "audio.gd"))
    patch_hud(os.path.join(BUILD, "src", "game", "hud.gd"))
    patch_achievements(os.path.join(BUILD, "src", "game", "achievements.gd"))
    patch_game_over(os.path.join(BUILD, "src", "game", "game_over.gd"))
    # install new source
    shutil.copy2(os.path.join(MOD, "src", "gouranga_cultists.gd"), os.path.join(BUILD, "src", "gouranga_cultists.gd"))
    # install new sounds
    snd_out = os.path.join(BUILD, "assets", "sounds")
    for name in ("cultist_chant.ogg", "kartal.ogg", "gouranga.ogg"):
        src = os.path.join(MOD, "assets", "sounds", name)
        if not os.path.isfile(src):
            raise SystemExit(f"missing generated sound {src}; run mod/tools/make_sounds.py")
        shutil.copy2(src, os.path.join(snd_out, name))
    # update manifest
    manifest_path = os.path.join(snd_out, "sounds.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    for ev, cfg in NEW_SOUNDS.items():
        manifest.setdefault("events", {})[ev] = [ev + ".ogg"]
        manifest.setdefault("loudness", {})[ev] = SOUND_LOUDNESS[ev]
        manifest.setdefault("sources", {})["mod_" + ev] = {
            "title": ev + ".ogg",
            "author": "Killdozer Gouranga cultist mod (synthesized)",
            "url": "",
            "license": "CC0 1.0",
        }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")
    print(f"Gouranga Cultists mod applied to {BUILD}")


if __name__ == "__main__":
    main()
