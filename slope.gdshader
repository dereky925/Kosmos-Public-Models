shader_type spatial;
render_mode cull_disabled;
uniform sampler2D grain : repeat_enable,filter_linear_mipmap;
uniform bool detailed=false;
uniform sampler2D contacts : filter_linear_mipmap, repeat_disable;
varying vec3 p;
void vertex(){p=VERTEX;}
void fragment(){
    vec2 uv=p.xz;
    float field=texture(grain,uv*.0013).r*.65+texture(grain,uv*.006).r*.35;
    float tuft=texture(grain,uv*.023).r;
    float speck=texture(grain,uv*.205).r;
    vec3 green=mix(vec3(.045,.082,.022),vec3(.14,.185,.039),smoothstep(.22,.84,field));
    ALBEDO=green*(.46+.68*tuft+.43*speck)*mix(1.,.42,smoothstep(4.,44.,p.y));
    if(detailed){
        vec2 shade=texture(contacts,uv/48.+.5).rg;
        float warmth=.5+.5*sin(.39*uv.x+.25*uv.y+.6*sin(.92*uv.y));
        float litter=smoothstep(.13,.58,shade.g+.24*(speck-.5)+.27*(tuft-.5));
        vec3 soil=mix(vec3(.024,.017,.008),vec3(.098,.064,.028),tuft);
        float edge=1.-smoothstep(20.,24.,max(abs(uv.x),abs(uv.y)));
        vec3 turf=ALBEDO*mix(vec3(.41,.52,.48),vec3(.68,.55,.44),warmth*warmth);
        ALBEDO=mix(ALBEDO,mix(turf,soil,litter)*shade.r,edge);
        AO=mix(1.,shade.r,.46*edge);
    }
    ROUGHNESS=.96;
    SPECULAR=.04;
}
