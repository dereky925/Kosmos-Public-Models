shader_type spatial;
uniform vec3 base : source_color;
uniform float size_m;
uniform sampler2D canopy : repeat_disable,filter_linear_mipmap;
uniform sampler2D grain : repeat_enable,filter_linear_mipmap;
varying vec3 p;
void vertex(){
    vec2 q=VERTEX.xz/size_m;
    float r=length(q);
    float a=sin(q.x*1.42+q.y*.74)*cos(q.y*1.82);
    VERTEX.y=size_m*(.11*a*smoothstep(1.5,4.,r)+smoothstep(5.,16.,r)*(2.5+sin(q.x*.6)+.7*cos(q.y*.75)+.32*a+.2*sin(q.x*3.1)));
    p=VERTEX;
}
void fragment(){
    vec2 uv=p.xz;
    float f=texture(grain,uv*.002).r*.62+texture(grain,uv*.014).r*.38;
    float d=texture(grain,uv*.12).r;
    vec3 n=normalize(cross(dFdx(p),dFdy(p)));
    if(n.y<0.)n=-n;
    NORMAL=mat3(VIEW_MATRIX)*n;
    ALBEDO=mix(base,vec3(.17,.105,.054),smoothstep(.46,.87,f)*.74)*(.42+f*.67+d*.48);
    vec2 q=uv/(6.*size_m)+vec2(.5,280./384.);
    float mask=texture(canopy,q).r;
    vec2 edge=smoothstep(vec2(.0),vec2(.09),min(q,1.-q));
    mask=mix(1.,mask,edge.x*edge.y);
    float grit=texture(grain,uv*.49).r;
    ALBEDO*=mask*(.73+.48*grit+.1*d);
    AO=mask;
    ROUGHNESS=.97;
    SPECULAR=.06;
}
