extends SceneTree

const HealthScript := preload("res://scripts/health.gd")


func _init() -> void:
	var ok := true
	ok = _check(HealthScript.clamp_hp(-5, 100) == 0, "negative hp clamps to 0") and ok
	ok = _check(HealthScript.clamp_hp(150, 100) == 100, "overflow hp clamps to max") and ok
	ok = _check(HealthScript.clamp_hp(40, 100) == 40, "in-range hp preserved") and ok
	ok = _check(not HealthScript.is_alive(0), "zero hp is not alive") and ok
	ok = _check(HealthScript.is_alive(1), "positive hp is alive") and ok
	if ok:
		print("SMOKE test_health OK")
		quit(0)
	else:
		quit(1)


func _check(condition: bool, label: String) -> bool:
	if not condition:
		push_error("FAIL: " + label)
	return condition
