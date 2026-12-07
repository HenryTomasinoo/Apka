import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Rally Game 2.2 – Mountain Rally",
    page_icon="🏎️",
    layout="centered"
)

# Ukrycie zbędnych marginesów i stopki Streamlit dla lepszego widoku gry
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
        }
        footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True
)

game_html = r"""
<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="UTF-8">
<style>
  html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: Arial, sans-serif;
    overflow: hidden;
  }
  #rally11:focus {
    outline: none;
  }
  button {
    cursor: pointer;
    transition: filter 0.15s;
  }
  button:hover {
    filter: brightness(1.15);
  }
</style>
</head>
<body>

<div id="rally11" tabindex="0" style="max-width:960px;margin:auto;background:#15191d;padding:12px;border-radius:10px;color:white;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:5px;margin-bottom:7px">
    <b style="font-size:18px">RALLY GAME 2.2 – MOUNTAIN RALLY</b>
    <span id="rally11hud" style="font-family:monospace;font-size:13px;font-weight:bold;color:#fff">80 KM/H | 0 m</span>
  </div>

  <canvas id="rally11canvas" width="320" height="240"
    style="display:block;width:100%;height:auto;image-rendering:pixelated;border:2px solid #777;border-radius:5px;background:#4e9bd8"></canvas>

  <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:7px;font-size:13px;font-weight:bold;margin-top:9px;color:#fff">
    <span>W / ↑ – GAZ</span>
    <span>S / ↓ – HAMULEC</span>
    <span>A / ← – LEWO</span>
    <span>D / → – PRAWO</span>
    <span>C – KOLOR AUTA</span>
    <span>U – ULEPSZENIE</span>
  </div>

  <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:11px">
    <button id="rally11start" style="padding:10px 18px;background:#1768bd;color:white;border:0;border-radius:5px;font-weight:bold;font-size:13px">START / RESET</button>
    <button id="rally11pause" style="padding:10px 18px;background:#555;color:white;border:0;border-radius:5px;font-weight:bold;font-size:13px">PAUZA</button>
    <button id="rally11car" style="padding:10px 15px;background:#245b39;color:white;border:0;border-radius:5px;font-weight:bold;font-size:13px">ZMIANA AUTA</button>
    <button id="rally11upgrade" style="padding:10px 15px;background:#80551e;color:white;border:0;border-radius:5px;font-weight:bold;font-size:13px">ULEPSZENIE</button>
  </div>

  <div id="rally11info" style="text-align:center;font-size:13px;font-weight:bold;color:#fff;margin-top:9px">Wciśnij START, aby rozpocząć rajd.</div>
</div>

<script>
(function(){
  const root=document.getElementById("rally11");
  if(!root || root.dataset.started==="1") return;
  root.dataset.started="1";

  // Automatyczne ustawienie fokusu wewnątrz iframe Streamlit, aby działała klawiatura
  window.focus();
  root.focus();
  root.addEventListener("click", () => root.focus());

  const canvas=root.querySelector("#rally11canvas");
  const ctx=canvas.getContext("2d");
  const W=320,H=240,horizon=112;
  const hud=root.querySelector("#rally11hud");
  const info=root.querySelector("#rally11info");

  let speed=0,distance=0,offset=0,velocity=0;
  let running=false,paused=false,finished=false;
  let elapsed=0,damage=0,upgrade=0,colorIndex=0;
  let record=null,lastTime=0,message="",messageTime=0;
  let offroadNow=false;

  const FINISH=5000;
  const keys={w:false,s:false,a:false,d:false};

  const colors=[
    ["#002369","#0041af","#0755d0","#3181ee","#72b0ff"],
    ["#17202b","#333d4c","#596778","#9aa9b9","#d0d9e2"],
    ["#4b090d","#a3121b","#df2029","#ff5b53","#ffaaa0"],
    ["#064326","#08713c","#079d51","#42c879","#a0ffbd"]
  ];

  const route=[
    {at:300,shift:-105,len:420,dir:"LEWY"},
    {at:900,shift:125,len:420,dir:"PRAWY"},
    {at:1500,shift:-90,len:380,dir:"LEWY"},
    {at:2100,shift:115,len:450,dir:"PRAWY"},
    {at:2750,shift:-130,len:420,dir:"LEWY"},
    {at:3400,shift:100,len:400,dir:"PRAWY"},
    {at:4100,shift:-110,len:450,dir:"LEWY"}
  ];

  const surfaces=[
    {a:0,b:1200,name:"SZUTER",grip:1,color:"#92734e"},
    {a:1200,b:1900,name:"BŁOTO",grip:.68,color:"#624a36"},
    {a:1900,b:3000,name:"SZUTER",grip:1,color:"#92734e"},
    {a:3000,b:3700,name:"ASFALT",grip:1.18,color:"#55575a"},
    {a:3700,b:FINISH,name:"SZUTER",grip:1,color:"#92734e"}
  ];

  function clamp(v,a,b){return Math.max(a,Math.min(b,v));}

  function rand(seed){
    let s=seed>>>0;
    return function(){
      s=(s*1664525+1013904223)>>>0;
      return s/4294967296;
    };
  }

  let random=rand(12345);

  function curve(pos){
    let v=0;
    for(const t of route){
      let q=clamp((pos-t.at)/t.len,0,1);
      q=q*q*(3-2*q);
      v+=t.shift*q;
    }
    return v;
  }

  function edges(y){
    const p=clamp((y-horizon)/(H-horizon),0,1);
    const half=17+139*p;
    const center=W/2+curve(distance+(1-p)*480)-curve(distance);
    return [center-half,center+half];
  }

  function surface(){
    return surfaces.find(s=>distance>=s.a&&distance<s.b)||surfaces[0];
  }

  function text(str,x,y,size,color,align){
    ctx.save();
    ctx.font="bold "+size+"px Arial";
    ctx.textAlign=align||"left";
    ctx.textBaseline="alphabetic";
    ctx.lineJoin="round";
    ctx.lineWidth=Math.max(2,size*.22);
    ctx.strokeStyle="rgba(0,0,0,.85)";
    ctx.strokeText(str,x,y);
    ctx.fillStyle=color||"#fff";
    ctx.fillText(str,x,y);
    ctx.restore();
  }

  function drawBackground(){
    random=rand(12345);

    const sky=ctx.createLinearGradient(0,0,0,145);
    sky.addColorStop(0,"#4b98d5");
    sky.addColorStop(1,"#b9d9e8");
    ctx.fillStyle=sky;
    ctx.fillRect(0,0,W,H);

    for(let i=0;i<9;i++){
      const x=(i*43+12)%350-15;
      const y=18+(i%4)*13;
      ctx.fillStyle="#e4edf0";
      ctx.fillRect(x,y,20,3);
      ctx.fillRect(x+5,y-3,16,5);
      ctx.fillRect(x+15,y,13,3);
    }

    function mountain(points,color){
      ctx.fillStyle=color;
      ctx.beginPath();
      ctx.moveTo(points[0][0],points[0][1]);
      for(let i=1;i<points.length;i++){
        ctx.lineTo(points[i][0],points[i][1]);
      }
      ctx.lineTo(W,145);
      ctx.lineTo(0,145);
      ctx.closePath();
      ctx.fill();
    }

    mountain(
      [[-20,121],[20,91],[47,106],[91,54],[121,98],
       [161,68],[198,104],[248,57],[284,102],[340,75]],
      "#718d9a"
    );

    mountain(
      [[-20,129],[34,96],[73,116],[116,76],[153,112],
       [204,83],[243,116],[290,83],[340,115]],
      "#365f78"
    );

    ctx.fillStyle="#e8eee9";

    ctx.beginPath();
    ctx.moveTo(78,69);
    ctx.lineTo(91,54);
    ctx.lineTo(103,74);
    ctx.lineTo(97,70);
    ctx.lineTo(92,77);
    ctx.lineTo(86,68);
    ctx.closePath();
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(234,71);
    ctx.lineTo(248,57);
    ctx.lineTo(264,79);
    ctx.lineTo(253,72);
    ctx.lineTo(247,79);
    ctx.closePath();
    ctx.fill();

    const palette=["#183f25","#20512b","#2c6231","#39713a","#28542e"];

    for(let i=0;i<115;i++){
      const x=i*3-5;
      const y=123+random()*12;
      const h=13+random()*22;

      ctx.fillStyle=palette[Math.floor(random()*palette.length)];
      ctx.fillRect(x,y-h,7,h+20);
      ctx.fillRect(x-3,y-h+7,13,7);
      ctx.fillRect(x-1,y-h,9,8);
    }

    ctx.fillStyle="#34752e";
    ctx.fillRect(0,130,W,110);

    const grass=["#225a27","#367c2e","#438333","#2c6928","#518b37","#1d5024"];

    for(let i=0;i<1000;i++){
      ctx.fillStyle=grass[Math.floor(random()*grass.length)];
      ctx.fillRect(
        random()*W,
        130+random()*110,
        1+random()*4,
        1+random()*3
      );
    }

    for(let i=0;i<120;i++){
      const x=random()*W;
      const y=145+random()*90;

      ctx.fillStyle=["#4b8e32","#5c963b","#28612a","#6b9c3c"][Math.floor(random()*4)];
      ctx.fillRect(x,y,4+random()*8,2+random()*5);
    }
  }

  function drawRoad(){
    const l=[],r=[];

    for(let y=horizon;y<=H;y+=2){
      const e=edges(y);
      l.push([e[0],y]);
      r.push([e[1],y]);
    }

    ctx.beginPath();
    ctx.moveTo(l[0][0],l[0][1]);

    for(const p of l.slice(1))ctx.lineTo(p[0],p[1]);
    for(const p of r.reverse())ctx.lineTo(p[0],p[1]);

    ctx.closePath();

    const s=surface();
    ctx.fillStyle=s.color;
    ctx.fill();

    ctx.save();
    ctx.clip();

    const scroll=Math.floor(distance*2);

    for(let i=0;i<750;i++){
      const x=(i*47+Math.floor(i/5)*13)%320;
      const y=horizon+((i*31+scroll)%128);
      if(y>=H)continue;

      ctx.fillStyle=s.name==="ASFALT"?"#64666a":
        s.name==="BŁOTO"?"#76563c":
        ["#a88960","#806448","#b3956b","#70583d"][i%4];

      ctx.fillRect(x,y,1+(i%3),1);
    }

    if(s.name!=="ASFALT"){
      for(let y=horizon+5;y<H;y+=5){
        const e=edges(y);
        const width=e[1]-e[0];

        ctx.fillStyle=s.name==="BŁOTO"?"#3d3028":"#70563b";
        ctx.fillRect(e[0]+width*.36,y,3,2);
        ctx.fillRect(e[0]+width*.64,y,3,2);
      }
    }else{
      for(let y=horizon+8;y<H;y+=13){
        const e=edges(y);
        ctx.fillStyle="#d5cb91";
        ctx.fillRect((e[0]+e[1])/2-1,y,2,5);
      }
    }

    ctx.restore();

    if(s.name!=="ASFALT"){
      for(let i=0;i<34;i++){
        const y=horizon+((i*37+Math.floor(distance*3))%125);
        const e=edges(y);
        const x=e[0]+(e[1]-e[0])*((i*29%100)/100);

        ctx.fillStyle=["#76644d","#b09a78","#5d5143"][i%3];
        ctx.fillRect(x,y,2+i%3,1+i%2);
      }
    }
  }

  function drawShoulders(){
    const left=[],right=[];

    for(let y=horizon;y<=H;y+=2){
      const e=edges(y);
      left.push([e[0]-2,y]);
      right.push([e[1]+2,y]);
    }

    ctx.fillStyle="#36772d";

    ctx.beginPath();
    ctx.moveTo(0,horizon);
    for(const p of left)ctx.lineTo(p[0],p[1]);
    ctx.lineTo(0,H);
    ctx.closePath();
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(W,horizon);
    for(const p of right)ctx.lineTo(p[0],p[1]);
    ctx.lineTo(W,H);
    ctx.closePath();
    ctx.fill();

    for(let y=horizon+3;y<H;y+=4){
      const e=edges(y);
      const n=(y*7)%14;

      ctx.fillStyle="#5a953a";
      ctx.fillRect(Math.max(0,e[0]-5-n),y,3,2);
      ctx.fillRect(Math.min(W-3,e[1]+3+n),y,3,2);

      ctx.fillStyle="#205326";
      ctx.fillRect(Math.max(0,e[0]-11-n),y+2,4,2);
      ctx.fillRect(Math.min(W-4,e[1]+8+n),y+2,4,2);
    }
  }

  const trees=[];
  const bushes=[];
  const flowers=[];

  const tr=rand(777),br=rand(888),fr=rand(999);

  for(let i=0;i<250;i++){
    trees.push({
      world:20+i*24+tr()*22,
      side:i%2?-1:1,
      type:i%3,
      shade:Math.floor(tr()*3),
      size:.7+tr()*.7
    });
  }

  for(let i=0;i<450;i++){
    bushes.push({
      world:10+i*13+br()*15,
      side:i%2?-1:1,
      size:.5+br()*.8,
      shade:Math.floor(br()*3)
    });
  }

  for(let i=0;i<160;i++){
    flowers.push({
      world:25+i*35+fr()*20,
      side:i%2?-1:1,
      color:["#fff1cf","#e7c6ed","#e8d34f"][i%3]
    });
  }

  const pines=[
    ["#102d19","#174522","#27622d","#448b3e"],
    ["#15371d","#20512a","#326c34","#589044"],
    ["#0c2917","#194326","#2a612e","#3b7c3b"]
  ];

  const leaves=[
    ["#194326","#28602d","#3d7b34","#70a447"],
    ["#31552a","#4c7732","#71953b","#a0ae4a"],
    ["#194b30","#287348","#4b9552","#80b85c"]
  ];

  const birch=["#e0d9bd","#eee8d4","#77786a","#c2c5b4"];

  const shrub=[
    ["#173c20","#24582a","#367637","#559747"],
    ["#1c4722","#2b642e","#3c8038","#69a94d"],
    ["#12351d","#20532a","#326d35","#5a9847"]
  ];

  function drawPine(x,y,s,shade){
    if(s<.025)return;
    const p=pines[shade];

    ctx.save();
    ctx.translate(x,y);
    ctx.scale(s,s);

    ctx.fillStyle="rgba(0,0,0,.2)";
    ctx.fillRect(-12,0,24,3);

    ctx.fillStyle="#503820";
    ctx.fillRect(-2,-42,5,42);

    ctx.fillStyle="#86613b";
    ctx.fillRect(-1,-40,2,37);

    ctx.fillStyle=p[0];
    ctx.fillRect(-8,-76,16,8);
    ctx.fillRect(-14,-68,28,8);
    ctx.fillRect(-20,-60,40,8);
    ctx.fillRect(-24,-52,48,8);
    ctx.fillRect(-20,-44,40,8);
    ctx.fillRect(-13,-38,26,6);

    ctx.fillStyle=p[1];
    ctx.fillRect(-6,-74,12,6);
    ctx.fillRect(-12,-66,24,6);
    ctx.fillRect(-17,-58,34,6);
    ctx.fillRect(-20,-50,40,6);
    ctx.fillRect(-14,-42,28,5);

    ctx.fillStyle=p[2];
    ctx.fillRect(-5,-74,7,4);
    ctx.fillRect(3,-68,8,4);
    ctx.fillRect(-13,-64,8,4);
    ctx.fillRect(8,-58,8,4);
    ctx.fillRect(-19,-54,8,4);
    ctx.fillRect(10,-48,8,4);

    ctx.fillStyle=p[3];
    ctx.fillRect(-4,-73,4,3);
    ctx.fillRect(5,-67,4,3);
    ctx.fillRect(-12,-62,4,3);
    ctx.fillRect(11,-56,4,3);

    ctx.restore();
  }

  function drawBirch(x,y,s){
    if(s<.025)return;

    ctx.save();
    ctx.translate(x,y);
    ctx.scale(s,s);

    ctx.fillStyle="rgba(0,0,0,.2)";
    ctx.fillRect(-12,0,24,3);

    ctx.fillStyle=birch[0];
    ctx.fillRect(-3,-51,6,51);

    ctx.fillStyle=birch[1];
    ctx.fillRect(-2,-49,3,46);

    ctx.fillStyle=birch[2];
    ctx.fillRect(-3,-40,4,3);
    ctx.fillRect(1,-29,3,2);
    ctx.fillRect(-3,-18,4,3);

    ctx.fillStyle="#245c31";
    ctx.fillRect(-12,-61,24,12);
    ctx.fillRect(-18,-53,36,12);
    ctx.fillRect(-13,-70,26,12);
    ctx.fillRect(-7,-76,14,9);

    ctx.fillStyle="#55934b";
    ctx.fillRect(-9,-67,7,5);
    ctx.fillRect(2,-72,7,5);
    ctx.fillRect(7,-54,7,5);

    ctx.restore();
  }

  function drawOak(x,y,s,shade){
    if(s<.025)return;
    const p=leaves[shade];

    ctx.save();
    ctx.translate(x,y);
    ctx.scale(s,s);

    ctx.fillStyle="rgba(0,0,0,.2)";
    ctx.fillRect(-14,0,28,3);

    ctx.fillStyle="#59402b";
    ctx.fillRect(-3,-40,7,40);

    ctx.fillStyle=p[0];
    ctx.fillRect(-12,-58,24,17);
    ctx.fillRect(-20,-51,40,15);
    ctx.fillRect(-16,-66,32,14);
    ctx.fillRect(-7,-72,17,12);

    ctx.fillStyle=p[1];
    ctx.fillRect(-15,-57,12,9);
    ctx.fillRect(0,-64,13,9);
    ctx.fillRect(9,-52,10,8);

    ctx.fillStyle=p[2];
    ctx.fillRect(-11,-60,6,5);
    ctx.fillRect(2,-65,7,5);
    ctx.fillRect(10,-54,6,5);

    ctx.fillStyle=p[3];
    ctx.fillRect(-7,-68,4,4);
    ctx.fillRect(7,-62,4,4);

    ctx.restore();
  }

  function drawBush(x,y,s,shade){
    if(s<.025)return;
    const p=shrub[shade];

    ctx.save();
    ctx.translate(x,y);
    ctx.scale(s,s);

    ctx.fillStyle="rgba(0,0,0,.2)";
    ctx.fillRect(-13,0,27,3);

    ctx.fillStyle=p[0];
    ctx.fillRect(-11,-12,22,12);
    ctx.fillRect(-16,-8,32,7);
    ctx.fillRect(-7,-17,14,7);

    ctx.fillStyle=p[1];
    ctx.fillRect(-13,-10,8,7);
    ctx.fillRect(-6,-15,9,8);
    ctx.fillRect(4,-13,9,8);
    ctx.fillRect(10,-8,7,6);

    ctx.fillStyle=p[2];
    ctx.fillRect(-10,-13,5,4);
    ctx.fillRect(-3,-17,5,4);
    ctx.fillRect(5,-14,5,4);
    ctx.fillRect(11,-9,4,3);

    ctx.fillStyle=p[3];
    ctx.fillRect(-5,-15,3,3);
    ctx.fillRect(6,-12,3,3);

    ctx.restore();
  }

  function drawFlower(x,y,color){
    ctx.fillStyle="#39782d";
    ctx.fillRect(x,y-7,1,7);

    ctx.fillStyle=color;
    ctx.fillRect(x-2,y-9,2,2);
    ctx.fillRect(x+1,y-9,2,2);
    ctx.fillRect(x-1,y-11,2,2);

    ctx.fillStyle="#e6c84b";
    ctx.fillRect(x,y-9,1,1);
  }

  function drawVegetation(){
    const objects=[];

    function collect(list,type){
      for(const item of list){
        const ahead=item.world-distance;
        if(ahead< -35||ahead>480)continue;

        const p=ahead/480;
        const y=horizon+(1-p)*(H-horizon);
        const e=edges(y);
        const depth=1-p;
        const scale=(.12+Math.pow(depth,1.25)*2)*item.size;
        const x=item.side<0
          ?e[0]-26*depth*item.size
          :e[1]+26*depth*item.size;

        objects.push({x,y,scale,item,type});
      }
    }

    collect(trees,"tree");
    collect(bushes,"bush");
    collect(flowers,"flower");

    objects.sort((a,b)=>a.y-b.y);

    for(const o of objects){
      if(o.type==="tree"){
        if(o.item.type===0)drawPine(o.x,o.y,o.scale,o.item.shade);
        else if(o.item.type===1)drawBirch(o.x,o.y,o.scale);
        else drawOak(o.x,o.y,o.scale,o.item.shade);
      }else if(o.type==="bush"){
        drawBush(o.x,o.y,o.scale,o.item.shade);
      }else{
        drawFlower(o.x,o.y,o.item.color);
      }
    }
  }

  const car=document.createElement("canvas");
  car.width=120;
  car.height=75;
  const c=car.getContext("2d");

  function rect(x,y,w,h,color){
    c.fillStyle=color;
    c.fillRect(x,y,w,h);
  }

  function poly(points,color){
    c.fillStyle=color;
    c.beginPath();
    c.moveTo(points[0][0],points[0][1]);
    for(let i=1;i<points.length;i++)c.lineTo(points[i][0],points[i][1]);
    c.closePath();
    c.fill();
  }

  function buildCar(){
    c.clearRect(0,0,120,75);

    const p=colors[colorIndex];
    const dark=p[0],mid=p[1],blue=p[2],light=p[3],high=p[4];

    c.fillStyle="rgba(0,0,0,.55)";
    c.beginPath();
    c.ellipse(60,65,52,8,0,0,Math.PI*2);
    c.fill();

    rect(5,34,18,26,"#08090b");
    rect(97,34,18,26,"#08090b");

    rect(9,39,11,15,"#777d83");
    rect(100,39,11,15,"#777d83");
    rect(12,41,5,11,"#343940");
    rect(103,41,5,11,"#343940");

    poly([
      [22,15],[32,8],[88,8],[98,15],
      [108,27],[113,48],[108,59],
      [98,63],[22,63],[12,59],[7,48],[12,27]
    ],mid);

    poly([
      [5,38],[8,30],[15,27],[23,29],[27,36],
      [27,51],[23,57],[8,57],[5,51]
    ],dark);

    poly([
      [115,38],[112,30],[105,27],[97,29],[93,36],
      [93,51],[97,57],[112,57],[115,51]
    ],dark);

    poly([
      [8,38],[11,32],[17,30],[23,33],[25,39],
      [25,49],[21,54],[11,54],[8,49]
    ],mid);

    poly([
      [112,38],[109,32],[103,30],[97,33],[95,39],
      [95,49],[99,54],[109,54],[112,49]
    ],mid);

    poly([[34,10],[86,10],[96,28],[24,28]],"#101a27");
    poly([[38,12],[82,12],[90,25],[30,25]],"#20364e");

    poly([[38,13],[47,13],[38,24],[31,24]],"#435c72");
    rect(69,13,3,11,"#31495f");
    rect(27,26,66,2,dark);

    rect(14,18,7,13,dark);
    rect(99,18,7,13,dark);
    rect(10,15,100,5,dark);
    rect(8,12,104,4,mid);
    rect(12,10,96,3,light);
    rect(15,9,90,2,high);

    poly([
      [24,29],[96,29],[101,46],[96,53],
      [24,53],[19,46]
    ],blue);

    rect(26,30,68,2,light);
    rect(28,32,64,1,high);

    poly([[12,30],[32,29],[35,44],[14,45]],"#790b12");
    rect(15,31,16,5,"#ed4a42");
    rect(17,36,14,4,"#f0c6b5");
    rect(16,41,16,3,"#d52b30");
    rect(13,45,19,2,"#5a1116");

    poly([[88,29],[108,30],[106,45],[85,44]],"#790b12");
    rect(89,31,16,5,"#ed4a42");
    rect(90,36,14,4,"#f0c6b5");
    rect(88,41,16,3,"#d52b30");
    rect(88,45,19,2,"#5a1116");

    rect(36,31,48,15,mid);
    rect(39,33,42,1,light);

    c.save();
    c.font="bold 7px Arial";
    c.textAlign="center";
    c.textBaseline="middle";
    c.lineWidth=1;
    c.strokeStyle="#392b08";
    c.strokeText("SUBARU",60,43);
    c.fillStyle="#ffdf00";
    c.fillText("SUBARU",60,43);
    c.restore();

    rect(84,39,8,3,"#aab5c0");
    c.fillStyle="#ed3030";
    c.font="bold 4px Arial";
    c.textAlign="center";
    c.fillText("STI",88,42);

    rect(45,48,30,9,"#10131a");
    rect(48,49,24,6,"#eeeeea");

    c.fillStyle="#141414";
    c.font="bold 6px monospace";
    c.textAlign="center";
    c.fillText("WRX",60,55);

    poly([
      [12,54],[25,57],[95,57],[108,54],
      [112,62],[102,65],[18,65],[8,62]
    ],dark);

    rect(22,58,76,2,light);
    rect(27,62,66,3,"#171b22");

    rect(17,57,9,4,"#e52a27");
    rect(94,57,9,4,"#e52a27");

    rect(27,64,10,5,"#777d83");
    rect(28,64,7,2,"#c4c9cb");

    rect(30,54,60,1,high);
    rect(36,46,48,1,dark);
  }

  buildCar();

  function currentTurn(){
    for(const t of route){
      const remain=t.at-distance;
      if(remain>=0 && remain<480){
        return {
          dir:t.dir,
          remain:Math.floor(remain)
        };
      }
    }
    return null;
  }

  function drawTurn(){
    const t=currentTurn();
    if(!t)return;

    ctx.fillStyle="#101419";
    ctx.fillRect(235,7,78,43);

    ctx.strokeStyle="#ddd";
    ctx.strokeRect(235.5,7.5,77,42);

    text(t.dir,241,18,8,"#fff");

    const arrow=t.dir==="LEWY"?"↶":"↷";
    text(arrow,275,35,19,"#ffdc28","center");
    text(t.remain+" m",241,44,8,"#64ff78");
  }

  function drawFinish(){
    const remaining=FINISH-distance;

    if(remaining>0&&remaining<480){
      const y=horizon+(1-remaining/480)*(H-horizon);
      const e=edges(y);

      for(let x=e[0];x<e[1];x+=6){
        ctx.fillStyle=(Math.floor(x/6)%2)?"#111":"#eee";
        ctx.fillRect(x,y-2,6,3);
      }

      text("META",W/2,y-5,8,"#fff","center");
    }
  }

  function timeString(t){
    const m=Math.floor(t/60);
    const s=Math.floor(t%60);
    const ms=Math.floor((t%1)*100);

    return String(m).padStart(2,"0")+":"+
      String(s).padStart(2,"0")+"."+
      String(ms).padStart(2,"0");
  }

  function drawHUD(){
    ctx.fillStyle="rgba(10,15,20,.92)";
    ctx.fillRect(5,5,96,20);
    text(Math.floor(speed)+" KM/H",10,19,10,"#fff");

    ctx.fillStyle="rgba(10,15,20,.92)";
    ctx.fillRect(5,29,96,16);
    text(surface().name,10,40,9,"#fff");

    ctx.fillStyle="rgba(10,15,20,.92)";
    ctx.fillRect(5,49,96,19);
    text("USZKODZENIA",10,59,8,"#fff");

    ctx.fillStyle="#333";
    ctx.fillRect(10,62,84,4);

    ctx.fillStyle=damage>65?"#e33":damage>30?"#e9a52c":"#52c95b";
    ctx.fillRect(10,62,84*damage/100,4);

    ctx.fillStyle="rgba(10,15,20,.92)";
    ctx.fillRect(112,7,90,17);
    text(timeString(elapsed),157,19,9,"#fff","center");

    ctx.fillStyle="rgba(10,15,20,.92)";
    ctx.fillRect(112,28,90,16);
    text(Math.floor(distance)+" / "+FINISH+" m",157,40,8,"#fff","center");

    if(offroadNow){
      ctx.fillStyle="rgba(120,20,10,.94)";
      ctx.fillRect(105,52,110,18);
      text("POZA DROGĄ!",160,65,10,"#ff7777","center");
    }
  }

  function drawCar(){
    const carX=160+offset*.55;

    ctx.drawImage(car,carX-60,158,120,75);

    if(damage>50){
      ctx.fillStyle="rgba(35,35,35,.45)";
      ctx.fillRect(carX-18,164,6,5);
      ctx.fillRect(carX+12,160,5,4);
    }

    if(offroadNow){
      ctx.fillStyle="rgba(190,160,105,.65)";
      ctx.fillRect(carX-43,220,7,3);
      ctx.fillRect(carX+34,224,6,3);
      ctx.fillRect(carX-50,213,4,2);
    }
  }

  function render(){
    ctx.clearRect(0,0,W,H);

    drawBackground();
    drawShoulders();
    drawRoad();
    drawVegetation();
    drawFinish();
    drawTurn();
    drawCar();
    drawHUD();

    if(messageTime>0){
      ctx.fillStyle="rgba(0,0,0,.85)";
      ctx.fillRect(42,82,236,24);
      text(message,160,98,10,"#fff","center");
    }

    if(paused){
      ctx.fillStyle="rgba(0,0,0,.72)";
      ctx.fillRect(0,0,W,H);
      text("PAUZA",160,123,22,"#fff","center");
    }

    if(finished){
      ctx.fillStyle="rgba(0,0,0,.88)";
      ctx.fillRect(35,75,250,95);

      text("META!",160,100,19,"#f6e5a5","center");
      text("CZAS: "+timeString(elapsed),160,122,11,"#fff","center");
      text("REKORD: "+timeString(record||elapsed),160,141,11,"#fff","center");
      text("START / RESET – kolejny przejazd",160,158,9,"#fff","center");
    }
  }

  function update(dt){
    if(finished)return;

    const s=surface();

    if(keys.w)speed+=65*dt;
    else if(keys.s)speed-=125*dt;
    else speed-=9*dt;

    speed=clamp(speed,0,(190+upgrade*9)*(1-damage/160));

    let steer=(keys.d?1:0)-(keys.a?1:0);

    velocity+=steer*260*(.35+speed/150)*s.grip*dt;
    velocity*=Math.max(0,1-(2.1+upgrade*.08)*dt);
    offset=clamp(offset+velocity*dt,-330,330);

    const carX=160+offset*.55;

    const e=edges(195);
    const roadCenter=(e[0]+e[1])/2;
    const roadHalf=(e[1]-e[0])/2;

    offroadNow=Math.abs(carX-roadCenter)>roadHalf-13;

    if(offroadNow){
      speed=Math.max(0,speed-55*dt);
      velocity*=Math.max(0,1-1.8*dt);
      damage=clamp(damage+speed*.018*dt,0,100);

      if(messageTime<=0){
        message="POZA DROGĄ! WRACAJ NA SZUTER!";
        messageTime=1.2;
      }
    }

    if(Math.abs(offset)>300){
      damage=clamp(damage+5*dt,0,100);
    }

    distance+=speed*dt*.8;
    elapsed+=dt;

    if(messageTime>0)messageTime-=dt;

    if(distance>=FINISH){
      distance=FINISH;
      finished=true;
      running=false;

      if(record===null||elapsed<record){
        record=elapsed;
      }

      info.textContent="META! Czas: "+timeString(elapsed)+
        " | Rekord: "+timeString(record);

      message="ODCINEK UKOŃCZONY!";
      messageTime=5;
    }
  }

  function clearKeys(){
    for(const k in keys)keys[k]=false;
  }

  function keyDown(e){
    const k=e.key.toLowerCase();

    if([
      "w","a","s","d",
      "arrowup","arrowdown","arrowleft","arrowright"
    ].includes(k)){
      e.preventDefault();
    }

    if(k==="w"||k==="arrowup")keys.w=true;
    if(k==="s"||k==="arrowdown")keys.s=true;
    if(k==="a"||k==="arrowleft")keys.a=true;
    if(k==="d"||k==="arrowright")keys.d=true;

    if(k==="c")changeCar();
    if(k==="u")upgradeCar();
  }

  function keyUp(e){
    const k=e.key.toLowerCase();

    if(k==="w"||k==="arrowup")keys.w=false;
    if(k==="s"||k==="arrowdown")keys.s=false;
    if(k==="a"||k==="arrowleft")keys.a=false;
    if(k==="d"||k==="arrowright")keys.d=false;
  }

  window.addEventListener("keydown",keyDown);
  window.addEventListener("keyup",keyUp);
  window.addEventListener("blur",clearKeys);

  function changeCar(){
    colorIndex=(colorIndex+1)%colors.length;
    buildCar();

    info.textContent="Zmieniono kolor Subaru.";
    render();
    root.focus();
  }

  function upgradeCar(){
    upgrade=Math.min(5,upgrade+1);

    info.textContent="Ulepszenie "+upgrade+"/5 – lepsze osiągi.";
    render();
    root.focus();
  }

  root.querySelector("#rally11car").onclick=changeCar;
  root.querySelector("#rally11upgrade").onclick=upgradeCar;

  root.querySelector("#rally11start").onclick=function(){
    speed=80;
    distance=0;
    offset=0;
    velocity=0;
    damage=0;
    elapsed=0;
    finished=false;
    paused=false;
    running=true;
    offroadNow=false;
    messageTime=0;

    clearKeys();
    lastTime=0;

    info.textContent="Rajd rozpoczęty! Powodzenia!";
    render();
    root.focus();
  };

  root.querySelector("#rally11pause").onclick=function(){
    if(!running&&!paused)return;

    paused=!paused;
    clearKeys();
    lastTime=0;

    info.textContent=paused?"PAUZA":"Jazda trwa!";
    render();
    root.focus();
  };

  window.addEventListener("error",function(e){
    info.textContent="BŁĄD JS: "+(e.message||"nieznany błąd");
    info.style.color="#ff7777";
  });

  try{
    render();

    requestAnimationFrame(function loop(timestamp){
      if(!root.isConnected)return;

      if(!lastTime)lastTime=timestamp;

      const dt=Math.min((timestamp-lastTime)/1000,.05);
      lastTime=timestamp;

      if(running&&!paused){
        update(dt);
      }

      render();

      hud.textContent=Math.floor(speed)+" KM/H | "+
        Math.floor(distance)+" m";

      requestAnimationFrame(loop);
    });

    info.textContent="Gra gotowa. Wciśnij START!";

  }catch(err){
    info.textContent="BŁĄD GRY: "+err.message;
    info.style.color="#ff7777";
    console.error(err);
  }
})();
</script>
</body>
</html>
"""

# Wyświetlenie komponentu HTML (wysokość dobrana pod proporcje 4:3 + panel sterowania)
components.html(game_html, height=660, scrolling=False)
