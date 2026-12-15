shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D atlas : source_color,filter_linear_mipmap,repeat_disable;
uniform vec2 tile;
uniform vec2 grid=vec2(5.,3.);
uniform float width=.75;
varying vec3 tint;
void vertex(){
    float f=fract(dot(MODEL_MATRIX[3].xz,vec2(.421,.612)));
    tint=mix(vec3(.64,.83,.8),vec3(1.32,1.13,.88),f);
}
void fragment(){
    vec4 c=texture(atlas,(vec2(.5+(UV.x-.5)*width,UV.y)+tile)/grid);
    ALPHA=c.a;
    ALPHA_SCISSOR_THRESHOLD=.35;
    ALBEDO=c.rgb*tint;
}
