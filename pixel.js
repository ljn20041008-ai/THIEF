// 32 × 20 ground tiles. Logical simulation coordinates map to walkable tiles.
const loc=cfg.tiles
const roads=Array.from({length:20},(_,y)=>Array.from({length:32},(_,x)=>
 ([5,10,16].includes(y)&&x>=4&&x<=27)||([10,16,22].includes(x)&&y>=5&&y<=16)))
function route(from,to){
 let q=[[from]],seen=new Set([String(from)])
 for(let p of q){
  let [x,y]=p.at(-1)
  if(String([x,y])===String(to))return p
  for(let n of [[x+1,y],[x-1,y],[x,y+1],[x,y-1]])
   if(roads[n[1]]?.[n[0]]&&!seen.has(String(n))){seen.add(String(n));q.push([...p,n])}
 }
 throw Error('地图节点不连通')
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
 fence(46,38,6);fence(385,36,6);fence(196,192,8);fence(62,189,5)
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
 house(168,152,false);house(360,152,true)
 for(let x of [62,99,237,288,430,458])tree(x,142)
 for(let [x,y] of [[256,225],[65,119],[446,205]]){
 oval(x,y,27,13,'#60874c');oval(x,y,25,11,sand);oval(x,y,24,10,'#5097a6');oval(x,y+2,22,7,'#72c4bf')
 for(let i=0;i<5;i++)box(x-15+rand(30),y-5+rand(10),5,1,'#c0e6ce')
 }
 for(let x of [62,93,123,207,309,465])tree(x,243-rand(12))
 group(412,248,()=>{
 box(-26,-26,52,26,'#6c6360')
 for(let j=0;j<7;j++)for(let i=0;i<6;i++){
 if(j>3&&i>1&&i<5)continue
 box(-29+i*9+(j%2)*4,-6-j*6,8,5,rand(2)?'#b29474':'#c6aa89')}
 box(-9,-23,15,23,dark);box(-7,-18,12,3,wood);box(-7,-12,12,3,wood)
 for(let i=0;i<12;i++)box(rand(45)-25,-rand(8),5,3,'#89806b')
 })
 for(let x of [133,193,330,388]){box(x,139,3,16,dark);box(x-3,133,9,10,dark);box(x-2,134,7,7,'#ffd668')}
}
landscape()
// Slouching traveller, patched teal jacket and worn ochre cap.
const motions={
 Moving:'移动 · 四向行走',Observing:'观察 · 眨眼停步',Search:'检索 · 眯眼点头',Socializing:'交流 · 眼神左右移动',
 Eating:'进食 · 举起面包，闭眼点头',Resting:'休息 · 坐下倚靠',Sleeping:'睡眠 · 闭眼呼吸',Inventory:'物品管理 · 站立整理',
 Stealing:'偷窃 · 伸手、停顿、收回',Approaching:'目标评估 · 放慢脚步',Leaving:'离开目标 · 转身走开',Loot:'赃物管理 · 耸肩',
 ChangingShelter:'切换据点 · 放下背包倚靠',Adjust:'日程调整 · 停步转向',Volunteer:'义工 · 点头整理物品',
 Helping:'无名善意 · 放下物品后转身',Deny:'嘴硬心软 · 摆手移开视线',Watching:'意外卷入 · 伸长脖子',Return:'物品归还 · 递出物品后退',
 Fleeing:'跑开 · 加速摆臂',Wandering:'闲逛 · 慢步张望',Anxious:'紧张 · 发抖、冒汗',Shopping:'购买 · 付款收货',SeekingCare:'求医 · 按住手臂',Entertaining:'娱乐 · 踏步摇摆'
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
 const origin=canvas.id==='stage'?previewOrigin(a).map((n,i)=>n+(i?canvas.height:canvas.width)/2):[4,4]
 drawPose(canvas,a,ms,travel,mirror,origin)
}
function drawPose(canvas,a,ms,travel,mirror,origin){
 const c=canvas.getContext('2d'),f=Math.floor(Math.max(ms,0)/125)%16
 const pulse=Math.round(2-2*Math.cos(f*Math.PI/8)),nod=pulse>=3?2:0
 let walk=['Moving','Approaching','Fleeing','Wandering','Leaving','Adjust'].includes(a)
 let dir=travel||({Moving:['down','left','up','right'][f>>2],Leaving:f<3?'down':'left',Fleeing:'right',Approaching:'right',Adjust:f<6?'right':'left',Wandering:f<8?'right':'left',Helping:f>=11?'up':'down'}[a]||'down')
 let back=dir==='up',side=dir==='left'||dir==='right'
 let leg=walk?[0,1,0,-1][Math.floor(ms/(a==='Fleeing'?64:a==='Approaching'?210:115))%4]||0:0
 if(a==='Adjust'&&f>=4&&f<=8)leg=0
 const sit=a==='Sleeping'||(['Resting','ChangingShelter'].includes(a)&&f>=3&&f<15)
 let lean=sit?(a==='Sleeping'?-3:-1-Math.floor(pulse/2)):a==='Anxious'?f%2:a==='Entertaining'?Math.round((pulse-2)*1.5):0
 let lift=a==='Watching'?pulse:0
 let headY=['Search','Eating','Volunteer'].includes(a)?nod:a==='Sleeping'?2+(pulse>2):a==='Helping'&&f>=6&&f<=10?2:0
 let eyes=a==='Socializing'?(f<7?-1:1):a==='Deny'?-1:0
 let closed=a==='Sleeping'||(a==='Eating'&&nod)||f===14||(a==='Observing'&&[3,4,9].includes(f))
 function r(x,y,w,h,color){c.fillStyle=color;c.fillRect(Math.round(x),Math.round(y),w,h)}
 function item(x,y){r(x,y,7,6,dark);r(x+1,y+1,5,4,'#cd8344');r(x+3,y+1,1,4,white);r(x,y+1,7,1,sand)}
 function arm(x,y,u,v){
  for(let color of [dark,'#418078']){
   let z=color===dark?2:1
   for(let i=0;i<=10;i++)r(x+(u-x)*i/10-z,y+(v-y)*i/10-z,z*2+1,z*2+1,color)
  }
  r(u-2,v-1,5,4,dark);r(u-1,v,3,2,'#ffbc83')
 }
 c.clearRect(0,0,canvas.width,canvas.height);c.save();c.translate(...origin)
 r(7,33,22,2,'#29203250')
 if(a==='Helping'&&f>=8)item(25,27)
 if(a==='Return'&&f>=9)item(28,19)
 if(a==='ChangingShelter')item(25,26)
 c.translate(8+(a==='Return'&&f>=9?-Math.min(5,f-8):0),9)
 if(dir==='left'||mirror){c.translate(20,0);c.scale(-1,1)}
 for(let i of [-1,1]){
  let x=8+(side?leg*4:3)*i,y=21-(i*leg>0?2:0)
  if(sit){x+=3;r(x-2,20,7,4,dark)}
  r(x,18,4,6,dark);r(x,y+2,5,2,'#402f31');r(x+1,y+2,3,1,'#bf8050')
 }
 c.translate(lean,sit?(pulse>2?3:2):leg?-1:a==='Entertaining'?-nod:a==='Helping'&&f>=6&&f<=10?2:0)
 r(3,12,14,10,dark);r(4,13,12,8,'#296066');r(5,14,9,5,'#458780');r(5,17,3,3,'#bd825a')
 r(9,14,2,7,'#234e56');r(4,12,12,3,'#af4933');r(5,13,8,1,'#ff8e42')
 if(lift)r(8,10-lift,5,lift+2,'#db925e')
 if(back){r(6,15,8,6,wood);r(7,15,6,3,sand)}
 c.save();c.translate(lean<0?-1:0,headY-lift)
 r(3,4,14,9,dark);r(2,6,16,5,dark);r(4,5,12,7,'#674132')
 if(!back){
  r(side?9:5,7,side?8:11,5,'#ffc088');r(7,12,8,1,'#cf7957')
  for(let x of side?[14]:[8,14]){
   if(closed||a==='Search'&&pulse>0)r(x-1,9,3,1,dark)
   else r(x+eyes,8,1,2,dark)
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
 const bx=back?10:side?0:2,by=back?12:11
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
 if(a==='Deny')right=[19+(f%4<2?3:-2),9+f%3]
 if(a==='Loot'){left=[1,18-pulse*2];right=[19,18-pulse*2]}
 if(a==='Helping'&&f<9)right=[16,16+Math.min(5,f)]
 if(a==='Stealing')right=[16+Math.min(7,pulse*2),18-pulse]
 if(a==='Return'&&f<9)right=[14+f,15]
 if(a==='Volunteer'||a==='Inventory'){right=[16-pulse*2,16];left=[5,17]}
 if(a==='Shopping')right=[17+pulse,16]
 if(a==='Eating')right=[16,19-pulse]
 if(a==='SeekingCare')right=[6,16+pulse]
 if(a==='Entertaining'){left=[1,17-pulse*2];right=[19,9+pulse*2]}
 if(a==='Anxious')right=[15,11+f%2]
 if(a==='Socializing')right=[18,17-pulse]
 if(a==='Search')right=[18,10+nod]
 arm(4,15,...left);arm(15,15,...right)
 if(a==='Eating'){r(9,16-pulse,7,5,wood);r(10,15-pulse,5,5,'#efa54e');r(11,16-pulse,3,1,white)}
 if(a==='Volunteer')item(5+pulse*3,18-nod)
 if(a==='Inventory')item(7,15+f%2)
 if(a==='Shopping'&&f>7)item(11,16)
 if(a==='Helping'&&f<8)item(14,14+Math.floor(f*.7))
 if(a==='Return'&&f<9)item(12+f,13)
 if(a==='Stealing'&&f>=7&&f<15){r(right[0]-1,right[1]-3,4,4,wood);r(right[0],right[1]-3,2,3,'#ffe05c')}
 if(a==='Sleeping'){r(17,3-pulse,5,1,white);r(17,7-pulse,5,1,white);for(let i=1;i<4;i++)r(21-i,3+i-pulse,1,1,white)}
 c.restore()
}
