shader_type sky;
uniform sampler2D grain : repeat_enable,filter_linear;
void sky(){
    vec2 p=EYEDIR.xz/max(.035,EYEDIR.y+.095);
    float a=textureLod(grain,p*.009,0.).r*.51+textureLod(grain,p*.018,0.).r*.25+textureLod(grain,p*.045,0.).r*.14+textureLod(grain,p*.085,0.).r*.07+textureLod(grain,p*.18,0.).r*.03;
    vec3 clear=mix(vec3(.78,.88,1.),vec3(.21,.465,.78),smoothstep(.02,.55,EYEDIR.y));
    COLOR=mix(clear,mix(vec3(.65,.77,.89),vec3(1.55,1.56,1.58),a),.9*smoothstep(.44,.69,a));
}
