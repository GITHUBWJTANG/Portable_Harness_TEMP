class_name Health
extends RefCounted


static func clamp_hp(current: int, maximum: int) -> int:
	if maximum <= 0:
		return 0
	return clampi(current, 0, maximum)


static func is_alive(current: int) -> bool:
	return current > 0
