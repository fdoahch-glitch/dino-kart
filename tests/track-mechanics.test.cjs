// Verificaciones de las mejoras mecánicas inspiradas en patrones de otros karts.
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const html = fs.readFileSync(path.join(__dirname, "../index.html"), "utf8");

test("el progreso de ruta calcula distancias firmadas y respeta el cierre del circuito", () => {
  const start = html.indexOf("function routeGap(");
  const end = html.indexOf("\n", start);
  assert.ok(start >= 0 && end > start);
  const context = { NP: 100, SEG: 2.5 };
  vm.runInNewContext(html.slice(start, end) + "\nglobalThis.result = routeGap;", context);
  assert.equal(context.result(98, 2), 10);
  assert.equal(context.result(2, 98), -10);
  assert.equal(context.result(10, 10), 0);
  assert.equal(context.result(NaN, 10), Infinity);
});

test("cada rampa queda vinculada a su índice de ruta y altura real", () => {
  assert.ok(html.includes("ramps.push({x:C[i].x,z:C[i].z,fx,fz,i,y:HT[i]})"));
  assert.ok(html.includes("ramps.push({x:C[ji].x,z:C[ji].z,fx,fz,i:ji,y:HT[ji]})"));
});

test("la activación de rampas exige continuidad longitudinal y coincidencia de altura", () => {
  const start = html.indexOf("if(!k.ramp){for(const r of ramps)");
  const end = html.indexOf("\n", start);
  const src = html.slice(start, end);
  assert.ok(src.includes("routeAhead=routeGap(k.idx,r.i)"));
  assert.ok(src.includes("routeAhead>=0&&routeAhead<=5"));
  assert.ok(src.includes("heightError<1.8"));
  assert.ok(src.includes("Math.abs(la)<3.8"));
});

test("los choques entre karts no ocurren entre niveles verticales separados", () => {
  const start = html.indexOf("function resolveKartPair(A,Q){");
  const end = html.indexOf("\nfunction mkTrack", start);
  const src = html.slice(start, end);
  assert.ok(src.includes("heightNear(A,kartWorldY(Q),1.45)"));
});

test("las colisiones ambientales consideran la altura del kart durante el salto", () => {
  const start = html.indexOf("function worldCollision(k){");
  const end = html.indexOf("\nfunction resolveKartPair", start);
  const src = html.slice(start, end);
  assert.ok(src.includes("k.gy:0)+(Number.isFinite(k.hy)?k.hy:0)"));
  assert.ok(src.includes("ky+1.5<lo||ky>hi"));
});

test("la IA evalúa rivales por progreso de pista, lateral y altura, no solo por cercanía XZ", () => {
  const start = html.indexOf("function aiItem(k,dt){");
  const end = html.indexOf("\nfunction aiDrive", start);
  const src = html.slice(start, end);
  assert.ok(src.includes("ahead=routeGap(k.idx,o.idx)"));
  assert.ok(src.includes("lateral=Math.abs"));
  assert.ok(src.includes("vertical=Math.abs(((Number(o.gy)||0)+(Number(o.hy)||0))-((Number(k.gy)||0)+(Number(k.hy)||0)))"));
  assert.ok(src.includes("ahead>4&&ahead<38&&lateral<4&&vertical<2.4"));
  assert.ok(src.includes("ahead<-4&&ahead>-20&&lateral<5&&vertical<2.4"));
});

test("los ataques de área y proyectiles respetan la separación vertical entre ramas", () => {
  assert.ok(html.includes("dy=kartWorldY(o2)-kartWorldY(k);if(d<26&&Math.abs(dy)<2.6)"));
  assert.ok(html.includes("Math.abs(kartWorldY(k)+.55-((Number(o.y)||0)+.6"));
});

test("se conservan los siete ítems y sus mecánicas existentes", () => {
  assert.ok(html.includes("Math.floor(Math.random()*7)"));
  assert.ok(html.includes("if(t==0)k.boost"));
  assert.ok(html.includes("else if(t==3){k.shield"));
  assert.ok(html.includes("else if(t==4)"));
  assert.ok(html.includes("else if(t==6)"));
});

test("la IA evita peligros cercanos usando el mismo índice de recorrido y la línea lateral", () => {
  const start = html.indexOf("function aiDrive(k,dt){");
  const end = html.indexOf("\nfunction giveItem", start);
  const src = html.slice(start, end);
  assert.ok(src.includes("near(o.x,o.z,k.idx"));
  assert.ok(src.includes("ahead>0&&ahead<22"));
  assert.ok(src.includes("hazardLat-targetLat"));
  assert.ok(src.includes("targetLat=clamp"));
});


test("los ataques de cola, rebufo y recogidas respetan la altura de cada nivel", () => {
  assert.ok(html.includes("function kartWorldY(k)"));
  assert.ok(html.includes("heightNear(k,kartWorldY(o),2.4)"));
  assert.ok(html.includes("heightNear(k,kartWorldY(L2),2.4)"));
  assert.ok(html.includes("heightNear(k,a.m.position.y,1.8)"));
  assert.ok(html.includes("heightNear(k,b.y0,2.2)"));
  assert.ok(html.includes("heightNear(k,p.position.y,1.8)"));
});

test("los proyectiles y la IA solo reaccionan a peligros de su misma altura", () => {
  assert.ok(html.includes("heightNear(k,(Number(o.y)||0)+.6,2.4)"));
  assert.ok(html.includes("const o={y:kartWorldY(k),m,t,own:k"));
  assert.ok(html.includes("heightNear(k,(Number(o3.y)||0)+.6,2.6)"));
});

test("el control aéreo acumula dirección con inercia, permite corregir y limita el desplazamiento lateral", () => {
  const start = html.indexOf("function updateAirControl(k,dt){");
  const end = html.indexOf("\nfunction drive", start);
  const src = html.slice(start, end);
  const context = { clamp: (v, a, b) => Math.max(a, Math.min(b, v)), Math: Math };
  vm.runInNewContext(src + "\nglobalThis.updateAirControl=updateAirControl;", context);
  const kart = { s: 1, _airLat: 0, _airLatV: 0 };
  for (let i = 0; i < 12; i++) context.updateAirControl(kart, 1 / 60);
  assert.ok(kart._airLat > 0.05 && kart._airLat < 0.5);
  kart.s = -1;
  for (let i = 0; i < 24; i++) context.updateAirControl(kart, 1 / 60);
  assert.ok(kart._airLat < 1);
  kart.s = 1;
  for (let i = 0; i < 300; i++) context.updateAirControl(kart, 1 / 60);
  assert.ok(Math.abs(kart._airLat) <= 7.2);
  assert.ok(Number.isFinite(kart._airLatV));
});


test("los aterrizajes corrigen el exceso lateral y recuperan la orientación de la pista", () => {
  const start=html.indexOf("function settleLanding(k,i){");
  const end=html.indexOf("\\nfunction jumpTrickReward",start);
  assert.ok(start>=0&&end>start);
  const src=html.slice(start,end)+"\\nglobalThis.settleLanding=settleLanding;";
  const context={clamp:(v,a,b)=>Math.max(a,Math.min(b,v)),Math,hp:(x,z)=>Math.hypot(x,z),
    C:[{x:0,z:0}],Tg:[{x:0,z:1}],Nr:[{x:1,z:0}],ptoast:()=>{}};
  vm.runInNewContext(src,context);
  const kart={x:8,z:0,vx:20,vz:4,_lastJumpAirTime:.9,_lastJumpMaxLat:3,boost:0,hum:-1};
  context.settleLanding(kart,0);
  assert.ok(Math.abs(kart.x)<=6.1);
  assert.ok(kart._landingCorrection>0);
  assert.ok(kart._landingQuality>=0&&kart._landingQuality<=1);
  assert.ok(kart.boost>0);
});

test("los derrapes cargan progresivamente y entregan tres niveles de mini-turbo", () => {
  const a=html.indexOf("function driftChargeGain(k,dt,vf,T){");
  const b=html.indexOf("\\nfunction settleLanding",a);
  assert.ok(a>=0&&b>a);
  const src=html.slice(a,b)+"\\nglobalThis.driftChargeGain=driftChargeGain;globalThis.driftTier=driftTier;";
  const context={clamp:(v,x,y)=>Math.max(x,Math.min(y,v)),Math,};
  vm.runInNewContext(src,context);
  const kart={vx:0,vz:24,psi:0,s:1,dd:1,lat:1};
  const gain=context.driftChargeGain(kart,1/60,24,{t:2});
  assert.ok(gain>0&&gain<.1);
  assert.equal(context.driftTier(1.2),1);
  assert.equal(context.driftTier(2.2),2);
  assert.equal(context.driftTier(3.3),3);
});

test("los trucos de salto exigen tiempo aéreo, control lateral y aterrizaje estable", () => {
  const a=html.indexOf("function jumpTrickReward(");
  const b=html.indexOf("\\nfunction updateAirControl",a);
  assert.ok(a>=0&&b>a);
  const src=html.slice(a,b)+"\\nglobalThis.jumpTrickReward=jumpTrickReward;";
  const context={clamp:(v,x,y)=>Math.max(x,Math.min(y,v))};
  vm.runInNewContext(src,context);
  assert.equal(context.jumpTrickReward(.3,5,.9).tier,0);
  assert.equal(context.jumpTrickReward(.6,1.8,.8).tier,1);
  assert.equal(context.jumpTrickReward(.9,3,.8).tier,2);
  assert.equal(context.jumpTrickReward(1.2,4.2,.8).tier,3);
  assert.equal(context.jumpTrickReward(1.2,4.2,.1).tier,0);
});

test("los ataques delanteros seleccionan objetivos en la misma altura y evitan perseguir rivales fuera de ruta", () => {
  assert.ok(html.includes("function selectAttackTarget(k){"));
  assert.ok(html.includes("ahead<2||ahead>42||lateral>7"));
  assert.ok(html.includes("function steerProjectile(o,dt){"));
  assert.ok(html.includes("if(o.target)steerProjectile(o,dt)"));
  assert.ok(html.includes("heightNear(k,kartWorldY(target),2.6)"));
});
