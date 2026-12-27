// Dried clay over whatever paint is below: a see-through second skin, used as GeometryInstance3D.material_overlay.
// The pattern lives in mesh space, so it moves with every joint. `amount` 0 = clean, 1 = caked.
shader_type spatial;
render_mode blend_mix, depth_draw_never;

uniform float amount : hint_range(0.0, 1.0) = 0.0;
uniform vec3 dry : source_color = vec3(0.70, 0.615, 0.49);
uniform vec3 damp : source_color = vec3(0.52, 0.43, 0.32);
instance uniform float exposure = 1.0;

varying vec3 at;
varying vec3 up;

float hash(vec3 q) {
	q = fract(q * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec3 q) {
	vec3 i = floor(q);
	vec3 f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	at = VERTEX;
	up = NORMAL;
}

void fragment() {
	float big = noise(at * 1.7) * 0.6 + noise(at * 5.3) * 0.4;
	float fine = noise(at * 23.0) * 0.6 + noise(at * 61.0) * 0.4;
	float corner = 1.0 - COLOR.g;                        // baked shading: clay stays in the corners
	float n = big * 0.62 + fine * 0.28 + corner * 0.35;
	float a = amount * exposure;
	float film = smoothstep(0.15, 0.75, a) * (0.80 + 0.20 * big);           // an even dusty film first ...
	float caked = smoothstep(1.0 - a * 1.05, 1.25 - a * 1.05, n);           // ... then thicker cakes over it
	float cover = max(film, caked);
	ALBEDO = mix(damp, dry, smoothstep(0.25, 0.8, fine * 0.35 + big * 0.65)) * mix(1.0, COLOR.g, 0.5);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
	ALPHA = cover * 0.96;
}
