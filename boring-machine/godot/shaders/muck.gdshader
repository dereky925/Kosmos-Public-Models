// Spoil lying on the belt: the mesh stands still, its lumps and colour travel rearward with the belt.
shader_type spatial;

uniform float travel = 0.0;
uniform vec3 dry : source_color = vec3(0.56, 0.46, 0.35);
uniform vec3 wet : source_color = vec3(0.27, 0.20, 0.14);

varying vec3 p;

float hash(vec2 q) {
	return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 q) {
	vec2 i = floor(q);
	vec2 f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
			mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float lumps(vec2 q) {
	return noise(q * 7.0) * 0.55 + noise(q * 19.0) * 0.3 + noise(q * 47.0) * 0.15;
}

void vertex() {
	p = VERTEX;
	VERTEX += NORMAL * (lumps(vec2(VERTEX.x, VERTEX.z + travel)) - 0.5) * 0.05;
}

void fragment() {
	float n = lumps(vec2(p.x, p.z + travel));
	ALBEDO = mix(wet, dry, smoothstep(0.25, 0.75, n));
	ROUGHNESS = 0.95;
}
