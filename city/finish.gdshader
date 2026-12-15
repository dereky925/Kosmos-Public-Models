shader_type spatial;

// UV0 stores linear paint and a finish index. Preserve full UV precision.
void fragment() {
    vec2 tag = floor(UV * 0.5);
    ALBEDO = clamp(vec3(UV - 2.0 * tag, tag.x / 32.0), 0.0, 1.0);
    float alloy = float(abs(tag.y - 1.0) < 0.5);
    METALLIC = mix(0.05, 0.62, alloy);
    ROUGHNESS = mix(0.68, 0.36, alloy);
}
