shader_type spatial;
render_mode cull_disabled,diffuse_lambert_wrap;
uniform bool foliage;
uniform float height;
uniform float breeze;
varying vec3 pos;
varying float exposure;
varying vec3 radial;
varying vec3 tint;
void vertex(){
    pos=VERTEX;
    radial=MODEL_NORMAL_MATRIX*vec3(pos.x,pos.y-height*.6,pos.z);
    float h=VERTEX.y/height;
    float p=dot(MODEL_MATRIX[3].xz,vec2(.318,.772));
    exposure=.47+.53*smoothstep(.0,.87,h);
    tint=mix(vec3(.74,.86,.91),vec3(1.18,1.04,.78),fract(p));
    if(foliage){
        VERTEX.xz+=vec2(.003,.001)*min(height,14.)*h*breeze*(sin(TIME*1.7+p+pos.y*.42)+.25*sin(TIME*3.6+pos.x*2.1));
    }
}
void fragment(){
    vec3 base=COLOR.rgb;
    if(foliage){
        vec3 outer=normalize(mat3(VIEW_MATRIX)*radial);
        vec3 n=dot(NORMAL,outer)<0.? -NORMAL:NORMAL;
        NORMAL=normalize(mix(n,outer,.23));
        ALBEDO=base*tint*exposure;
        BACKLIGHT=ALBEDO*vec3(1.67,1.43,.71);
        EMISSION=ALBEDO*vec3(.13,.14,.06);
        AO=exposure;
        SPECULAR=.14;
        ROUGHNESS=.75;
    }else{
        float a=dot(pos.xz,vec2(84.,63.))+sin(pos.y*5.+pos.z*14.)*1.7;
        float f=sin(a)*sin(a*.57+pos.y*3.)+.44*sin(3.2*a);
        float furrow=sin(2.12*a+sin(pos.y*12.))*sin(a*.24+pos.y);
        ALBEDO=base*(.94+.23*f+.18*furrow)*smoothstep(-.045,.055,pos.y/height);
        ROUGHNESS=.93;
        SPECULAR=.09;
    }
}
