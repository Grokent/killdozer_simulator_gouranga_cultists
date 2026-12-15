extends Node2D
# Minimal stand-in for people.gd exposing the tiny surface the manager uses.
const Body := preload("res://src/person_body.gd")
const FakePerson := preload("res://tests/fake_person.gd")

var people: Array = []
var net
var _dozer: Node2D
var _rng := RandomNumberGenerator.new()
var _next_id := 1
var _cultists
var released := 0
var died: Array = []


func _new_person(_home):
	var p := FakePerson.new()
	p.id = _next_id
	_next_id += 1
	p.look = Body.make_look(_rng, "dummy")
	p.phase = _rng.randf()
	p.t = _rng.randf() * 10.0
	return p


func release(p) -> void:
	released += 1
	var k := people.find(p)
	if k >= 0:
		people.remove_at(k)


# Mirrors the _die hook in the patched people.gd (for some skips).
func kill(p, kind: String) -> void:
	if p.state == 8:
		return
	p.state = 8
	died.append([p, kind])
	if p.cultist and _cultists != null:
		_cultists.person_died(p, kind)
