"""Prueba de estilo: kart del juego en 3 versiones (original, toon+contorno, toon suave+silueta).
Uso: PORT=8099 node server/server.js &  python3 art/estilo-test/toon_test.py  -> /tmp/estilo_{A,B,C}.png"""
from playwright.sync_api import sync_playwright
HOOK="window.__t={get K(){return K},get scene(){return scene},B};"
TOON_JS = r"""
(opts)=>{const t=__t,B=t.B,sc=t.scene,k=t.K[0];
 if(!window.__orig){window.__orig=new Map();k.n.getChildMeshes().forEach(m=>window.__orig.set(m,m.material))}
 const VS=`precision highp float;attribute vec3 position;attribute vec3 normal;attribute vec2 uv;attribute vec4 color;
 uniform mat4 world;uniform mat4 worldViewProjection;varying vec3 vN;varying vec4 vC;varying vec2 vUV;varying vec3 vWP;
 void main(){vec4 wp=world*vec4(position,1.);vWP=wp.xyz;vN=mat3(world)*normal;vC=color;vUV=uv;gl_Position=worldViewProjection*vec4(position,1.);}`;
 const FS=`precision highp float;varying vec3 vN;varying vec4 vC;varying vec2 vUV;varying vec3 vWP;
 uniform vec3 base;uniform float bands;uniform float useTex;uniform float useVC;uniform float soft;uniform sampler2D tex;uniform vec3 camPos;
 void main(){vec3 n=normalize(vN);float d=clamp(dot(n,normalize(vec3(.4,.9,.3))),0.,.999);
  float q=floor(d*bands)/(bands-1.);float sh=mix(.62,1.,mix(q,d,soft));
  vec3 a=base;if(useVC>.5)a*=vC.rgb;if(useTex>.5)a*=texture2D(tex,vUV).rgb;
  float r=pow(1.-max(dot(n,normalize(camPos-vWP)),0.),3.);sh+=step(.62,r)*.12*(1.-soft);
  vec3 c=a*sh;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.3);gl_FragColor=vec4(c,1.);}`;
 const cache=new Map();
 const toon=(m,vc)=>{if(!m||m.disableLighting||(m.emissiveColor&&m.emissiveColor.r+m.emissiveColor.g+m.emissiveColor.b>1.5))return m;
  const key=m.uniqueId+'_'+vc+'_'+opts.bands+'_'+opts.soft;if(cache.has(key))return cache.get(key);
  const s=new B.ShaderMaterial('toon',sc,{vertexSource:VS,fragmentSource:FS},{attributes:['position','normal','uv','color'],uniforms:['world','worldViewProjection','base','bands','useTex','useVC','soft','camPos'],samplers:['tex']});
  const dc=m.diffuseColor||m.albedoColor||new B.Color3(1,1,1),tx=m.diffuseTexture||m.albedoTexture;
  s.setColor3('base',dc);s.setFloat('bands',opts.bands);s.setFloat('soft',opts.soft);s.setFloat('useVC',vc?1:0);s.setFloat('useTex',tx?1:0);if(tx)s.setTexture('tex',tx);else s.setTexture('tex',new B.Texture('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',sc));
  s.backFaceCulling=m.backFaceCulling;sc.registerBeforeRender(()=>s.setVector3('camPos',sc.activeCamera.position));cache.set(key,s);return s};
 if(window.__sol){window.__sol.dispose();window.__sol=null}
 k.n.getChildMeshes().forEach(m=>{const o=window.__orig.get(m);m.renderOutline=false;m.material=o;if(!opts.on)return;const vc=m.isVerticesDataPresent('color');
  if(o&&o.getClassName()==='MultiMaterial'){const mm=new B.MultiMaterial('mm',sc);o.subMaterials.forEach(x=>mm.subMaterials.push(toon(x,vc)));m.material=mm}else m.material=toon(o,vc);
  if(opts.outline==='mesh'&&!(o&&o.disableLighting)){m.renderOutline=true;m.outlineColor=new B.Color3(.05,.03,.08);m.outlineWidth=opts.w}});
 if(opts.outline==='layer'){const l=new B.SelectionOutlineLayer('sel',sc);l.outlineColor=new B.Color3(.05,.03,.08);l.outlineThickness=opts.w;k.n.getChildMeshes().forEach(m=>{if(!(m.material&&m.material.disableLighting))l.addSelection(m)});window.__sol=l}
 if(!window.__cam){window.__cam=1;sc.onBeforeRenderObservable.add(()=>{const c=sc.activeCamera,s=Math.sin(k.psi),co=Math.cos(k.psi);c.position.set(k.x+co*4.8+s*4.4,k.gy+2.7,k.z-s*4.8+co*4.4);c.setTarget(new B.Vector3(k.x,k.gy+.9,k.z))})}}
"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    pg=b.new_page(viewport={'width':800,'height':520})
    html=open('index.html',encoding='utf-8').read().replace('function hitEgg(k){',HOOK+'function hitEgg(k){',1)
    pg.route('http://localhost:8099/',lambda r:r.fulfill(body=html,content_type='text/html'))
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://localhost:8099/'); pg.wait_for_timeout(6000)
    pg.get_by_text('JUGAR').first.click(force=True); pg.wait_for_timeout(800)
    pg.get_by_text('Elegir pista').first.click(force=True); pg.wait_for_timeout(800)
    pg.get_by_text('A correr').first.click(force=True); pg.wait_for_timeout(5000)
    pg.evaluate("""()=>{const c=document.querySelector('canvas');document.querySelectorAll('body *').forEach(e=>{if(e!==c&&!e.contains(c)&&!c.contains(e))e.style.visibility='hidden'})}""")
    for name,o in [('A',{'on':False}),('B',{'on':True,'bands':3,'soft':0,'outline':'mesh','w':0.05}),('C',{'on':True,'bands':4,'soft':0.35,'outline':'layer','w':2})]:
        pg.evaluate(TOON_JS,o); pg.wait_for_timeout(2500); pg.screenshot(path=f'/tmp/estilo_{name}.png')
    b.close()
print('errores:',[e for e in errs if 'WebGPU' not in e][:3])
