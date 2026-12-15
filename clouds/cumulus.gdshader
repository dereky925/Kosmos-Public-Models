shader_type sky;
render_mode use_half_res_pass;

// Units are km in the marcher and metres at the camera.
uniform sampler3D field : repeat_enable, filter_linear;
uniform vec3 to_sun = vec3(0.66,0.55,-0.51);
uniform float cover : hint_range(0.0,1.0) = 0.54;
uniform float base_m = 1100.0;
uniform float depth_m = 1250.0;
uniform vec2 wind_mps = vec2(17.,3.);
uniform float seconds = 0.;
uniform vec2 offset_km = vec2(0.0);
uniform int steps : hint_range(12,96) = 44;

uniform int formation = 0;
uniform float extinction = 13.;
uniform float veil = 0.08;
uniform float pattern = 0.;
uniform bool landscape = false;

float sample_field(vec3 p){
    return textureLod(field,p,0.).r;
}

// Wind-stretched ice filaments, independent of the lower weather.
vec3 high_clouds(vec3 bg, vec3 eye, vec3 rd, vec3 sun){
    float height=8.7-eye.y;
    if (abs(rd.y)<.015 || height*rd.y<0. || veil<.001) return bg;
    float t=height/rd.y;
    vec2 uv=(eye.xz+rd.xz*t+offset_km-vec2(.043,.012)*seconds);
    uv=mat2(vec2(.94,.342),vec2(-.342,.94))*uv;
    float w=sample_field(vec3(uv*.025,4.31));
    uv.y+=w*1.8+.35*sin(uv.x*.52)+.20*sample_field(vec3(uv*.17,.24));
    uv.x+=.8*sample_field(vec3(uv*.12,.14));
    vec3 q=vec3(uv*vec2(.031,.127),.6+pattern*.16);
    float n=sample_field(q)*.66+sample_field(q*2.9)*.24+sample_field(q*6.1)*.10;
    float a=smoothstep(.435,.80,n+.52*(w-.5)+.28*(cover-.5));
    float warmth=1.-smoothstep(.0,.39,sun.y);
    vec3 tint=mix(vec3(1.42,1.54,1.72),vec3(2.35,1.02,.55),warmth);
    return mix(bg,tint,veil*a*.89*(1.-smoothstep(28.,90.,t)));
}

// Aerial background for the standalone sky study only.
#include "res://clouds/storm.gdshaderinc"

vec3 land(vec3 sky,vec3 eye,vec3 rd){
    if(!landscape || rd.y>=-.0001 || eye.y<=.12) return sky;
    float range=-eye.y/rd.y;
    vec2 coord=eye.xz+range*rd.xz;
    vec3 q=vec3(coord*.022,.125);
    float n=sample_field(q)+.34*(sample_field(q*2.4)-.5)+.15*(sample_field(q*8.)-.5);
    float grain=sample_field(q*25.)+.45*sample_field(q*57.);
    vec3 ground=mix(vec3(.028,.062,.055),vec3(.17,.19,.076),smoothstep(.4,.75,n+.15*(grain-.65)));
    ground*=.57+.6*grain;
    ground=mix(vec3(.018,.062,.094),ground,smoothstep(.318,.332,n));
    float occlusion=sample_field(vec3((coord+offset_km-wind_mps*seconds*.001)*.148,.04));
    if(formation>=9){
        vec2 local=coord+offset_km-cell_km-wind_mps*seconds*.001;
        vec2 displaced=local+normalize(to_sun).xz*3.8;
        float shade=length(displaced/vec2(8.,6.))+.44*(occlusion-.5);
        ground*=mix(1.,.17,(1.-smoothstep(.68,1.21,shade))*maturity);
    }else{
        ground*=mix(1.,.35,smoothstep(.39,.66,occlusion));
    }
    float haze=1.-exp(-.039*range);
    vec3 distance_color = mix(sky, vec3(.34,.53,.77),smoothstep(.012,.29,-rd.y));
    return mix(sky,mix(ground,distance_color,haze),smoothstep(.12,.45,eye.y));
}

float density(vec3 p,float h,bool detailed,float fine){
    vec3 q=p*vec3(.151,.131,.151);
    q.x-=h*.032;
    float bias=(cover-.5)*.48;
    float d;
    if(formation==2){
        // Wave rows of small midlevel cells.
        q=p*vec3(.37,.24,.46);
        float waves=sin(p.z*4.8+p.x*1.9+sample_field(q*.19)*4.);
        d=sample_field(q)-.515+bias+.096*waves-.55*abs(h-.49);
    }else if(formation==3){
        q=p*vec3(.245,.18,.185);
        d=sample_field(q)-.49+bias-.48*abs(h-.43)+.16*(sample_field(q*.36)-.5);
    }else if(formation==4){
        q=p*vec3(.084,.14,.073);
        d=.13+bias+.48*(sample_field(q)-.5)-.55*abs(h-.47);
    }else if(formation==5){
        // Moist core, rising lobes and a downwind spreading top.
        q=p*vec3(.085,.055,.085);
        float top=smoothstep(.68,.91,h);
        vec2 core=(p.xz-vec2(-2.65+h*1.35+top*1.8,-5.6))/vec2(2.45+top*2.1,2.65+top*.63);
        float eddy=sample_field(q*1.36+pattern*.31);
        d=.29-.39*length(core)+bias+.49*(eddy-.5)+.12*top;
        d=max(d,(sample_field(q*1.8)-.69+bias)-h*1.42);
    }else if(formation==6){
        // A standing wave with several gently bent, stacked lenses.
        vec2 a=(p.xz-vec2(-1.5+1.1*h,-6.6))/vec2(4.1,1.69);
        float r=dot(a,a);
        float z=h+.16*r+.034*p.x+.035*(sample_field(q-vec3(.003*seconds,0.,0.))-.5);
        float gap=min(abs(z-.36),min(abs(z-.586),abs(z-.785)));
        d=.185-gap*2.64-.168*r+bias+.046*(sample_field(q*1.5)-.5);
        return smoothstep(-.022,.110,d);
    }else if(formation==7){
        q=p*vec3(.092,.14,.13);
        float front=smoothstep(-4.,3.,p.x+.25*p.z+1.25);
        d=.66*(sample_field(q)-.5)+.13+bias-front*.36-.47*abs(h-.48);
    }else{
        // Modulate the smaller cells with broad patches of clear sky.
        vec3 region=q*.27+vec3(.18,.25,.55);
        float weather=sample_field(region)-.5;
        q.y+=weather*.15;
        q.x+=.14*(sample_field(region.yzx)-.5);
        d=sample_field(q)-.53+bias+.44*weather-.32*smoothstep(.21,1.,h-.38*weather)-.18*(1.-smoothstep(.0,.12,h));
    }
    if(detailed && d>-.11 && fine>.01){
        d+=smoothstep(-.11,.0,d)*fine*((sample_field(q*3.8+vec3(.0,.0,seconds*.00045))-.54)*.31
           +(sample_field(q*13.2)-.55)*.095*fine*fine);
    }
    return clamp(d*5.,0.,1.)*smoothstep(.0,.09,h)*(1.-smoothstep(.80,1.,h));
}

vec3 air(vec3 rd,vec3 sun){
    float y=max(rd.y,0.);
    float light=smoothstep(-.07,.38,sun.y);
    float facing=max(dot(rd,sun),0.);
    vec3 horizon=mix(vec3(1.65,.67,.32),vec3(.75,1.025,1.38),light);
    vec3 blue=mix(vec3(.11,.14,.32),vec3(.036,.196,.53),light);
    float aerial=smoothstep(250.,2600.,POSITION.y);
    vec3 sky=mix(horizon,blue,1.-exp(-y*(3.95+6.2*aerial)));
    sky+=vec3(1.0,.83,.65)*(.32*pow(facing,7.)+.65*pow(facing,130.)+9.*smoothstep(.999955,.99999,facing));
    return mix(vec3(.47,.66,.9),sky,smoothstep(-.29,0.,rd.y));
}

vec3 march(vec3 origin, vec3 rd, vec3 sun, vec3 bg){
    float depth=depth_m*.001;
    float slope=abs(rd.y)>.0001?rd.y:.0001;
    float t0=-origin.y/slope;
    float t1=(depth-origin.y)/slope;
    float start=max(0.,min(t0,t1));
    float end=min(36.,max(t0,t1));
    if(end<=start) return bg;
    // Cluster samples near the eye in long, nearly horizontal views.
    float curve=mix(1.6,.19,smoothstep(.0,.8,start));
    int count=steps;
    float above = smoothstep(.66,1.10,origin.y/depth);
    count+=int(above*float(min(96-steps,40)));
    curve=mix(curve,.075,above);
    float rate=log(1.+(end-start)*curve)/float(count);
    float ratio=exp(rate);
    float stride=(ratio-1.)/curve;
    float near_edge=start;
    float transmission=1.;
    vec3 radiance=vec3(0.);
    float facing=max(dot(rd,sun),0.);
    float forward=pow(facing,10.);
    float phase=.92+.42*facing+2.6*forward;
    float light=smoothstep(.03,.40,sun.y);
    vec3 sunlight=mix(vec3(1.7,.56,.21),vec3(1.57,1.45,1.31),light);
    vec3 skylight=mix(vec3(.28,.22,.32),vec3(.53,.72,1.),light);
    for(int i=0; i<count; i++){
        // Vary the phase along each ray, never with screen pixel position.
        float t=near_edge+stride*(.5+.23*(fract(float(i)*.618034)-.5));
        vec3 p=origin+t*rd;
        float h=p.y/depth;
        float d=density(p,h,true,1.-smoothstep(.016,.112,stride));
        if(d>.001){
            float shadow=0.;
            float ray=clamp(depth*.043,.018,.095);
            for(int j=0;j<5;j++){
                vec3 l=p+sun*ray;
                if(l.y>depth) break;
                shadow+=density(l,l.y/depth,false,0.)*ray;
                ray=ray*1.94+.016;
            }
            float direct=.78*exp(-shadow*8.5)+.22*exp(-shadow*1.8);
            vec3 lit=skylight*(.30+.47*h)+sunlight*phase*direct;
            if(above>.001){
                float scatter=.18+.82*exp(-shadow*6.5);
                lit=mix(lit,skylight*(.15+.45*h)+sunlight*(.60+.7*h)*scatter,above);
            }
            lit*=mix(1.,.69,smoothstep(.0,.48,-rd.y));
            if(formation==7) lit*=vec3(.35,.41,.51);
            if(formation==4) lit*=.77;
            float haze=1.-exp(-.058*max(t-1.,0.));
            haze=max(haze,smoothstep(12.,32.,t));
            lit=mix(lit,bg,haze);
            float a=1.-exp(-d*min(stride,.55)*extinction);
            radiance+=transmission*a*lit;
            transmission*=1.-a;
            if(transmission<.012) break;
        }
        near_edge+=stride;
        stride*=ratio;
    }
    return radiance+bg*transmission;
}

void sky(){
    vec3 s=normalize(to_sun);
    vec3 clear=air(EYEDIR,s);
    if(AT_CUBEMAP_PASS){
        COLOR=clear;
    }else if(AT_HALF_RES_PASS){
        vec3 o=POSITION*.001;
        clear=land(clear,o,EYEDIR);
        if(o.y<8.7) clear=high_clouds(clear,o,EYEDIR,s);
        if(formation>=9){
            COLOR=storm(o,EYEDIR,s,clear);
        }else{
        o.y-=base_m*.001;
        o.xz+=offset_km;
        if(formation!=6) o.xz-=wind_mps*(seconds*.001);
        vec3 c=clear;
        if(formation!=1) c=march(o,EYEDIR,s,clear);
        if(POSITION.y>=8700.) c=high_clouds(c,POSITION*.001,EYEDIR,s);
        COLOR=c;
        }
    }else{
        COLOR=HALF_RES_COLOR.rgb;
    }
}
