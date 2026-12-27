// Tunnel lining segment in a MultiMesh. INSTANCE_CUSTOM.xyz is the segment's outward radial direction (world).
// Seen from outside, whole segments between the camera and the machine are dropped, which opens a clean cutaway.
shader_type spatial;

uniform vec3 albedo : source_color = vec3(0.7);
uniform float roughness = 0.85;
uniform float metallic = 0.0;
uniform sampler2D albedo_map : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D roughness_map : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float normal_depth = 0.0;
uniform vec3 camera_at;
uniform bool open_near_side = false;

varying vec2 shift;
varying float shade;

float hash(vec3 q) {
	return fract(sin(dot(q, vec3(127.1, 311.7, 74.7))) * 43758.5453);
}

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	if (open_near_side && dot(INSTANCE_CUSTOM.xyz, normalize(camera_at - origin)) > 0.0) {
		VERTEX = vec3(0.0);
	}
	vec3 cell = floor(origin * 10.0);
	shift = vec2(hash(cell), hash(cell + 7.0));          // no two segments show the same stains
	shade = 0.90 + 0.14 * hash(cell + 3.0);
}

void fragment() {
	vec2 uv = UV + shift;
	ALBEDO = albedo * COLOR.rgb * shade * texture(albedo_map, uv).rgb;
	ROUGHNESS = roughness * texture(roughness_map, uv).g;
	METALLIC = metallic;
	NORMAL_MAP = texture(normal_map, uv).xyz;
	NORMAL_MAP_DEPTH = normal_depth;
}
