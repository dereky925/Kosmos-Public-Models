shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D atlas : source_color,filter_linear_mipmap,repeat_disable;
uniform vec2 tile;
varying vec3 tint;
varying float light;
void vertex(){
    vec2 q=MODEL_MATRIX[3].xz;
    float r=fract(dot(q,vec2(.421,.612)));
    tint=mix(vec3(.67,.83,.70),vec3(1.23,1.25,.79),r);
    if(tile.x>1.5) tint*=vec3(.77,.91,.78);
    light=INSTANCE_CUSTOM.r;
    if(INSTANCE_CUSTOM.g>.5)UV.x=1.-UV.x;
}
void fragment(){
    vec4 c=texture(atlas,(vec2(.5+(UV.x-.5)*.60,UV.y)+tile)/3.);
    ALPHA=c.a;
    ALPHA_SCISSOR_THRESHOLD=.33;
    float lit=smoothstep(.05,.43,1.-UV.y-.58*(1.-light)+.15*(.5-UV.x));
    vec3 fill=mix(vec3(.12,.185,.24),vec3(1.0),lit);
    float side=smoothstep(.31,.66,UV.x);
    vec3 haze=mix(vec3(.76,.83,.90),vec3(1.36,1.22,.85),1.-side);
    ALBEDO=c.rgb*tint*fill*haze*(.54+.63*light);
}
