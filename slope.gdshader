shader_type spatial;
render_mode cull_disabled;
uniform sampler2D grain : repeat_enable,filter_linear_mipmap;
varying vec3 p;
void vertex(){p=VERTEX;}
void fragment(){
    vec2 uv=p.xz;
    float field=texture(grain,uv*.0013).r*.65+texture(grain,uv*.006).r*.35;
    float tuft=texture(grain,uv*.023).r;
    float speck=texture(grain,uv*.205).r;
    vec3 green=mix(vec3(.045,.082,.022),vec3(.14,.185,.039),smoothstep(.22,.84,field));
    ALBEDO=green*(.46+.68*tuft+.43*speck)*mix(1.,.42,smoothstep(4.,44.,p.y));
    ROUGHNESS=.96;
    SPECULAR=.04;
}
