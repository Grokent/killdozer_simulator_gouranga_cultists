extends RefCounted
# Synthetic sidewalk network (rectangle loop) implementing the WalkNet surface
# the Gouranga cultist manager relies on.
var astar := AStar2D.new()
var _crossing := {}


func _init() -> void:
	var pts: Array[Vector2] = []
	var x := -600.0
	while x <= 600.0:
		pts.append(Vector2(x, -450.0))
		x += 20.0
	var y := -430.0
	while y <= 450.0:
		pts.append(Vector2(600.0, y))
		y += 20.0
	x = 580.0
	while x >= -600.0:
		pts.append(Vector2(x, 450.0))
		x -= 20.0
	y = 430.0
	while y >= -430.0:
		pts.append(Vector2(-600.0, y))
		y -= 20.0
	var ids: Array[int] = []
	for i in pts.size():
		var id := i + 1
		ids.append(id)
		astar.add_point(id, pts[i])
	for i in ids.size():
		astar.connect_points(ids[i], ids[(i + 1) % ids.size()])


func nearest(p: Vector2) -> int:
	return astar.get_closest_point(p)


func route(a: int, b: int) -> Array:
	var ids := astar.get_id_path(a, b)
	var pts := PackedVector2Array()
	var cross := PackedByteArray()
	var what: Array = []
	for id in ids:
		pts.append(astar.get_point_position(id))
		cross.append(0)
		what.append(null)
	return [pts, cross, what]


func random_point(p: Vector2, r0: float, r1: float, rng: RandomNumberGenerator, weight := Callable()) -> int:
	var ids := astar.get_point_ids()
	for _tries in 60:
		var id: int = int(ids[rng.randi() % ids.size()])
		var q := astar.get_point_position(id)
		var d := q.distance_to(p)
		if d >= r0 and d <= r1 and (not weight.is_valid() or rng.randf() < float(weight.call(q))):
			return id
	return -1
