shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

// Linear base color and microsurface properties from the exported GLB.
uniform vec3 base_color = vec3(0.925, 0.908, 0.868);
uniform float metalness = 0.105;
uniform float base_roughness = 0.32;

void fragment() {
    float facing = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
    float mica = (1.0 - facing) * (1.0 - facing);
    ALBEDO = mix(base_color, base_color * vec3(0.85, 0.934, 1.13), mica);
    METALLIC = metalness;
    ROUGHNESS = base_roughness;
    CLEARCOAT = 0.84;
    CLEARCOAT_ROUGHNESS = 0.145;
}
