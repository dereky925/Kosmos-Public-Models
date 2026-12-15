shader_type spatial;
render_mode cull_disabled,diffuse_lambert_wrap;
varying float variation;
void vertex(){
    vec2 p=MODEL_MATRIX[3].xz;
    variation=.83+.17*sin(p.x*1.4+p.y*.66)+.12*sin(p.x*2.-p.y);
    VERTEX.x+=max(VERTEX.y,0.)*.14*sin(TIME*2.4+p.x*.74+p.y);
}
void fragment(){
    NORMAL=mat3(VIEW_MATRIX)*vec3(.025,.998,.04);
    ALBEDO=COLOR.rgb*variation;
    SPECULAR=.06;
    ROUGHNESS=.92;
    BACKLIGHT=ALBEDO*.36;
}
