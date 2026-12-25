shader_type spatial;
render_mode unshaded, cull_disabled;

// Display-referred studio lighting for the showroom's Compatibility renderer.
uniform int finish;
uniform vec3 pigment;
uniform float lift;
varying vec3 pos;
void vertex() {
    pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
float bell(float t) { return exp(-t*t); }
float pool(vec2 t) { return exp(-dot(t,t)); }
void fragment() {
    vec3 n = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
    vec3 eye = normalize(CAMERA_POSITION_WORLD - pos);
    if (dot(n, eye)<0.0) { n = -n; }
    vec3 r = reflect(-eye,n);
    float edge = pow(1.0-clamp(dot(n,eye),0.0,1.0),3.0);
    float key = max(dot(n,normalize(vec3(-0.47,0.82,0.43))),0.0);
    float fill = max(dot(n,normalize(vec3(0.5,0.75,-0.5))),0.0);
    float wash = smoothstep(-2.1,2.25,pos.z);
    float strip = bell((r.y - 0.46 + 0.24*r.z)*4.5);
    float panel = smoothstep(0.12,0.85,n.y);
    float roll = bell((pos.z-1.45)*1.9);
    vec3 color;
    if (finish==1) {
        // Silvery satin surface under a broad overhead softbox and two edge lights.
        float y = 0.084 + 0.108*wash + 0.22*key + 0.064*fill + 0.09*edge;
        y += panel * (0.18 + 0.15*wash + 0.09*fill + 0.07*roll);
        y += strip * (0.016 + 0.068*panel) + 0.075*roll;
        y += 0.13*bell((pos.z+1.36)*3.5)*smoothstep(0.0,0.7,n.y);
        y += 0.115*bell((pos.z-2.16)*4.0)*max(n.z,0.0);
        y += 0.18*max(-n.z,0.0) * (0.5+0.5*bell(pos.x*2.0));
        y *= 1.0-0.10*panel*smoothstep(0.8,2.15,pos.z);
        y -= 0.155*smoothstep(1.73,2.23,pos.z)*panel;
        float height = pos.y-lift;
        float haunch = bell((abs(pos.z)-1.37)*4.4);
        float shoulder = smoothstep(0.65,0.94,abs(pos.x))*smoothstep(0.86,1.12,pos.z);
        y -= 0.41*shoulder*smoothstep(0.05,0.76,abs(n.x))*panel;
        y -= 0.115*shoulder;
        y += (0.038 + 0.095*haunch)*bell(3.85*(height-0.78+r.x*0.085))*abs(n.x);
        y += 0.06*bell((height-0.79+0.071*pos.z)*11.0)*smoothstep(0.25,0.85,n.y);
        y -= 0.08*smoothstep(1.91,2.23,pos.z)*panel;
        y = min(y,0.68)+0.28*(1.0-exp(-max(y-0.68,0.0)*3.5));
        y += 0.39 * max(-n.z,0.0) * bell((pos.x+0.29)*1.55);
        color = mix(vec3(0.97,0.96,1.064),vec3(1.018,1.0,0.99),smoothstep(0.22,0.69,y))*y;
    } else if (finish==2) {
        // Bronze solar glass with a long reflected softbox.
        float grad = smoothstep(-0.25,1.0,-r.x+0.18*r.y);
        float h = pos.y - lift;
        float ribbon = -pos.x*0.86 + (h-0.87)*2.05 + r.z*0.36 + 0.04;
        float lobe = smoothstep(-0.38,0.95,ribbon);
        float reflection = 0.39*lobe*lobe + 0.017*strip + 0.018*edge;
        reflection *= mix(0.27,1.0,smoothstep(-0.75,0.9,pos.z));
        reflection += 0.025*smoothstep(0.18,0.49,r.y+0.42*r.z);
        reflection += 0.085*bell((h-1.1)*7.2)*smoothstep(0.35,0.85,abs(pos.x));
        color = vec3(0.076,0.059,0.061)+vec3(1.0,0.84,0.75)*reflection;
    } else if (finish==3) {
        color = vec3(1.0,0.075,0.098);
    } else if (finish==4) {
        color = vec3(1.0,0.993,0.944);
    } else if (finish==5) {
        vec2 p=pos.xz;
        float floor_light = 0.047 + 0.43*pool((p-vec2(-1.0,1.54))/vec2(3.0,1.21));
        floor_light += 0.145*pool((p-vec2(0.55,-1.84))/vec2(2.53,1.13));
        floor_light += 0.055*pool(p/vec2(6.0,5.0));
        vec2 rect = max(abs(p-vec2(0.20,-0.12))-vec2(0.78,1.82),vec2(0.0));
        float shade = 0.59*pool(rect/(0.36+lift)) + 0.41*pool(rect/(0.09+lift));
        float contact = pool(max(abs(abs(p)-vec2(0.865,1.41))-vec2(0.13,0.105),vec2(0.0))/(0.093+lift));
        floor_light *= (1.0-(0.92-0.76*lift)*shade)*(1.0-(0.96-2.1*lift)*contact);
        float horizon = smoothstep(4.0,13.0,length(p));
        floor_light = mix(floor_light,0.078+0.045*pool((SCREEN_UV-vec2(0.32,0.55))*3.7),horizon);
        floor_light = mix(0.078,floor_light,smoothstep(0.0,0.48,SCREEN_UV.y));
        color = vec3(0.986,0.99,1.046)*floor_light;
    } else {
        color = pigment * (0.25 + 0.26*key + 0.30*fill + 0.17*wash + 0.19*strip + 0.15*edge);
        color *= smoothstep(-0.24,0.40,pos.y);
    }
    ALBEDO = OUTPUT_IS_SRGB ? color : pow(color,vec3(2.2));
}
