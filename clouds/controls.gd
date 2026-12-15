extends RefCounted
const Weather = preload("res://clouds/weather.gd")
var kind := 9
var variation := 0
var adjustment := 0.0

func next(key: int) -> bool:
    match key:
        KEY_RIGHT: kind = wrapi(kind+1,0,Weather.NAMES.size())
        KEY_LEFT: kind = wrapi(kind-1,0,Weather.NAMES.size())
        KEY_R: variation += 1
        KEY_BRACKETLEFT: adjustment = maxf(-.35, adjustment-.05)
        KEY_BRACKETRIGHT: adjustment = minf(.35, adjustment+.05)
        KEY_BACKSPACE:
            adjustment = 0.
            variation = 0
        _: return false
    return true

func apply(material: ShaderMaterial):
    Weather.apply(material,kind,variation,adjustment)
    DisplayServer.window_set_title("Kosmos   /   %s   •   %02d of 12   /   ← → weather     R vary     [ ] cover" % [Weather.NAMES[kind],kind+1])
