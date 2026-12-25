## Instantiate with Hinges.new(glb_instance). Angles are absolute, in degrees.
extends RefCounted

var nodes := {}
var axes := {}
var rest := {}
var preview := {}

func _init(model: Node3D) -> void:
    for node in model.find_children("*", "Node3D", true, false):
        var details: Dictionary = node.get_meta("extras", {})
        if not details.has("axis_godot"):
            continue
        var id := String(node.name)
        var a: Array = details.axis_godot
        nodes[id] = node
        axes[id] = Vector3(a[0], a[1], a[2]).normalized()
        preview[id] = float(details.preview_degrees)
        rest[id] = node.basis

func pose(id: String, degrees: float) -> void:
    nodes[id].basis = rest[id] * Basis(axes[id], deg_to_rad(degrees))

func reset() -> void:
    for id in nodes:
        nodes[id].basis = rest[id]
