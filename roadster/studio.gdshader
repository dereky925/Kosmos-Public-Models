shader_type spatial;
render_mode unshaded, cull_disabled;

// Display-referred studio lighting for the showroom's Compatibility renderer.
uniform int finish;
uniform int reference_view = 0;
uniform sampler2D surface_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool has_map = false;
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
        // Coated pearl white paint under a broad overhead softbox and two edge lights.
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
        float contact = pool(max(abs(abs(p)-vec2(0.865,1.428))-vec2(0.13,0.105),vec2(0.0))/(0.093+lift));
        floor_light *= (1.0-(0.92-0.76*lift)*shade)*(1.0-(0.96-2.1*lift)*contact);
        float horizon = smoothstep(4.0,13.0,length(p));
        floor_light = mix(floor_light,0.078+0.045*pool((SCREEN_UV-vec2(0.32,0.55))*3.7),horizon);
        floor_light = mix(0.078,floor_light,smoothstep(0.0,0.48,SCREEN_UV.y));
        color = vec3(0.986,0.99,1.046)*floor_light;
    } else {
        color = pigment * (0.25 + 0.26*key + 0.30*fill + 0.17*wash + 0.19*strip + 0.15*edge);
        color *= smoothstep(-0.24,0.40,pos.y);
    }
    // Photographic presets, 1 profile, 2 three-quarter, 3 frontal, 4 tail.
    if (reference_view > 0 && reference_view <= 4) {
        bool side = reference_view == 1;
        bool angle = reference_view == 2;
        bool front = reference_view == 3;
        bool rear = reference_view == 4;
        vec3 cool = vec3(0.953,0.95,1.065);
        float left = 1.0-smoothstep(-0.9,0.9,pos.x);
        float face = smoothstep(0.08,0.77,abs(n.x));
        float fore = smoothstep(0.25,1.75,pos.z);
        float beam = smoothstep(-0.17,0.11,pos.x - 0.58*(pos.z+2.15)+0.29);
        if (finish == 5 || finish == 6) {
            // Measure outgoing rays on the plane through the studio turntable.
            // Floor and backdrop then agree at the horizon, even with a cropped camera.
            vec3 v = mat3(VIEW_MATRIX)*eye;
            vec2 uv = -v.xy/max(0.01,v.z)*length(CAMERA_POSITION_WORLD-vec3(0.0,0.58,0.0));
            vec2 p = pos.xz;
            float ambient = 0.042+0.042*pool((uv-vec2(-1.2,0.15))/vec2(2.0,1.15));
            float light = 0.0;
            float shade = 0.0;
            float weight = 0.0;
            if (side) {
                ambient = 0.026+0.062*bell((uv.y-0.12)*1.35)+0.084*pool((uv-vec2(-2,-0.05))/vec2(1.2,0.70));
                light = 0.022 + (0.063+0.61*bell((uv.x+2.45)*0.53)+0.108*bell((uv.x-0.4)*0.52))*bell((uv.y+0.59)*5.8);
                shade = 0.98*smoothstep(0.0,0.07,1.04-p.x)*smoothstep(0.0,0.13,1.99-p.y);
                weight = smoothstep(0.427,0.50,-uv.y);
            } else if (angle) {
                ambient = 0.065+0.102*pool((uv-vec2(-2.0,-0.16))/vec2(1.45,0.92));
                light = 0.055 + (0.52*bell((uv.x+2.3)*0.56)+0.105*bell((uv.x-0.1)*0.56))*bell((uv.y+0.71)*2.35);
                float d = length(max(abs(p-vec2(1.31,-0.29))-vec2(1.86,2.32),vec2(0.0)));
                shade = (1.0-smoothstep(0.13,0.175,d))*(0.975-0.51*smoothstep(0.45,2.45,p.x)) * (1.0-smoothstep(0.84,0.868,-uv.y));
                weight = smoothstep(0.39,0.47,-uv.y+uv.x*0.058);
            } else if (front) {
                ambient = 0.037+0.094*pool((uv-vec2(-1.1,0.1))/vec2(1.48,0.86));
                light = 0.109+0.198*bell((uv.x+1.45)*0.7)+0.29*pool((uv-vec2(-1.2,-0.58))/vec2(0.90,0.093));
                shade = (1.0-smoothstep(2.71,2.77,p.y))*smoothstep(-0.94,-0.84,p.x-0.155*p.y+0.132)*0.89;
                weight = smoothstep(0.289,0.46,-uv.y+uv.x*.048);
            } else {
                ambient = 0.022+0.061*pool(uv*0.6)+0.35*pool((uv-vec2(0.09,0.47))/vec2(1.22,0.26));
                float cut = smoothstep(-0.78,-0.58,p.x+0.94*(p.y+2.0))*smoothstep(-1.32,-1.01,-p.x-0.94*(p.y+2.0));
                light = 0.023+cut*(0.42+0.41*pool((p-vec2(0.55,-2.86))/vec2(0.68,1.90)));
                shade = 0.91*(1.0-smoothstep(1.69,1.99,-p.y));
                weight = smoothstep(0.62,1.0,-uv.y);
            }
            float contact = pool(max(abs(abs(p)-vec2(0.865,1.428))-vec2(0.115,0.082),vec2(0.0))/0.058);
            color = mix(vec3(0.974,0.974,1.073)*ambient, vec3(0.983,0.983,1.027)*light*(1.0-shade)*(1.0-0.98*contact),weight);
            if (rear) {color *= vec3(0.975,0.989,1.0);}
        } else if (finish == 1) {
            float y = 0.0;
            if (side) {
                float flank = 0.117+0.133*wash+0.19*bell((pos.z-1.28)*3.6);
                flank += 0.34*bell((pos.z+1.22)*4.9)*smoothstep(0.33,0.84,pos.y);
                flank += 0.525*smoothstep(1.62,1.88,pos.z);
                float upper = 0.46+0.39*wash+0.13*fore;
                upper -= 0.30*bell((pos.z-1.23)*4.85)*smoothstep(0.57,0.85,abs(n.x));
                upper += 0.18*bell((pos.y-0.82+0.086*pos.z)*13.5);
                y = mix(flank,upper,smoothstep(.05,.64,n.y));
                y += 0.63*fore*smoothstep(0.77,0.86,pos.y);
                y -= .21*bell((pos.z-1.26)*4.3);
                y -= 0.18*smoothstep(1.05,1.6,-pos.z)*panel;
            } else if (angle) {
                float body = 0.123+0.084*wash+0.083*fore;
                body += 0.065*bell((pos.z-0.7)*2.2)*smoothstep(0.3,0.96,pos.y);
                float top = 0.515+0.281*wash-0.262*smoothstep(1.74,2.18,pos.z);
                top += 0.088*bell((pos.z-1.67)*4.1);
                y = mix(body,top,smoothstep(0.14,0.79,n.y));
                y -= fore*smoothstep(0.55,0.77,abs(pos.x))*panel*face*0.45;
                y += 0.043*strip+0.06*edge;
            } else if (front) {
                float bonnet = 0.289 + 0.214*left+0.078*smoothstep(1.8,2.23,pos.z);
                float lateral = 0.104+0.68*left + 0.074*max(n.z,0.0);
                y = mix(bonnet,lateral,smoothstep(0.2,0.59,abs(n.x)));
                y += 0.17*edge+0.034*strip;
                if (pos.y>.79 && pos.z>0.2) {y = .83+.17*left;}
                y *= 0.16+0.84*smoothstep(-.84,.0,pos.z);
            } else {
                float spot = beam*(0.565+0.18*bell((pos.x-0.47)*2.3));
                y = 0.024+0.047*panel+spot;
                y += 0.07*strip+0.083*edge;
                y *= 1.0-0.66*smoothstep(-1.62,-0.88,pos.z);
            }
            color = mix(cool,vec3(1.007,0.996,0.994),smoothstep(.24,.87,y))*max(.027,y);
        } else if (finish == 2) {
            float h = pos.y-lift;
            float sheen = 0.0;
            if (side) {
                sheen = 0.745*bell((pos.z-0.99)*1.37)*(1.0-smoothstep(.745,1.14,h));
                sheen += 0.062*smoothstep(.30,.33,r.y);
            } else if (angle) {
                float bank = -pos.x+.52*(h-.86)+.09*r.x;
                sheen = (0.12+0.19*smoothstep(.73,1.19,h))*smoothstep(-.07,.47,bank);
                sheen += (0.036 + 0.064*smoothstep(.09,.18,r.y))*face;
            } else if (front) {
                sheen = 0.064*(1.0-smoothstep(.73,1.24,h))*(0.47+left)+.03*left;
                sheen *= 0.56+0.44*(1.0-smoothstep(-.12,-.09,pos.x));
            }
            color = vec3(.076,.057,.058)+vec3(1.0,.86,.78)*(sheen+.012*strip);
            if (rear) {color = vec3(.017,.02,.03)+vec3(.033,.036,.046)*bell((r.y-.54)*3.8);}
        } else if (finish == 3) {
            color = vec3(.74,.002,.006)+vec3(.26,.033,.22)*smoothstep(-.28,.943,pos.x);
        } else if (finish == 4) {
            color = vec3(1.0,.992,.949);
        } else {
            if (side) {color *= 0.91+0.54*fore+0.21*strip;}
            if (angle) {color *= 0.75+0.48*fore+0.31*strip;}
            if (front) {color *= 0.40+1.18*left;}
            if (rear) {color *= .07+.66*beam; color += vec3(.082,.088,.097)*beam*strip;}
        }
    }
    // Neutral inspection lighting for event camera views.
    if (reference_view >= 5) {
        if (finish==1) {
            color = vec3(0.91,0.935,0.94)*(0.43+0.28*abs(n.y)+0.19*key+0.10*strip+0.07*edge);
        }
        if (finish==2) {color=vec3(.035,.048,.063)+vec3(.07)*strip;}
        if (finish==0) {color*=1.4;}
    }
    // Pearl white retains a diffuse floor in shadow and cool clear-coat reflections.
    vec3 grain = has_map ? texture(surface_map, UV).rgb : vec3(1.0);
    if (finish == 1) {
        float lit = clamp(dot(color, vec3(.2126,.7152,.0722)), 0.0, 1.0);
        float white = .245 + .724*sqrt(lit) + .042*strip + .027*edge;
        vec3 paint = mix(vec3(.925,.946,1.0),vec3(1.0,.999,.993),smoothstep(.40,.91,white));
        color = paint*white*grain/.95;
    } else if (finish == 0 && has_map) {
        color *= grain;
    }
    // Inspection softbox fades in as the camera passes beneath the chassis.
    if (finish == 0 && reference_view == 0) {
        float under = smoothstep(.06,.65,-eye.y);
        float rake = max(0.0,dot(n,normalize(vec3(.51,-.78,.37))));
        float glint = bell((r.z + .18)*3.4);
        color = mix(color, color*(1.5 + .95*rake) + vec3(.05,.061,.08)*glint, under);
    }
    ALBEDO = OUTPUT_IS_SRGB ? color : pow(color,vec3(2.2));
}
