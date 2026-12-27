// Rubber conveyor belt. UV.v is metres along the loop; `travel` scrolls it, so moulded ribs and grime run with the belt.
shader_type spatial;

uniform float travel = 0.0;
uniform vec3 rubber : source_color = vec3(0.16, 0.16, 0.165);
uniform vec3 dirt : source_color = vec3(0.42, 0.34, 0.25);
uniform float dirt_amount : hint_range(0.0, 1.0) = 0.55;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	float v = mod(UV.y + travel, 64.0);
	float u = abs(UV.x - 0.5) * 2.0;
	float chevron = fract((v + u * 0.12) / 0.32);
	float width = fwidth(v) / 0.32;
	float rib = smoothstep(0.10 + width, 0.10, abs(chevron - 0.5)) * step(u, 0.85) * clamp(1.0 - width * 2.0, 0.0, 1.0);
	float grime = noise(vec2(UV.x * 5.0, v * 3.0)) * 0.6 + noise(vec2(UV.x * 17.0, v * 11.0)) * 0.4;
	ALBEDO = mix(rubber * (1.0 - 0.55 * rib), dirt, smoothstep(0.35, 0.85, grime) * dirt_amount * (1.0 - 0.5 * rib));
	ROUGHNESS = 0.85;
}
