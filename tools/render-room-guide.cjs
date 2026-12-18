// Geometry reference for ImageGen: one camera, elevation 45°, azimuth 45°.
// This creates a new construction drawing; it does not edit generated artwork.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const out = path.resolve(__dirname, '../output/imagegen');
const S = 160, A = Math.SQRT1_2, L = 4.1, Z = 2.65;
const P = (x, y, z = 0) => [540 + S * A * (x - y), 635 + S * (.5 * (x + y) - A * z)];
// A horizontal world-axis edge has the same slope at every location and height.
for (const [x,y,z] of [[0,0,0],[1,2,1],[3,1,2]]) {
  const a=P(x,y,z), b=P(x+1,y,z), c=P(x,y+1,z);
  assert.ok(Math.abs((b[1]-a[1])/(b[0]-a[0])-A)<1e-10);
  assert.ok(Math.abs((c[1]-a[1])/(c[0]-a[0])+A)<1e-10);
}
const ink='#302b43', svg=[],commands=[];
const xy = points => points.map(p=>p.map(v=>v.toFixed(2)).join(',')).join(' ');
const polygon=(points,fill,stroke=ink,width=3)=>{commands.push({type:'polygon',points,fill,stroke,width});svg.push(`<polygon points="${xy(points)}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round"/>`);};
const plane=(points,fill,stroke=ink,width=3)=>polygon(points.map(p=>P(...p)),fill,stroke,width);
const line=(points,stroke=ink,width=3)=>{const ps=points.map(p=>P(...p));commands.push({type:'line',points:ps,stroke,width});svg.push(`<polyline points="${xy(ps)}" fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`);};
function box(x,y,z,w,d,h,colors=['#b97d66','#815369','#a16461']) {
  plane([[x,y+d,z],[x+w,y+d,z],[x+w,y+d,z+h],[x,y+d,z+h]],colors[1]);
  plane([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h]],colors[2]);
  plane([[x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]],colors[0]);
}
function leg(x,y,h,z=0) { box(x,y,z,.105,.105,h); }
function labelOnWall() {
  const p0=P(.10,.58,1.63),px=P(.10,2.36,1.63),py=P(.10,.58,2.16);
  // Local x follows wall, local y points up; the sign is truly on the wall plane.
  svg.push(`<g transform="matrix(${(px[0]-p0[0])/240},${(px[1]-p0[1])/240},${(p0[0]-py[0])/65},${(p0[1]-py[1])/65},${py[0]},${py[1]})"><rect width="240" height="65" rx="3" fill="#edc98e" stroke="${ink}" stroke-width="4"/><text x="120" y="44" text-anchor="middle" font-family="Microsoft YaHei" font-size="33" fill="${ink}">搬家公司</text></g>`);
}
function wheel(x,y,z,r) {
  const pts=Array.from({length:64},(_,i)=>{const a=i/64*Math.PI*2;return [x,y+r*Math.cos(a),z+r*Math.sin(a)];});
  plane(pts,'#a35d65',ink,5);
  const inner=Array.from({length:64},(_,i)=>{const a=i/64*Math.PI*2;return [x+.008,y+r*.72*Math.cos(a),z+r*.72*Math.sin(a)];});
  plane(inner,'#69475c',ink,2);
  for(let i=0;i<8;i++){const a=i/8*Math.PI*2;line([[x+.015,y,z],[x+.015,y+r*.7*Math.cos(a),z+r*.7*Math.sin(a)]],'#d59b75',5);}
  const hub=Array.from({length:32},(_,i)=>{const a=i/32*Math.PI*2;return [x+.025,y+.075*Math.cos(a),z+.075*Math.sin(a)];});
  plane(hub,'#deb07c');
}
function crate(x,y,z,w=.68,d=.68,h=.57) {
  box(x,y,z,w,d,h,['#e2bc80','#ac7e5e','#c79b6c']);
  for(const t of [.25,.5,.75]) {
    line([[x+w*t,y+d,z],[x+w*t,y+d,z+h]],'#916849',1.5);
    line([[x+w,y+d*t,z],[x+w,y+d*t,z+h]],'#916849',1.5);
  }
  box(x+w*.44,y-.005,z+h,.08,d+.01,.025,['#f2d79e','#c6a575','#e1c18e']);
  box(x-.005,y+d*.44,z+h,w+.01,.08,.025,['#f2d79e','#c6a575','#e1c18e']);
}
function desk() {
  const x=.25,y=.53,w=.82,d=1.66,h=.99;
  for(const xx of [x,x+w-.105])for(const yy of [y,y+d-.105])leg(xx,yy,h);
  box(x,y,h-.18,w,.10,.18);box(x,y+d-.10,h-.18,w,.10,.18);
  box(x+w-.10,y,h-.18,.10,d,.18);
  box(x-.04,y-.04,h,w+.08,d+.08,.10);
  box(x+.11,y+.24,h+.10,.50,.60,.055,['#747d9c','#d6bf96','#475b80']);
  // Plain brush pot with two upright brushes as an unambiguous proxy.
  box(x+.20,y+1.12,h+.10,.24,.24,.29,['#e1dfd2','#b7c2cb','#d1d9df']);
  line([[x+.28,y+1.20,h+.3],[x+.28,y+1.20,h+.64]],'#42364c',5);
  line([[x+.36,y+1.29,h+.3],[x+.36,y+1.29,h+.61]],'#42364c',5);
}
function shelf() {
  const x=1.72,y=.24,w=1.68,d=.52,h=1.55;
  for(const xx of [x,x+w-.10])for(const yy of [y,y+d-.10])leg(xx,yy,h);
  for(const z of [.24,1.14])box(x-.015,y-.015,z,w+.03,d+.03,.07);
  // Geometry proxies for small teapot and vase. ImageGen may reshape these only.
  box(x+.18,y+.12,1.21,.48,.30,.34,['#f5dcb4','#c9a87f','#dfbf94']);
  box(x+1.08,y+.12,1.21,.29,.28,.45,['#c9d7e8','#849bc5','#a9b8d6']);
}
function stool() {
  const x=1.24,y=1.3,w=.46,d=.46,h=.48;
  for(const xx of [x,x+w-.09])for(const yy of [y,y+d-.09])box(xx,yy,0,.09,.09,h);
  box(x-.03,y-.03,h,w+.06,d+.06,.075);
}
function cart() {
  const x=2.86,y=1.77,w=.81,d=1.16,axleY=2.47,r=.31;
  wheel(x-.10,axleY,r,r);
  // Axle is physically transverse to travel direction (world X).
  box(x-.13,axleY-.035,r-.035,w+.26,.07,.07,['#9b8067','#66566b','#806d69']);
  box(x,y,.38,w,d,.10);
  for(let i=1;i<4;i++)line([[x+w*i/4,y,.49],[x+w*i/4,y+d,.49]],'#694f59',2);
  // Two parallel shafts, supported by a small parking foot at the front of the bed.
  for(const xx of [x+.015,x+w-.085]) {
    box(xx,1.00,.40,.07,.83,.07);
    box(xx,y,.0,.07,.09,.39);
  }
  crate(x+.10,y+.25,.48,.60,.61,.55);
  wheel(x+w+.10,axleY,r,r);
}
function rabbitProxy() {
  const [x,y]=P(2.05,2.21,0);
    commands.push({type:'rabbit',x,y});
  svg.push(`<g transform="translate(${x},${y})" stroke="${ink}" stroke-width="4" stroke-linejoin="round">
    <ellipse cx="0" cy="-2" rx="50" ry="12" fill="#665f86" stroke="none" opacity=".35"/>
    <ellipse cx="-17" cy="-8" rx="17" ry="9" fill="#ede0bd"/><ellipse cx="17" cy="-8" rx="17" ry="9" fill="#ede0bd"/>
    <path d="M -31 -75 L -39 -18 L 39 -18 L 31 -75 Z" fill="#43517d"/>
    <ellipse cx="-24" cy="-179" rx="14" ry="42" fill="#f2e2bf" transform="rotate(-10 -24 -179)"/>
    <ellipse cx="31" cy="-164" rx="17" ry="34" fill="#f2e2bf" transform="rotate(48 31 -164)"/>
    <ellipse cx="0" cy="-116" rx="57" ry="51" fill="#f2e2bf"/>
    <circle cx="-23" cy="-120" r="20" fill="#fff5dc"/><circle cx="23" cy="-120" r="20" fill="#fff5dc"/>
    <path d="M -25 -120 c 0 -7 10 -7 10 0 c 0 13 -22 13 -22 0 c 0 -22 32 -22 32 0 M 21 -120 c 0 -7 10 -7 10 0 c 0 13 -22 13 -22 0 c 0 -22 32 -22 32 0" fill="none" stroke="#c96767" stroke-width="2.5"/>
    <ellipse cx="0" cy="-88" rx="6" ry="11" fill="#cf7c7b"/><circle cx="-40" cy="-96" r="9" fill="#d5897e" stroke="none"/><circle cx="40" cy="-96" r="9" fill="#d5897e" stroke="none"/>
    <path d="M -10 -68 L 0 -52 L 10 -68 M -3 -51 L -3 -25" fill="none" stroke="#ebd19d" stroke-width="4"/>
    <ellipse cx="-38" cy="-49" rx="13" ry="14" fill="#f2e2bf"/><ellipse cx="38" cy="-49" rx="13" ry="14" fill="#f2e2bf"/>
  </g>`);
}

svg.push(`<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1600" viewBox="0 0 1080 1600"><defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="#606ac4"/><stop offset="1" stop-color="#a199eb"/></linearGradient><pattern id="cloud" width="220" height="180" patternUnits="userSpaceOnUse"><path d="M30 55 q12 -13 23 -3 q4 -21 21 -18 q14 0 17 14 q16 -3 21 8 q-10 10 -24 5 q-14 14 -30 0 q-18 4 -28 -6 Z" fill="none" stroke="#d2cffb" stroke-opacity=".22" stroke-width="3"/></pattern></defs><rect width="1080" height="1600" fill="url(#bg)"/><rect width="1080" height="1600" fill="url(#cloud)"/>`);
// Floor/slab is drawn first; all tiled corners lie on z=0.
box(0,0,-.12,L,L,.12,['#8b91b7','#59617d','#6b7291']);
for(let x=0;x<5;x++)for(let y=0;y<5;y++) {
  const s=L/5;
  plane([[x*s,y*s,0],[(x+1)*s,y*s,0],[(x+1)*s,(y+1)*s,0],[x*s,(y+1)*s,0]],(x+y)%2?'#8f94b5':'#878eaf','#626b8c',2);
}
// The two rear wall planes share exactly the same height and inside corner.
box(-.09,-.09,0,.09,L+.18,Z,['#aaa9c7','#8a8ca9','#8285a1']);
box(-.09,-.09,0,L+.18,.09,Z,['#aaa9c7','#9293af','#8285a1']);
box(-.10,-.10,0,.18,.18,Z+.12);
box(-.10,-.10,Z,.18,L+.20,.16);
box(-.10,-.10,Z,L+.20,.18,.16);
line([[.012,0,.18],[.012,L,.18]],'#6f728e',3);
line([[0,.012,.18],[L,.012,.18]],'#6f728e',3);
labelOnWall();
// Bracket and lamp are fixed to the corner; no unattached beam.
box(.06,.04,2.26,.12,.57,.09);
const lamp=P(.12,.51,1.94);
commands.push({type:'lamp',x:lamp[0],y:lamp[1]});
svg.push(`<g transform="translate(${lamp[0]},${lamp[1]})"><path d="M0 -45 V-27" stroke="${ink}" stroke-width="4"/><ellipse cy="0" rx="28" ry="35" fill="#f3bd65" stroke="${ink}" stroke-width="4"/><path d="M-12 -30 Q-23 0 -12 30 M12 -30 Q23 0 12 30 M0 -34 V34" fill="none" stroke="#cb8e50" stroke-width="2"/><path d="M0 35 V57" stroke="#c76660" stroke-width="5"/></g>`);
const objects=[
  {depth:.25+.53+.41+.83,draw:desk},
  {depth:1.72+.24+.84+.26,draw:shelf},
  {depth:1.24+1.3+.46,draw:stool},
  {depth:.3+2.68+.72,draw:()=>crate(.30,2.68,0,.70,.70,.62)},
  {depth:2.05+2.21,draw:rabbitProxy},
  {depth:2.86+1.77+.4+.58,draw:cart},
  {depth:L+.05,draw:()=>box(-.10,L-.08,0,.18,.18,Z+.12)},
  {depth:L+.05,draw:()=>box(L-.08,-.10,0,.18,.18,Z+.12)},
];
objects.sort((a,b)=>a.depth-b.depth).forEach(o=>o.draw());
svg.push('</svg>');
fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,'home-room-v5-geometry.svg'),svg.join('\n'));
fs.writeFileSync(path.join(out,'home-room-v5-geometry.commands.json'),JSON.stringify(commands));
const render=spawnSync('python',[path.resolve(__dirname,'render-room-guide.py'),out],{stdio:'inherit'});
if(render.status!==0)process.exit(render.status||1);
fs.writeFileSync(path.join(out,'home-room-v5-projection.json'),JSON.stringify({camera:{type:'orthographic',azimuth:45,elevation:45},scale:S,origin:[540,635],projection:'u=540+160*(x-y)/sqrt(2); v=635+160*((x+y)/2-z/sqrt(2))',worldRoomSize:L,wallHeight:Z,allAxisSlopeChecksPassed:true},null,2));
console.log('Saved orthographic geometry guide. Axis-slope checks passed.');
