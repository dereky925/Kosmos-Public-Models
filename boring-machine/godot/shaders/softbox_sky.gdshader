// Not shown: lights the machine and gives white paint and chrome long strip lights to reflect.
shader_type sky;

uniform float strength = 1.0;
uniform float strips = 1.0;

void sky() {
	vec3 d = EYEDIR;
	vec3 c = mix(vec3(0.20, 0.20, 0.205), vec3(0.42, 0.45, 0.50), smoothstep(-0.25, 0.35, d.y));
	if (d.y > 0.05) {
		vec2 p = d.xz / d.y;  // a ceiling one unit up
		float row = abs(fract(p.x / 0.9) - 0.5);
		float strip = smoothstep(0.14, 0.09, row) * smoothstep(4.5, 3.0, abs(p.x)) * smoothstep(6.0, 4.0, abs(p.y));
		c += vec3(1.0, 0.98, 0.94) * strip * 3.2 * strips;
	}
	COLOR = c * strength;
}
