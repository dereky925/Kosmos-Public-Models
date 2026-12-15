// Local coordinates in km, with the updraft at the origin.
uniform vec2 cell_km = vec2(0.,-16.);
uniform float maturity : hint_range(0.,1.) = 1.;
uniform float discharge : hint_range(0.,1.) = 0.;
uniform float strike_side = 1.;
uniform float precipitation : hint_range(0.,1.) = 1.;

uniform bool bows = true;

// Approximate the spread of visible wavelengths over scattering angle.
// Both arcs are centred on the antisolar direction in world space.
vec3 bow_spectrum(float x){
    vec3 d=(vec3(x)-vec3(.82,.525,.21))/vec3(.244,.204,.237);
    return exp(-d*d)+vec3(.42,.22,.0)*exp(-pow(abs(x-.668)*9.,2.))+vec3(.34,.025,.09)*exp(-pow(abs(x)*6.,2.));
}
vec3 scatter_rain(vec3 color,vec3 rd,vec3 sun,float water){
    if(!bows || water<=.0001 || sun.y<.015) return color;
    float angle=degrees(acos(clamp(-dot(rd,sun),-1.,1.)));
    if(angle>56.) return color;
    float energy=(1.-exp(-water*2.0))*smoothstep(.015,.19,sun.y);
    float band=smoothstep(42.1,42.9,angle)*(1.-smoothstep(49.6,50.9,angle));
    vec3 spectrum=bow_spectrum((angle-39.7)/2.6);
    spectrum+=.245*bow_spectrum((54.-angle)/3.55);
    float interior=1.-smoothstep(39.1,41.,angle);
    return color*(1.-.19*energy*band)+energy*(.222*spectrum+vec3(.022,.026,.031)*interior);
}

float billow(vec3 q){
    return sample_field(q)-.5;
}

float storm_density(vec3 p, bool fine){
    float y=p.y;
    float h=y/10.5;
    float up=seconds*.004;
    vec3 q=p*vec3(.048,.055,.048)+vec3(.22+pattern*.25,.34-up,.14);
    float n=billow(q);
    float f=billow(q*2.7);
    float texture_d=.92*n+.45*f;
    float bias=(cover-.55)*.87;
    float growth=mix(.30,1.,maturity);
    // Rising turrets with a sheared, spreading crown.
    float top=h/growth;
    float spread=smoothstep(.69,.92,top)*maturity;
    vec2 core=p.xz-vec2(-1.4+h*2.2+spread*2.0,0.);
    vec2 radius=vec2(4.3,4.3)+vec2(5.7,1.9)*spread;
    float body=1.-length(core/radius)+texture_d+bias;
    float cap=(1.-top)*6.2+.30*n+.16*f;
    body=min(body,cap);
    body=min(body,(y-1.6)*1.9+.45*n+.18*f);
    vec3 flank=p-vec3(-4.,4.15*growth,1.);
    float towers=1.-length(flank/vec3(2.6,3.0*growth,2.25))+texture_d*.78;
    body=max(body,towers);
    // Broad rain base and windward shelf. The crescent curls downward at its lip.
    float shelf=formation==10?1.:.12;
    float arc=p.z+.047*p.x*p.x+.7*n;
    float edge=4.6+shelf*4.9+.65*f;
    float rim=exp(-pow(abs(arc-edge)*.66,2.));
    float band=1.68+.052*arc-.60*rim+.11*sin(p.x*1.35);
    float bank=1.-length(vec2(p.x*.129,(p.z-2.)/(edge-1.)));
    float lower=min(bank+.45*texture_d,(y-band)*1.45+.65*texture_d);
    lower=min(lower,3.8-y+2.1*texture_d);
    float lip=1.-length(vec2((arc-edge)*.57,(y-band-.48)*1.58));
    lip=min(lip,1.-abs(p.x)*.085)+texture_d*.52;
    lip=min(lip,1.-.011*p.x*p.x+.45*texture_d);
    float d=max(body,max(lower,lip+1.14*(shelf-1.))-.95*(1.-maturity));
    float tower2=1.-length((p-vec3(2.4,3.8*growth,1.65))/vec3(2.5,2.8*growth,2.2));
    d=max(d,tower2+.76*texture_d);
    d=max(d,1.-length((p-vec3(-4.8,3.1*growth,.25))/vec3(2.4,1.6*growth,2.85))+.6*texture_d);
    // Lobes hanging below the underside of a downwind anvil.
    if(formation==11){
        vec2 w=p.xz+vec2(n,f)*.79;
        float wave=cos(3.45*w.x)*cos(3.15*w.y)+.37*cos(5.*w.y+2.4*w.x);
        float pouches=smoothstep(-.33,1.2,wave);
        float ceiling=3.65-.88*pouches+.24*n;
        float blanket=min(1.-length((p.xz-vec2(1.,4.))/vec2(12.,7.)),min((y-ceiling)*1.1,(5.45-y)*.78));
        d=max(d,blanket+.16*texture_d-.73*(1.-maturity));
    }
    float wisps=sample_field(q*1.46+vec3(.4,.6,.02));
    float banks=1.-length(vec2((y-2.4)*.93,(p.z+4.8)*.25));
    banks=min(banks,.79-abs(p.x)*.067);
    d=max(d,banks+wisps-1.14+.9*texture_d);
    if(fine && d>-.28){
        float small=billow(q*7.6+vec3(.0,up*2.,.0));
        d+=.24*small+.092*billow(q*19.5);
    }
    float boundary=max(abs(p.x)-12.,max(p.z-11.,-p.z-8.));
    return smoothstep(-.085,.38,d)*smoothstep(.01,.34,y)*(1.-smoothstep(.0,1.9,boundary));
}

float rain_mass(vec3 p){
    vec2 a=p.xz+vec2(.33,.14)*(p.y-.5);
    float core=length((a-vec2(-1.,1.45))/vec2(4.5,3.35));
    float second=length((a-vec2(4.2,2.1))/vec2(1.35,1.8));
    float mask=1.-smoothstep(.24,1.15,min(core,second));
    float streak=sample_field(vec3(a*.36,p.y*.018+seconds*.005));
    float band=sample_field(vec3(a*vec2(1.29,.37),.5));
    return mask*(.12+.88*streak)*(.35+.8*band)*smoothstep(.28,.96,maturity)*precipitation;
}

vec3 storm(vec3 eye,vec3 rd,vec3 sun,vec3 bg){
    vec3 o=eye;
    o.xz+=offset_km-cell_km-wind_mps*seconds*.001;
    // Intersect a bounded cell. Integrate the rain and cloud in the same order.
    vec3 inv=1./(mix(vec3(-1.),vec3(1.),step(vec3(0.),rd))*max(abs(rd),vec3(.0001)));
    vec3 a=(vec3(-14.,0.,-10.)-o)*inv;
    vec3 b=(vec3(14.,11.6,13.)-o)*inv;
    vec3 lo=min(a,b);
    vec3 hi=max(a,b);
    float first=max(0.,max(lo.x,max(lo.y,lo.z)));
    float last=min(hi.x,min(hi.y,hi.z));
    if(last<=first) return bg;
    float tau=1.;
    float water=0.;
    vec3 accum=vec3(.0);
    float len=last-first;
    vec3 lateral=vec3(strike_side*1.6-.55,2.2,formation==10?8.1:4.15);
    vec3 warm=mix(vec3(2.7,1.14,.46),vec3(1.85,1.78,1.68),smoothstep(.11,.52,sun.y));
    vec3 ambient=mix(vec3(.13,.095,.18),vec3(.14,.205,.31),smoothstep(.08,.55,sun.y));
    float phase=1.+.62*pow(max(0.,dot(rd,sun)),4.);
    float stride=len/float(steps);
    float proximity=(1.-smoothstep(.0,2.5,first))*smoothstep(.55,1.9,o.y);
    float dt=1./float(steps);
    for(int i=0;i<steps;i++){
        float u=(float(i)+.5)*dt;
        float t=first+len*mix(u,u*(.17+.83*u),proximity);
        stride=len*dt*mix(1.,.17+1.66*u,proximity);
        vec3 p=o+rd*t;
        float d=storm_density(p,true);
        float rain=0.;
        if(p.y<2.65) rain=rain_mass(p)*(1.-smoothstep(1.8,2.65,p.y));
        float turbulence=.0;
        if(proximity>.001 && t<1.8 && d>.001){
            vec3 eddy=p*vec3(.85,1.22,.94)-seconds*vec3(.014,.026,.004);
            turbulence=(billow(eddy)+.4*billow(eddy*3.54))*(1.-smoothstep(.55,1.8,t))*proximity;
            d*=clamp(.7+1.65*turbulence,.16,1.1);
        }
        float weight=d*extinction+rain*1.7;
        if(weight>.0002){
            float h=clamp(p.y*.094,0.,1.);
            float optical=0.;
            if(d>.0001){
                float dist=.13;
                for(int j=0;j<5;j++){
                    optical+=storm_density(p+sun*dist,false)*dist;
                    dist=dist*2.08+.03;
                }
            }
            float direct=.84*exp(-4.25*optical)+.16*exp(-.66*optical);
            vec3 lit=ambient*(.28+1.65*h)+warm*phase*direct*(.59+.58*h);
            lit*=max(.22,1.+1.6*turbulence);
            lit+=ambient*proximity*(.21+.41*rd.y+.45*pow(max(0.,dot(rd,sun)),3.));
            lit=mix(lit,vec3(.095,.135,.195),rain*1.7/weight);
            if(discharge>.001){
                vec3 diff=p-lateral;
                lit+=vec3(.49,.57,1.)*discharge*2.85*exp(-dot(diff,diff)*.33);
            }
            float fog=1.-exp(-.009*max(t-1.,0.));
            lit=mix(lit,bg,fog*.68);
            float alpha=1.-exp(-stride*weight);
            // Integrate droplets in front of the opaque part of the cloud.
            if(rain>.001 && bows){
                float sunlit=smoothstep(-.85,1.25,p.z*sun.z+p.x*sun.x+.4);
                water+=tau*rain*stride*sunlit*(1.-smoothstep(.03,.47,d));
            }
            accum+=tau*alpha*lit;
            tau*=1.-alpha;
            if(tau<.005) break;
        }
    }
    vec3 result=scatter_rain(accum+bg*tau,rd,sun,water);
    // A world-space return stroke below the illuminated cloud.
    if(discharge>.025 && abs(rd.z)>.01){
        float t=(lateral.z-o.z)/rd.z;
        vec3 pt=o+t*rd;
        if(t>0. && pt.y>0. && pt.y<1.83 && o.z>lateral.z){
            float x=pt.x-lateral.x+.19*(1.65-pt.y);
            float z=pt.y;
            float seed=strike_side*8.;
            float line=.095*sin(z*7.+seed)+.042*sin(z*21.7)+.025*sin(54.*z-seed)+.009*sin(115.*z);
            float dx=abs(x-line);
            float branch=abs(x-line*.47-.56*(.92-z)-.025*sin(z*37.));
            float width=max(.003,.00091*t);
            float bolt=exp(-dx/width)+.19*exp(-dx/(width*5.));
            bolt+=.38*exp(-branch/width)*smoothstep(.36,.88,z)*(1.-smoothstep(.86,.96,z));
            result+=vec3(.54,.65,1.)*bolt*discharge*3.2*(1.-smoothstep(1.1,1.82,z));
        }
    }
    return result;
}
