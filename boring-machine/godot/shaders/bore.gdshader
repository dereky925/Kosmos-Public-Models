// Freshly cut ground around the shield. Only the inside is drawn, so from outside the near wall is open.
// UV.y is chainage in metres; nothing exists ahead of the cutterhead face.
shader_type spatial;

uniform float face_at = 0.0;
uniform vec3 soil_a : source_color = vec3(0.36, 0.28, 0.21);
uniform vec3 soil_b : source_color = vec3(0.50, 0.41, 0.31);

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

void fragment() {
	if (UV.y > face_at) {
		discard;
	}
	vec2 q = vec2(UV.x * 13.4, UV.y);
	float n = noise(q * 2.0) * 0.5 + noise(q * 7.0) * 0.3 + noise(q * 23.0) * 0.2;
	float groove = 0.5 + 0.5 * sin(UV.y * 60.0 + noise(q * 3.0) * 3.0);
	ALBEDO = mix(soil_a, soil_b, n) * (0.88 + 0.12 * groove);
	ROUGHNESS = 0.97;
}
