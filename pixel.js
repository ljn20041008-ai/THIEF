// 32 × 20 ground tiles. Logical simulation coordinates map to walkable tiles.
const loc=cfg.tiles
// Use the same footprint for drawing houses and excluding their occupied tiles.
const ponds=[[222,225],[74,127],[430,191]]
function hitsPond(x,y){
 const [w,h]=cfg.motion.footprint
 return ponds.some(([u,v])=>{
  const dx=Math.max(0,Math.abs((x+.5)*16-u)-8*w)
  const dy=Math.max(0,Math.abs((y+.8)*16-v)-8*h)
  return (dx/28)**2+(dy/14)**2<=1
 })
}
const buildings=[{x:168,y:152,shop:false},{x:360,y:152,shop:true}]
function hitsHouse(x,y){
 const [w,h]=cfg.motion.footprint
 const px=(x+.5)*16,py=(y+.8)*16
 return buildings.some(b=>px+w*8>b.x-38&&px-w*8<b.x+38&&py+h*8>b.y-52&&py-h*8<b.y)
}
const roads=Array.from({length:20},(_,y)=>Array.from({length:32},(_,x)=>
 ([5,10,16].includes(y)&&x>=4&&x<=27)||((x===16||([7,25].includes(x)&&y<=10)||([10,22].includes(x)&&y>=10))&&y>=5&&y<=16)))
// Coordinates are road cell centres. Keep the entire foot box on the road.
function fits(x,y){
 const [w,h]=cfg.motion.footprint
 return !hitsHouse(x,y)&&!hitsPond(x,y)&&[-w/2,w/2].every(dx=>[-h/2,h/2].every(dy=>
  !!roads[Math.floor(y+.5+dy)]?.[Math.floor(x+.5+dx)]))
}
function route(from,to){
 if(!fits(...from)||!fits(...to))return [from]
 let q=[[from]],seen=new Set([String(from)])
 for(let p of q){
  let [x,y]=p.at(-1)
  if(String([x,y])===String(to))return p
  for(let n of [[x+1,y],[x-1,y],[x,y+1],[x,y-1]])
   if(fits(...n)&&!seen.has(String(n))){seen.add(String(n));q.push([...p,n])}
 }
 return [from]
}
let seed=37
function rand(n){seed=seed*16807%2147483647;return Math.floor(seed*n/2147483647)}
const ctx=$('land').getContext('2d')
function box(x,y,w,h,c){ctx.fillStyle=c;ctx.fillRect(x,y,w,h)}
function group(x,y,f){ctx.save();ctx.translate(x,y);f();ctx.restore()}
const dark='#423d42',wood='#87563e',sand='#f4d499',white='#ffedbd'
function oval(x,y,w,h,c){
 for(let j=-h;j<=h;j++){let a=Math.round(w*Math.sqrt(1-j*j/(h*h)));box(x-a,y+j,2*a+1,1,c)}
}
function tree(x,y,i=rand(3)){
 group(x,y,()=>{
 let [a,b,c]=[['#28584a','#418452','#84b74e'],['#376244','#6a9b43','#b8ce59'],['#24544c','#337967','#60a862']][i]
 oval(1,0,15,4,'#669353');box(-3,-13,7,14,dark);box(-2,-12,3,12,wood)
 for(let [u,v,r] of [[0,-16,15],[-7,-20,10],[6,-21,11],[0,-29,10]]){
  oval(u,v,r,r-2,a);oval(u,v-2,r-2,r-3,b);oval(u-2,v-5,r-5,3,c)
 }
 for(let j=0;j<13;j++)box(rand(20)-10,rand(17)-32,3,2,j%2?b:c)
 })
}
function fence(x,y,n){
 box(x,y,n*12,7,wood);box(x,y+1,n*12,2,sand);box(x,y+4,n*12,2,'#cb8850')
 for(let j=0;j<=n;j++){box(x+j*12-2,y-3,5,13,wood);box(x+j*12-1,y-3,3,10,'#d99759');box(x+j*12-2,y-3,5,2,white)}
}
function house(x,y,shop){
 group(x,y,()=>{
 box(-34,-37,68,37,dark);box(-32,-34,64,32,'#e2a564')
 for(let j=-30;j<-2;j+=5)box(-31,j,62,4,'#f6d296')
 for(let i of [-22,22]){
 box(i-7,-21,14,16,wood);box(i-5,-19,10,11,'#51818a');box(i-4,-18,4,5,'#9be0d6');box(i-7,-7,14,2,white);box(i,-18,1,10,white)}
 box(-8,-22,16,22,dark);box(-6,-20,12,19,wood);box(-4,-18,8,8,'#85baa9');box(3,-8,2,2,white)
 for(let j=0;j<6;j++){
 let w=27+j*2;box(-w-1,-52+j*4,2*w+2,6,dark);box(-w,-52+j*4,2*w,4,shop?'#b4513d':'#346378')
 box(-w,-52+j*4,2*w,2,shop?'#eb8451':'#6799a0')
 for(let i=-w+4+j%2*4;i<w;i+=9)box(i,-52+j*4,1,3,'#573f4344')
 }
 if(shop){for(let j=0;j<10;j++)box(-35+j*7,-28,7,9,j%2?'#fff3ce':'#db5941')}
 else{box(-10,-44,20,20,white);box(-7,-36,14,5,'#ce4334');box(-2,-41,5,15,'#ce4334')}
 })
}
function landscape(){
 for(let y=0;y<20;y++)for(let x=0;x<32;x++)group(x*16,y*16,()=>{
 let r=roads[y][x];box(0,0,16,16,r?'#e7ba78':['#a3c964','#a8cd69','#a2c864'][rand(3)])
 if(r){if(!roads[y-1][x])box(0,0,16,2,'#bc9153');if(!roads[y+1][x])box(0,14,16,2,sand)}
 for(let i=0;i<6;i++)box(rand(15),rand(15),2,1,r?(i%2?sand:'#d6a566'):(i%2?'#8cb556':'#bfdb78'))
 if(!r&&!rand(4)){box(7,7,2,5,'#59894c');box(6,6,4,3,rand(2)?'#fff6cf':'#ed8662')}
 })
 for(let y of [9,27,337,320])for(let x=0;x<540;x+=25)tree(x+rand(7),y+rand(6))
 for(let x of [6,30,485,509])for(let y=35;y<330;y+=27)tree(x+rand(5),y)
 for(let x of [140,198,230,271,305,344,370])tree(x,45+rand(18))
 fence(46,38,6);fence(385,36,6);fence(196,192,3);fence(62,189,5)
 // Canvas tent with patched flysheet
 group(88,76,()=>{
 box(-33,-2,66,5,'#7b9851')
 for(let j=0;j<18;j++){
 box(-10-j,-36+2*j,28+j*2,2,wood);box(-8-j,-36+2*j,23+j*2,2,'#df8943');box(-9-j,-36+2*j,2*j,2,'#ffcc69')
 box(-9-Math.floor(j/2),-36+2*j,j,2,dark)}
 box(10,-16,7,6,'#b75836');box(-11,-42,2,8,wood);box(-9,-42,10,5,'#e75b39')
 })
 // Rusted truck
 group(424,73,()=>{
 box(-35,-6,72,8,dark);box(-36,-30,48,26,dark);box(-34,-28,44,22,'#74918a');box(-34,-28,44,3,'#c0baa0')
 for(let x=-30;x<10;x+=7)box(x,-24,2,16,'#556e69')
 box(12,-23,17,20,'#a05139');box(14,-21,13,10,'#35525b');box(14,-21,10,3,'#7cada9');box(12,-10,25,6,'#c97347');box(33,-10,4,3,white)
 for(let x of [-22,23]){oval(x,0,7,6,dark);oval(x,0,3,3,'#928477')}
 box(-30,-14,8,7,wood);box(-22,-10,5,4,wood)
 })
 for(const b of buildings)house(b.x,b.y,b.shop)
 for(let x of [227,301,439,461])tree(x,142)
 for(let [x,y] of ponds){
 oval(x,y,27,13,'#60874c');oval(x,y,25,11,sand);oval(x,y,24,10,'#5097a6');oval(x,y+2,22,7,'#72c4bf')
 for(let i=0;i<5;i++)box(x-15+rand(30),y-5+rand(10),5,1,'#c0e6ce')
 }
 for(let x of [62,93,123,287,325])tree(x,243-rand(12))
 group(412,248,()=>{
 box(-26,-26,52,26,'#6c6360')
 for(let j=0;j<7;j++)for(let i=0;i<6;i++){
 if(j>3&&i>1&&i<5)continue
 box(-29+i*9+(j%2)*4,-6-j*6,8,5,rand(2)?'#b29474':'#c6aa89')}
 box(-9,-23,15,23,dark);box(-7,-18,12,3,wood);box(-7,-12,12,3,wood)
 for(let i=0;i<12;i++)box(rand(45)-25,-rand(8),5,3,'#89806b')
 })
 for(let x of [140,193,330,388]){box(x,139,3,16,dark);box(x-3,133,9,10,dark);box(x-2,134,7,7,'#ffd668')}
}
landscape()
const dayMap=ctx.getImageData(0,0,512,320)
function sky(r){
 ctx.putImageData(dayMap,0,0)
 const h=r.当日进度-1,light=cfg.weather.light[h]
 ctx.save()
 ctx.globalAlpha=light
 box(0,0,512,320,r.时段==='傍晚'?'#ff7629':h===6?'#ffda85':'#101342')
 ctx.globalAlpha=1
 if(r.天气==='晴天')box(0,0,512,320,'#ffef8712')
 if(r.天气==='阴天')box(0,0,512,320,'#38486150')
 if(r.天气==='多云'){
  for(let i=0;i<10;i++){
   let x=(i*139+h*31)%600-65,y=(i*67+h*5)%320
   for(let j=-3;j<=3;j++)box(x+Math.abs(j)*11,y+5*j,115-Math.abs(j)*22,5,'#21365030')
  }
 }
 if(r.时段==='黑夜'){
  for(let [x,y] of [[85,140],[357,140],[415,224]]){
   for(let d=24;d>0;d-=5)oval(x,y,d,d/2,'#ffce5418')
  }
 }
 const fog=$('fog').getContext('2d')
 fog.clearRect(0,0,512,320)
 lastMist=-Infinity
 if(r.天气==='雾气')drift(performance.now())
 ctx.restore()
}
// A static falloff keeps all drifting banks inside the shelter zones.
const fogMask=document.createElement('canvas'),fogLayers=[]
fogMask.width=512;fogMask.height=320
function initMist(){
 const m=fogMask.getContext('2d'),[rx,ry]=cfg.weather.fogRadius
 for(const b of Object.values(cfg.shelters)){
  const [x,y]=loc[b.xy]
  m.save();m.translate(16*x+8,16*y-20);m.scale(rx*1.36,ry*1.33)
  const g=m.createRadialGradient(0,0,0,0,0,1)
  for(const [pos,alpha] of [[0,1],[.35,.98],[.68,.56],[1,0]])g.addColorStop(pos,'rgba(255,255,255,'+alpha+')')
  m.fillStyle=g;m.fillRect(-1,-1,2,2);m.restore()
 }
 let seed=2003
 const rand=()=>((seed=seed*16807%2147483647)/2147483647)
 for(let layer=0;layer<3;layer++){
  const bank=document.createElement('canvas');bank.width=672;bank.height=352
  const f=bank.getContext('2d')
  for(let j=0;j<145;j++){
   f.save();f.translate(rand()*672,rand()*352);f.rotate((rand()-.5)*.26)
   f.scale(30+rand()*78,3+(2-layer)*8+rand()*10)
   const g=f.createRadialGradient(0,0,0,0,0,1)
   const rgb=['175,208,227','229,244,255','254,255,255'][layer]
   g.addColorStop(0,'rgba('+rgb+','+(.21+rand()*.52)+')')
   g.addColorStop(1,'rgba('+rgb+',0)')
   f.fillStyle=g;f.fillRect(-1,-1,2,2);f.restore()
  }
  fogLayers.push(bank)
 }
}
let lastMist=-Infinity
function drift(time){
 if(time-lastMist<50)return
 lastMist=time
 if(!fogLayers.length)initMist()
 const f=$('fog').getContext('2d')
 f.clearRect(0,0,512,320);f.save()
 f.fillStyle='#d9ebfa36';f.fillRect(0,0,512,320)
 fogLayers.forEach((bank,i)=>f.drawImage(bank,-80+72*Math.sin(time/(19000-4000*i)+i*2),-16+9*Math.cos(time/7000+i)))
 f.globalCompositeOperation='destination-in';f.drawImage(fogMask,0,0);f.restore()
}
// Slouching traveller, patched teal jacket and worn ochre cap.
const motions={
 Kick:'踢石子 · 边迈步边轻踢小石子',Down:'低头 · 垂下脑袋，双手放松',Sneak:'潜行 · 屈膝蹲下，小步移动',
 Idle:'待机 · 放松站立，轻轻呼吸',Slow:'慢走 · 小步缓行',Moving:'赶路 · 快步直达目的地',Observing:'观察 · 眨眼停步',Search:'检索 · 眯眼点头',Socializing:'交流 · 眼神左右移动',
 Eating:'进食 · 举起面包，闭眼点头',Resting:'休息 · 坐下倚靠',Sleeping:'睡眠 · 闭眼呼吸',Inventory:'物品管理 · 站立整理',
 Stealing:'偷窃 · 伸手、停顿、收回',Failure:'失手 · 僵住、冒出感叹号、尴尬挠头',Success:'得手 · 蹦高庆祝，Nacaa币闪光，收进背包',Approaching:'目标评估 · 弓背转头，上下打量',Leaving:'离开目标 · 转身走开',Loot:'赃物管理 · 摘下书包，拉开拉链',
 ChangingShelter:'切换据点 · 放下背包倚靠',Adjust:'被吸引注意 · 停步转向',Volunteer:'义工 · 双手持扫把清扫灰尘',
 Greet:'打招呼 · 笑着挥挥手',Watching:'看乐子 · 伸长脖子',Return:'物品归还 · 递出物品后退',
 Fleeing:'跑开 · 加速摆臂',Wandering:'闲逛 · 走走停停，左右张望',Anxious:'紧张 · 发抖、冒汗',Shopping:'购买 · 付款收货',SeekingCare:'求医 · 捂住手臂，两行眼泪滑落',Entertaining:'娱乐 · 踏步摇摆'
}
// Measure the full loop once, keeping the camera fixed throughout each motion.
const framing=new Map()
function previewOrigin(a){
 if(framing.has(a))return framing.get(a)
 const probe=document.createElement('canvas')
 probe.width=probe.height=64
 const ctx=probe.getContext('2d',{willReadFrequently:true})
 let left=64,top=64,right=0,bottom=0
 for(let i=0;i<32;i++){
  drawPose(probe,a,i*62.5,null,false,[14,14])
  const rgba=ctx.getImageData(0,0,64,64).data
  for(let j=3;j<rgba.length;j+=4)if(rgba[j]){
   const x=(j>>2)%64,y=j>>8
   left=Math.min(left,x);right=Math.max(right,x)
   top=Math.min(top,y);bottom=Math.max(bottom,y)
  }
 }
 const offset=[14-Math.round((left+right+1)/2),14-Math.round((top+bottom+1)/2)]
 framing.set(a,offset)
 return offset
}
function pose(canvas,a,ms,travel=null,mirror=false){
 const origin=['stage','packCanvas'].includes(canvas.id)?previewOrigin(a).map((n,i)=>n+(i?canvas.height:canvas.width)/2):[4,4]
 drawPose(canvas,a,ms,travel,mirror,origin)
}
function drawPose(canvas,a,ms,travel,mirror,origin){
 const c=canvas.getContext('2d'),f=Math.floor(Math.max(ms,0)/125)%16
 const pulse=Math.round(2-2*Math.cos(f*Math.PI/8)),nod=pulse>=3?2:0
 let walk=['FogRun','Sneak','Kick','Moving','Slow','Fleeing','Wandering','Leaving','Adjust'].includes(a)
 let dir=travel||({Kick:'right',Sneak:'right',Moving:['down','left','up','right'][f>>2],Leaving:f<3?'down':'left',Fleeing:'right',Slow:'right',Adjust:f<6?'right':'left',Wandering:f<8?'right':'left'}[a]||'down')
 let back=dir==='up',side=dir==='left'||dir==='right'
 let leg=walk?[0,1,0,-1][Math.floor(ms/(a==='FogRun'?82:a==='Fleeing'?64:['Sneak','Kick','Slow'].includes(a)?240:115))%4]||0:0
 if(a==='Wandering'&&f>=5&&f<=11)leg=0
 if(a==='Adjust'&&f>=4&&f<=8)leg=0
 const sit=a==='Sleeping'||(['Resting','ChangingShelter'].includes(a)&&f>=3&&f<15)
 let lean=sit?(a==='Sleeping'?-3:-1-Math.floor(pulse/2)):a==='Anxious'?f%2:a==='Entertaining'?Math.round((pulse-2)*1.5):0
 let lift=a==='Watching'?pulse:0
 let headY=['Search','Eating','Volunteer'].includes(a)?nod:a==='Sleeping'?2+(pulse>2):0
 let eyes=a==='Socializing'?(f<7?-1:1):a==='Greet'?1:0
 let closed=a==='Sleeping'||(a==='Eating'&&nod)||f===14||(a==='Observing'&&[3,4,9].includes(f))
 function r(x,y,w,h,color){c.fillStyle=color;c.fillRect(Math.round(x),Math.round(y),w,h)}
 function bag(x,y,zip=0){
  r(x+3,y-2,5,3,dark);r(x+4,y-1,3,1,sand)
  r(x,y,11,10,'#412636');r(x+1,y+1,9,8,'#ab5434')
  r(x+1,y+1,9,2,'#ed9950');r(x+1,y+3,9,1,white)
  if(zip)r(x+1,y+2,zip,3,'#321f2c')
  r(x+1+zip,y+3,2,2,'#ffdc60');r(x+2,y+6,7,3,wood);r(x+2,y+6,7,1,sand)
 }
 function item(x,y){r(x,y,7,6,dark);r(x+1,y+1,5,4,'#cd8344');r(x+3,y+1,1,4,white);r(x,y+1,7,1,sand)}
 function arm(x,y,u,v){
  for(let color of [dark,'#418078']){
   let z=color===dark?2:1
   for(let i=0;i<=10;i++)r(x+(u-x)*i/10-z,y+(v-y)*i/10-z,z*2+1,z*2+1,color)
  }
  r(u-2,v-1,5,4,dark);r(u-1,v,3,2,'#ffbc83')
 }
 c.clearRect(0,0,canvas.width,canvas.height);c.save();c.translate(...origin)
 const jump=a==='Success'?Math.max(0,1-((ms%2000-360)/300)**2):0
 const inset=Math.round(jump*4)
 r(7+inset,33,22-2*inset,2,'#29203250')
 if(a==='Success')c.translate(0,-Math.round(9*jump))
 if(a==='Return'&&f>=9)item(28,19)
 if(a==='ChangingShelter')item(25,26)
 c.translate(8+(a==='Return'&&f>=9?-Math.min(5,f-8):0),9)
 if(dir==='left'||mirror){c.translate(20,0);c.scale(-1,1)}
 const crouch=a==='Sneak'?Math.min(5,Math.floor(Math.max(0,ms)/80)):0
 if(a==='Kick'){
  let u=Math.max(0,Math.min(1,(f-6)/7))
  r(17+9*u,23-12*u*(1-u),3,2,'#584d41');r(17+9*u,23-12*u*(1-u),2,1,'#bcad94')
 }
 for(let i of [-1,1]){

  let x=8+(side?leg*(['Slow','Wandering'].includes(a)?2:4):3)*i,y=21-(i*leg>0?2:0)
  if(a==='Kick'&&i===1&&f>=5&&f<=9){x=14+Math.min(f-5,9-f);y=19}
  if(crouch){x=8+i*(4+leg);r(x,19,5,4,dark)}
  if(sit){x+=3;r(x-2,20,7,4,dark)}
  r(x,18,4,6,dark);r(x,y+2,5,2,'#402f31');r(x+1,y+2,3,1,'#bf8050')
 }
 if(crouch){c.translate(2,crouch);headY=1}
 if(a==='Down'){headY=3;eyes=-1;c.translate(0,1)}
 c.translate(lean,sit?(pulse>2?3:2):leg?-1:a==='Entertaining'?-nod:0)
 if(a==='Idle')c.translate(0,pulse>2?1:0)
 const scan=a==='Approaching',turn=(scan||a==='Observing'||a==='Slow'||a==='Wandering')?[-1,0,1,0][f>>2]:0
 if(scan){r(1,12,16,7,dark);r(2,13,14,4,'#437b73');c.translate(0,1)}
 const worn=!['Sleeping','Loot','ChangingShelter'].includes(a)
 if(worn&&!back)bag(side?-4:0,12)
 r(3,12,14,10,dark);r(4,13,12,8,'#296066');r(5,14,9,5,'#458780');r(5,17,3,3,'#bd825a')
 r(9,14,2,7,'#234e56');r(4,12,12,3,'#af4933');r(5,13,8,1,'#ff8e42')
 if(lift)r(8,10-lift,5,lift+2,'#db925e')
 if(worn&&!back){
  for(let x of side?[6]:[5,14]){r(x,13,2,7,'#693e32');r(x,15,2,2,sand)}
 }
 if(back&&worn)bag(5,13)
 if(a==='Failure'&&f>=7){eyes=-1;headY=1;closed=f>=10}
 if(scan){headY=2;eyes=turn}
 
 c.save();c.translate((lean<0?-1:0)+turn*3,headY-lift)
 if(!scan&&turn){side=true;back=false;eyes=1}
 if(turn<0){c.translate(20,0);c.scale(-1,1);eyes=1}
 r(3,4,14,9,dark);r(2,6,16,5,dark);r(4,5,12,7,'#674132')
 if(!back){
  r(side?9:5,7,side?8:11,5,'#ffc088');r(7,12,8,1,'#cf7957')
  for(let x of side?[14]:[8,14]){
   if(a==="Down"||closed||a==='Search'&&pulse>0)r(x-1,9,3,1,dark)
   else r(x+eyes,scan?7+Math.floor(f%4/2)*2:8,1,2,dark)
  }
  r(11,11,2,a==='Socializing'&&f%2?2:1,wood);r(5,6,5,2,dark)
 }
 // Chestnut hair gathered at the nape with an ochre tie.
 const hair='#543135',shine='#965337',ink='#342631'
 r(3,3,14,4,ink);r(5,1,10,5,ink);r(7,0,6,2,ink)
 r(4,4,12,2,hair);r(6,2,8,3,hair);r(7,1,5,1,hair)
 r(6,3,4,1,shine);r(5,4,2,1,shine);r(11,2,2,1,shine)
 if(!back){
  r(3,6,3,6,hair);r(6,6,2,2,hair);r(8,6,3,1,hair)
  r(12,6,2,1,hair);r(15,6,2,side?1:5,hair)
  if(!side)r(4,10,1,4,ink)
 }else{r(4,6,12,5,hair);r(6,7,1,3,shine);r(13,7,1,3,shine)}
 const bx=back?10:side||turn?0:2,by=back?12:11
 r(bx-3,by-3,7,7,ink);r(bx-4,by-2,9,5,ink)
 r(bx-2,by-2,5,5,hair);r(bx-3,by-1,7,3,hair)
 r(bx-2,by-1,2,1,shine);r(bx-1,by-2,3,1,shine)
 if(back)r(8,8,5,1,'#ffbf53')
 else r(bx+2,by-3,2,3,'#ffbf53')
 if(a==='Anxious'){r(18,5+f%6,2,3,'#6bdbff');r(18,6+f%6,1,1,white)}
 c.restore()
 let left=[3,18],right=[16,18]
 if(walk){left=[4-leg*4,17+leg];right=[15+leg*4,17-leg]}
 if(sit){left=[6,17];right=[15,17]}
 if(a==='Greet')right=[19+(f%4<2?3:-2),9+f%3]
 if(a==='Loot'){left=[2+Math.min(f,5),13+Math.min(f,6)];right=[f<7?14:8+Math.min(8,f-7),16]}
 if(a==='Down'){left=[3,19];right=[16,19]}
 if(a==='Idle'){left=[4,18];right=[15,18]}
 if(a==='Volunteer'){left=[9+pulse,18];right=[16,13]}
 if(a==='Success'){right=[18,13-pulse];if(jump>.2)left=[-1,11]}
 if(a==='Stealing')right=[16+Math.min(7,pulse*2),18-pulse]
 if(a==='Return'&&f<9)right=[14+f,15]
 if(a==='Inventory'){right=[16-pulse*2,16];left=[5,17]}
 if(a==='Shopping')right=[17+pulse,16]
 if(a==='Eating')right=[16,19-pulse]
 if(a==='SeekingCare')right=[6,16+pulse]
 if(a==='Entertaining'){left=[1,17-pulse*2];right=[19,9+pulse*2]}
 if(a==='Anxious')right=[15,11+f%2]
 if(a==='Socializing')right=[18,17-pulse]
 if(a==='Search')right=[18,10+nod]
 if(a==='Failure'){
  left=[1,16]
  right=f<7?[21,14]:f===7?[21,10]:[16+f%2,3+2*(f%2)]
  if(f>=3&&f<10){
   const y=f===3?-9:-11
   r(8,y,5,10,dark);r(9,y+1,3,5,'#ff9a32');r(9,y+7,3,2,'#ffcf55')
   r(10,y+1,1,4,white)
  }
  if(f>=8){
   r(6,11,3,1,'#ed8662');r(13,11,3,1,'#ed8662')
   r(0,5+f%3,2,3,'#62c8ed');r(1,5+f%3,1,1,white)
   r(20,1+f%2,2,1,wood);r(21,4+f%2,2,1,wood)
  }
 }
 arm(4,15,...left)
 if(a==='Failure'&&f>=8){arm(15,15,21,11);arm(21,11,...right)}
 else arm(15,15,...right)
 if(a==='Eating'){r(9,16-pulse,7,5,wood);r(10,15-pulse,5,5,'#efa54e');r(11,16-pulse,3,1,white)}
 if(a==='Volunteer'){
  const end=2+pulse*4
  for(let i=0;i<17;i++){let x=18+(end-18)*i/16;r(x,6+i,2,1,'#71402d');r(x,6+i,1,1,'#e9af68')}
  r(end-3,21,7,2,wood);r(end-4,23,9,3,'#d89b42')
  for(let i=-3;i<=3;i+=2)r(end+i,23,1,3,white)
  for(let j=0;j<4;j++)r(end+(f<8?1:-1)*(5+j),24-(j+f)%4,2,1,'#fff1cc')
  r(15,12,3,2,'#ffc088')
 }
 if(a==='Loot'){
  let n=Math.min(6,f)
  bag(-4+n*2,11+Math.min(n,4),Math.max(0,f-7))
  if(f>6)r(8+f-7,17,3,2,'#ffc088')
 }
 if(a==='Success'){
  if(canvas.dataset.food==='yes')item(16,5-pulse)
  else {r(17,5-pulse,6,7,wood);r(18,5-pulse,4,6,'#ffd638');r(19,6-pulse,1,3,white)}
  for(let x of [15,25]){r(x-1,4+f%3,3,1,white);r(x,3+f%3,1,3,white)}
 }
 if(a==='SeekingCare'){
  for(const x of [8,14]){
   const drop=(f+(x===14?3:0))%8
   r(x-1,8,3,1,dark)
   r(x-1,9,2,4,'#389edb')
   r(x,9,1,3,'#b5f5ff')
   r(x-1,11+Math.floor(drop/2),2,2,'#67d7ff')
   r(x,11+Math.floor(drop/2),1,1,white)
  }
 }
 if(a==='Inventory')item(7,15+f%2)
 if(a==='Shopping'&&f>7)item(11,16)
 if(a==='Return'&&f<9)item(12+f,13)

 if(a==='Sleeping'){r(17,3-pulse,5,1,white);r(17,7-pulse,5,1,white);for(let i=1;i<4;i++)r(21-i,3+i-pulse,1,1,white)}
 c.restore()
}

// Shared simulation clock. Changing speed keeps the current animation phase.
let rate=1,anchor=performance.now(),base=0,stepStart=0
function simTime(now=performance.now()){return base+(now-anchor)*rate}
function fast(){
 const now=performance.now()
 base=simTime(now);anchor=now
 rate=rate===4?1:rate*2
 $('fast').textContent='⏩ 快进 '+rate+'×'
 if(!timer)play()
}
function advance(){
 if(!timer)return
 if(simTime()-stepStart>=4900){
  if(t===71||t===stopAt){stop();return}
  t++;draw()
 }
 timer=requestAnimationFrame(advance)
}
const film=document.createElement('canvas')
film.width=1280;film.height=864
function compose(){
 const c=film.getContext('2d'),rect=$('land').getBoundingClientRect()
 c.imageSmoothingEnabled=false
 c.drawImage($('land'),0,64,1280,800)
 const scale=1280/rect.width
 for(const el of ['#tags span','#scene button canvas','#bubble,#dish,#lyonIcon','#badge','#actionLabel'].flatMap(sel=>Array.from(document.querySelectorAll(sel)))){
  const b=el.getBoundingClientRect()
  if(!b.width||!b.height)continue
  let x=(b.left-rect.left)*scale,y=64+(b.top-rect.top)*scale
  if(el.tagName==='CANVAS'){c.drawImage(el,x,y,b.width*scale,b.height*scale);continue}
  if(!el.textContent)continue
  c.font=(el.id==='actionLabel'||el.classList.contains('tag'))?'bold 18px sans-serif':'24px sans-serif'
  const w=c.measureText(el.textContent).width+14
  x=Math.max(0,Math.min(1280-w,x+b.width*scale/2-w/2))
  y=Math.max(64,y+b.height*scale/2-16)
  c.fillStyle=el.id==='badge'?'#ffcb65':'#17332cdd';c.fillRect(x,y,w,32)
  c.fillStyle=el.id==='badge'?'#342610':'white';c.fillText(el.textContent,x+7,y+24)
 }
 c.save();c.globalAlpha=cfg.weather.fogOpacity;c.drawImage($('fog'),0,64,1280,800);c.restore()
 const feedback=$('feedback')
 if(+feedback.style.opacity>0){
  c.save();c.globalAlpha=Number(feedback.style.opacity);c.font='bold 21px sans-serif'
  for(const item of feedback.children){
   const pos=item.getBoundingClientRect(),x=(pos.left-rect.left)*scale,y=64+(pos.top-rect.top)*scale
   c.fillStyle='#102724';c.fillRect(x,y,c.measureText(item.textContent).width+14,28)
   c.fillStyle=getComputedStyle(item).color;c.fillText(item.textContent,x+7,y+22)
  }
  c.restore()
 }
 c.fillStyle='#142c26';c.fillRect(0,0,1280,64)
 c.font='bold 26px sans-serif';c.fillStyle='#ffe3a5'
 c.fillText('奥托里柯丝    '+$('time').textContent+'    '+rows[t][k].社区公开记录.内容+'    '+rate+'×',28,42,1220)
}
function saveFilm(blob,ext){
 if(!blob?.size){$('notice').textContent='导出失败，请使用新版 Chrome 或 Edge';return}
 const link=document.createElement('a')
 link.href=URL.createObjectURL(blob);link.download='THIEF-'+Date.now()+'.'+ext
 link.click();setTimeout(()=>URL.revokeObjectURL(link.href),60000)
 $('notice').textContent='已生成 '+ext.toUpperCase()
}
function shot(){compose();film.toBlob(b=>saveFilm(b,'png'))}
let recorder,refresh
function record(){
 const btn=$('record')
 if(recorder){btn.disabled=true;recorder.stop();return}
 let stream
 function cleanup(){
  clearInterval(refresh);stream?.getTracks().forEach(track=>track.stop())
  recorder=null;btn.disabled=false;btn.textContent='● 录屏';btn.style.color=''
 }
 try{
  compose();stream=film.captureStream(30)
  const chunks=[],rec=new MediaRecorder(stream)
  rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)}
  rec.onerror=()=>{$('notice').textContent='录制中断';cleanup()}
  rec.onstop=()=>{
   cleanup()
   saveFilm(new Blob(chunks,{type:rec.mimeType}),rec.mimeType.includes('mp4')?'mp4':'webm')
  }
  rec.start(1000);recorder=rec;refresh=setInterval(compose,33)
  btn.textContent='■ 停止并保存';btn.style.color='#ff9b89';$('notice').textContent='录制中 · 仅游戏地图，无声'
 }catch{cleanup();$('notice').textContent='当前浏览器不支持录屏，请用 Chrome 或 Edge'}
}
