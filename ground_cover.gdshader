shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap;
uniform bool grass = false;
uniform bool stone = false;
uniform float air = 1.0;
varying vec3 local;
varying float exposure;

void vertex() {
    local = VERTEX;
    vec2 root = MODEL_MATRIX[3].xz;
    float angle = dot(root, vec2(.46, .77));
    float random_hue = fract(dot(root, vec2(.723, .393)));
    float bend = COLOR.a;
    if (air > 0.0) {
        float gust = sin(angle + TIME * 1.57) + .31 * sin(TIME * 2.91 - root.x * 1.38 + VERTEX.z * 4.1);
        vec3 drift = vec3(.87, 0.0, .49) * (.057 + .104 * gust) * air;
        VERTEX += transpose(mat3(MODEL_MATRIX)) * drift * bend * max(0., VERTEX.y);
    }
    if (grass) {
        // The stand, not each paper-thin strip, carries the dominant normal.
        float warm = .5+.5*sin(.39*root.x+.25*root.y+.6*sin(.92*root.y));
        COLOR.rgb *= mix(vec3(.8,.935,1.), vec3(1.47,1.02,.92), warm*warm);
        COLOR.rgb *= (.82 + .31 * random_hue);
        exposure = .59 + .41 * bend;
    } else {
        COLOR.rgb *= mix(vec3(.82,.89,.96),vec3(1.11,1.04,.91),random_hue);
        exposure = mix(.55,1.,smoothstep(-.035,.2,VERTEX.y));
    }
}

void fragment() {
    vec3 n = NORMAL;
    if (!FRONT_FACING) n = -n;
    vec3 up = mat3(VIEW_MATRIX)*vec3(0.,1.,0.);
    if (grass) {
        NORMAL = normalize(mix(n, up, .56));
        BACKLIGHT = COLOR.rgb * vec3(.93,.85,.46);
    } else if (stone) {
        // Grain follows the rock as it turns; soften subpixel strata.
        float band = dot(local, vec3(23.,61.,14.));
        float grit = sin(local.x*56.+sin(local.z*76.)) * sin(local.y*131.+local.z*47.);
        float detail = 1. - smoothstep(.3,2.5,fwidth(band));
        float mineral = (.13*sin(band+.73*sin(local.z*19.))+.27*grit)*detail;
        ALBEDO = COLOR.rgb * (1.+mineral);
        NORMAL = n;
    } else {
        NORMAL = normalize(mix(n,up,.23));
        BACKLIGHT = COLOR.rgb * .46;
    }
    if (!stone) ALBEDO = COLOR.rgb;
    ALBEDO *= exposure;
    AO = exposure;
    ROUGHNESS = .89;
    SPECULAR = stone ? .12 : .065;
}
