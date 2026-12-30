extends SceneTree

const HealthScript := preload("res://scripts/health.gd")


func _init() -> void:
	var ok := true
	ok = _check(HealthScript.clamp_hp(10, 0) == 0, "zero max returns 0") and ok
	ok = _check(HealthScript.clamp_hp(10, -10) == 0, "negative max returns 0") and ok
	ok = _check(HealthScript.clamp_hp(0, 100) == 0, "exact lower boundary") and ok
	ok = _check(HealthScript.clamp_hp(100, 100) == 100, "exact upper boundary") and ok
	ok = _check(HealthScript.clamp_hp(101, 100) == 100, "upper boundary + 1") and ok
	ok = _check(not HealthScript.is_alive(-1), "negative hp not alive") and ok
	if ok:
		print("ADVERSARIAL boundary probes OK")
		quit(0)
	else:
		quit(1)


func _check(condition: bool, label: String) -> bool:
	if not condition:
		push_error("FAIL: " + label)
	return condition
