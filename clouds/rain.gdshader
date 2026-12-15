shader_type canvas_item;
render_mode unshaded;
uniform float rain = 0.;
uniform float clock_s = 0.;
float streaks(vec2 p,float speed,float seed){
    p.x+=1.65*p.y;
    p.y+=fract(sin(floor(p.x)*17.717)*455.12);
    p.y-=clock_s*speed;
    vec2 cell=floor(p);
    vec2 r=fract(p);
    float n=fract(sin(dot(cell,vec2(17.3,113.17))+seed)*4375.56);
    float x=abs(r.x-(.1+.8*n));
    return (1.-smoothstep(.01,.062,x))*smoothstep(.17,.7,r.y)*(1.-smoothstep(.7,.82,r.y))*step(.68,n);
}
void fragment(){
    vec2 p=UV*vec2(112.,10.);
    float drops=streaks(p,16.,2.)+.72*streaks(p*1.74,21.,5.);
    COLOR=vec4(.72,.80,.93,rain*(.018+.25*drops));
}
