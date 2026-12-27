// Hangar floor: sealed concrete with saw-cut joints, running out into the backdrop colour.
shader_type spatial;

uniform vec3 concrete : source_color = vec3(0.36, 0.355, 0.345);
uniform vec3 backdrop : source_color = vec3(0.45, 0.48, 0.52);

varying vec3 world;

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

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 q = world.xz;
	float n = noise(q * 0.35) * 0.5 + noise(q * 1.7) * 0.3 + noise(q * 9.0) * 0.2;
	vec2 cell = abs(fract(q / 6.0 + 0.5) - 0.5) * 6.0;
	vec2 w = fwidth(q) + 0.012;
	vec2 cut = 1.0 - smoothstep(vec2(0.0), w, cell);
	float joint = max(cut.x, cut.y) * 0.012 / max(w.x, 0.012);
	vec3 c = concrete * (0.80 + 0.32 * n) * (1.0 - 0.55 * joint);
	// Yellow walkway line on the camera side.
	float line = smoothstep(0.06 + w.x, 0.06, abs(q.x - 4.6)) * step(0.25, noise(q * 14.0));
	c = mix(c, vec3(0.62, 0.42, 0.03), line * 0.8);
	float far = smoothstep(35.0, 95.0, length(max(abs(world.xz - vec2(0.0, -40.0)) - vec2(0.0, 48.0), 0.0)));
	ALBEDO = mix(c, vec3(0.0), far);
	EMISSION = backdrop * far;
	SPECULAR = mix(0.22, 0.0, far);
	ROUGHNESS = 0.5 + 0.25 * n;
}
