// Pixel skyline of Neon District. Draw once at native pixel resolution.
const ctx = document.querySelector('canvas').getContext('2d')
let seed = 192
function rand(n) {
  seed = seed * 16807 % 2147483647
  return Math.floor(seed / 2147483647 * n)
}
function box(x,y,w,h,color) {
  ctx.fillStyle = color
  ctx.fillRect(x,y,w,h)
}
const sky = ctx.createLinearGradient(0,0,0,220)
;['#101138','#492489','#b948b2','#ff807d','#ffc187'].forEach((c,i)=>sky.addColorStop(i/4,c))
box(0,0,640,290,sky)
for(let i=0;i<380;i++) box(rand(640),rand(138),1,1,'#ffe9ff99')
const glow = ctx.createRadialGradient(464,111,50,464,111,134)
glow.addColorStop(0,'#ff956c99')
glow.addColorStop(1,'#ff678000')
box(0,0,640,290,glow)
for(let y=-64;y<=64;y++){
  if(y>6 && y%9<y/18) continue
  const w=Math.round(Math.sqrt(4096-y*y))
  box(464-w,111+y,w*2,1,`hsl(${39-y*.36} 100% ${76-y*.24}%)`)
}
for(let i=0;i<45;i++){
  const x=rand(640), y=60+rand(95)
  for(let j=0;j<6;j++) box(x+rand(44),y+rand(6),rand(66),rand(3),'#ff9cbb42')
}
;['#a44898','#703884','#412566','#211946','#0d0c26'].forEach((color,k)=>{
  for(let x=0;x<640;){
    const w=6+rand(12+k*5)
    const y=160+k*23-rand(48)-Math.floor(Math.min(1,Math.abs(x-460)/115)*rand(92))
    box(x,y,w,290-y,color)
    box(x+2,y-5,w-5,5,color)
    if(rand(3)===0){
      box(x+4,y-24,1,24,color)
      box(x+4,y-25,1,2,'#ff8ba5')
    }
    if(k>1){
      const light=rand(2)?'#fc5ab4':'#54eafa'
      box(x,y,1,42,light)
      for(let a=x+3;a<x+w-2;a+=4)
        for(let b=y+4;b<285;b+=5)
          if(!rand(4)) box(a,b,2,2,light+'99')
    }
    x+=w+rand(3)
  }
})
// Spire with twin illuminated fins and a floating beacon.
for(let i=0;i<4;i++){
  box(557-i*5,42+i*19,8+i*10,220,'#171337')
  box(557-i*5,42+i*19,2,75,'#80fff6')
  box(564+i*5,42+i*19,1,75,'#fe58ca')
}
for(let i=-10;i<=10;i++)box(560-Math.floor((10-Math.abs(i))/2),24+i,11-Math.abs(i),1,'#87fff5')
