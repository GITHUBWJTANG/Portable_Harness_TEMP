extends SceneTree

const HealthScript := preload("res://scripts/health.gd")
const FRAME_BUDGET_USEC := 16667


func _init() -> void:
	var start := Time.get_ticks_usec()
	var total := 0
	for i in range(10000):
		total += HealthScript.clamp_hp(i, 100)
	var elapsed := Time.get_ticks_usec() - start
	if elapsed <= FRAME_BUDGET_USEC and total > 0:
		print("NFR frame budget OK: %d usec" % elapsed)
		quit(0)
	else:
		push_error("NFR budget exceeded: %d usec > %d usec" % [elapsed, FRAME_BUDGET_USEC])
		quit(1)
