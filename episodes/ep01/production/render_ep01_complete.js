const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { spawnSync } = require('node:child_process');
const { chromium } = require('playwright');

const repo = 'C:/Users/Anirudh/AI_STORY_STUDIO';
const episodePath = path.join(repo, 'episodes/ep01/episode.json');
const episode = JSON.parse(fs.readFileSync(episodePath, 'utf8'));
const duration = episode.metadata.target_duration_seconds;
const fps = 24;
const w = 1080;
const h = 1920;
const whereExe = spawnSync('where.exe', ['ffmpeg.exe'], { encoding: 'utf8' });
const ffmpeg = whereExe.status === 0 ? whereExe.stdout.trim().split(/\r?\n/)[0] : null;
if (!ffmpeg) throw new Error('FFmpeg must be installed and available on PATH.');
const ffprobe = ffmpeg.replace('ffmpeg.exe', 'ffprobe.exe');
const output = path.resolve(process.argv[2] || path.join(repo, 'output/THE_LAST_LEDGER_Episode_1.mp4'));
fs.mkdirSync(path.dirname(output), { recursive: true });
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'last-ledger-'));
const names = Object.fromEntries(episode.characters.map(c => [c.id, c.name]));
const dialogue = [];
let sceneOffset = 0;
for (const scene of [...episode.scenes].sort((a, b) => a.order - b.order)) {
  for (const line of scene.dialogue || []) dialogue.push({ ...line, speaker: names[line.speaker_id], at: sceneOffset + line.start_seconds });
  sceneOffset += scene.duration_seconds;
}
fs.writeFileSync(path.join(temp, 'dialogue.json'), JSON.stringify(dialogue));
const studyPage = path.join(repo, 'episodes/ep01/backgrounds/richards_private_study_night_page18.png');
const studyBase64 = fs.readFileSync(studyPage).toString('base64');

const pageHtml = String.raw`<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;background:#0a1018;width:1080px;height:1920px;overflow:hidden}canvas{display:block;width:1080px;height:1920px}
</style></head><body><canvas id="c" width="1080" height="1920"></canvas><script>
const W=1080,H=1920,DURATION=${duration},FPS=${fps}, scenes=${JSON.stringify(episode.scenes)}, lines=${JSON.stringify(dialogue)}, names=${JSON.stringify(names)};
const studyArt=new Image();studyArt.src='data:image/png;base64,${studyBase64}';
const c=document.querySelector('#c'),g=c.getContext('2d'); let start=0,rec,parts=[]; const S=Math.min(W/1080,H/1920);
const C={ink:'#19242b',cream:'#f1e7d4',gold:'#d5ad68',muted:'#a9aaa4',skin:'#e9bda1'};
function rr(x,y,w,h,r,col,stroke=null,lw=3){g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=col;g.fill();if(stroke){g.lineWidth=lw;g.strokeStyle=stroke;g.stroke()}}
function line(x1,y1,x2,y2,col='#38454b',lw=4){g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.lineWidth=lw;g.strokeStyle=col;g.stroke()}
function text(t,x,y,size,color='#f7efe2',font='Georgia',align='left'){g.font=size+'px '+font;g.fillStyle=color;g.textAlign=align;g.fillText(t,x,y)}
function glow(x,y,r,color){const z=g.createRadialGradient(x,y,0,x,y,r);z.addColorStop(0,color);z.addColorStop(1,'transparent');g.fillStyle=z;g.fillRect(x-r,y-r,2*r,2*r)}
function roomBase(kind,t){
 if(kind==='private_study'){
   g.drawImage(studyArt,113,106,672,1203,0,0,W,H);
   g.fillStyle='rgba(7,10,15,.23)';g.fillRect(0,0,W,H);
   text('HAYES  •  PRIVATE STUDY',72,330,24,'rgba(241,231,212,.62)','Arial');
   for(let i=0;i<14;i++){let x=(i*181+Math.sin(t*.25+i)*36)%W,y=(i*271+t*(7+i%4))%H;g.fillStyle='rgba(238,221,182,.15)';g.fillRect(x,y,3,3)}
   return;
 }
 let top=kind==='hospital_room'?'#233846':kind==='living_room'?'#342a28':'#18232b',bottom=kind==='hospital_room'?'#70808a':kind==='living_room'?'#765b45':'#50443a';
 let gr=g.createLinearGradient(0,0,0,H);gr.addColorStop(0,top);gr.addColorStop(.68,bottom);gr.addColorStop(1,'#151819');g.fillStyle=gr;g.fillRect(0,0,W,H);
 // cinematic wall panels, floor and practical lights
 for(let x=44;x<W;x+=244){g.fillStyle='rgba(240,222,183,.035)';g.fillRect(x,290,2,1050)}
 g.fillStyle='rgba(0,0,0,.18)';g.fillRect(0,1280,W,640);
 if(kind==='private_study'){
   glow(850,330,500,'rgba(181,204,229,.19)');rr(680,230,270,390,12,'#263946','#83919b',4);line(815,240,815,610,'#83919b',4);line(687,420,944,420,'#83919b',4);
   g.fillStyle='rgba(213,173,104,.18)';g.fillRect(0,1150,W,14);rr(100,1138,880,48,8,'#513b2d','#ab8557',4);rr(178,1180,724,58,4,'#372b24','#805c3b',3);
   for(let i=0;i<5;i++){rr(192+i*55,1110-(i%2)*14,38,28,3,['#7e3e37','#546979','#96744c'][i%3]);}
   rr(795,1040,118,92,48,'#d8b672');glow(840,1084,230,'rgba(235,188,94,.11)');
   text('HAYES  •  PRIVATE STUDY',72,330,24,'rgba(241,231,212,.52)','Arial');
 } else if(kind==='hospital_room'){
   for(let i=0;i<3;i++)rr(90+i*310,310,260,470,18,'#344954','#647984',3);
   rr(700,310,292,390,18,'#b8d5d1','#d7e8df',3);rr(735,345,222,320,8,'#6d8f91');
   rr(100,1150,880,320,30,'#596e7c','#bdc5c4',5);rr(140,1065,800,180,42,'#d4d9d1','#eff0e8',4);
   rr(90,1350,900,200,26,'#718896','#c2d0d2',4);rr(117,1294,265,96,38,'#e6e1d5');
   rr(848,795,95,240,16,'#dbe3d9','#9ba9a9',4);rr(864,820,64,74,8,'#1b3536');
   g.strokeStyle='#8fe1c5';g.lineWidth=5;g.beginPath();for(let x=875;x<921;x+=8)g.lineTo(x,850+Math.sin((x+t*35)*.09)*11);g.stroke();
   text('ST. MARY’S  /  ROOM 214',72,330,24,'rgba(241,231,212,.58)','Arial');
 }else{
   rr(100,400,880,520,16,'#775848','#b29776',5);rr(135,440,810,350,12,'#253039','#ac9277',4);
   rr(110,1190,860,310,58,'#9a7659','#d4b68e',5);rr(138,1115,340,185,55,'#b78c69');rr(600,1115,340,185,55,'#b78c69');
   rr(245,1490,590,46,8,'#5b4334');rr(273,1532,34,122,7,'#392d28');rr(772,1532,34,122,7,'#392d28');
   rr(815,260,142,178,4,'#d5c5a7','#e2d2b4',5);rr(832,277,108,144,2,'#536069');
   text('HAYES  /  LIVING ROOM',72,330,24,'rgba(241,231,212,.52)','Arial');
 }
 // drifting dust catches light
 for(let i=0;i<20;i++){let x=(i*181+Math.sin(t*.25+i)*36)%W,y=(i*271+t*(7+i%4))%H;g.fillStyle='rgba(238,221,182,.12)';g.fillRect(x,y,3,3)}
}
const people={
 richard_hayes:{name:'RICHARD',skin:'#d4a587',hair:'#92938c',suit:'#555b5c',shirt:'#bac7c9',age:58,build:1},
 ethan_hayes:{name:'ETHAN',skin:'#d7a27e',hair:'#302b2a',suit:'#26384a',shirt:'#cbd6dc',age:25,build:.94},
 daniel_hayes:{name:'DANIEL',skin:'#bc876b',hair:'#4a3d36',suit:'#48514d',shirt:'#d6c9b2',age:31,build:1.02},
 victoria_hayes:{name:'VICTORIA',skin:'#dfb39a',hair:'#554849',suit:'#624b55',shirt:'#d1b9a7',age:54,build:.98}
};
function person(id,cx,base,height,expr='neutral',speaking=false,t=0,pose='stand'){
 const p=people[id],q=height/720;g.save();g.translate(cx,base);g.scale(q*p.build,q);
 let bob=Math.sin(t*3.2)*2, armwave=speaking?Math.sin(t*5)*7:Math.sin(t*1.8)*2;
 // soft ground shadow and leg silhouette
 g.fillStyle='rgba(0,0,0,.28)';g.beginPath();g.ellipse(0,5,130,23,0,0,Math.PI*2);g.fill();
 const coat=p.suit,skin=p.skin;rr(-78,-340,57,335,24,'#263035','#131b20',5);rr(22,-340,57,335,24,'#263035','#131b20',5);rr(-89,-30,78,38,14,'#302c29');rr(15,-30,78,38,14,'#302c29');
 // torso and coat
 g.beginPath();g.moveTo(-63,-605);g.quadraticCurveTo(-115,-584,-125,-480);g.lineTo(-107,-340);g.lineTo(104,-340);g.lineTo(124,-480);g.quadraticCurveTo(112,-584,63,-605);g.closePath();g.fillStyle=coat;g.fill();g.strokeStyle='#202a2f';g.lineWidth=6;g.stroke();
 g.beginPath();g.moveTo(-38,-600);g.lineTo(0,-543);g.lineTo(39,-600);g.lineTo(13,-450);g.lineTo(-12,-450);g.closePath();g.fillStyle=p.shirt;g.fill();
 // shoulders and arms, with a small speaking gesture
 g.save();g.translate(-91,-565);g.rotate((pose==='clutch'?.6:pose==='fall'?1.15:0.1)+armwave/90);rr(-22,-3,46,180,21,coat,'#202a2f',5);rr(-20,142,42,121,18,skin,'#6c5146',4);g.restore();
 g.save();g.translate(91,-565);g.rotate((pose==='clutch'?-.78:pose==='fall'?-1.02:-.12)-armwave/90);rr(-22,-3,46,180,21,coat,'#202a2f',5);rr(-20,142,42,121,18,skin,'#6c5146',4);g.restore();
 for(let y=-480;y<-370;y+=43){g.fillStyle='#b6a58a';g.beginPath();g.arc(0,y,4,0,Math.PI*2);g.fill()}
 // neck, ears and head
 rr(-26,-650,52,64,15,skin,'#704d43',3);g.fillStyle=skin;g.beginPath();g.ellipse(0,-708+bob,91,104,0,0,Math.PI*2);g.fill();g.strokeStyle='#754f45';g.lineWidth=5;g.stroke();
 g.beginPath();g.ellipse(-89,-710+bob,15,26,0,0,Math.PI*2);g.ellipse(89,-710+bob,15,26,0,0,Math.PI*2);g.fillStyle=skin;g.fill();g.stroke();
 // hair silhouette / age accents
 g.beginPath();g.moveTo(-91,-735+bob);g.quadraticCurveTo(-100,-825,0,-822);g.quadraticCurveTo(98,-818,90,-730);g.quadraticCurveTo(52,-770,15,-765);g.quadraticCurveTo(-34,-744,-91,-735);g.closePath();g.fillStyle=p.hair;g.fill();
 if(p.age>45){for(let i=0;i<3;i++)line(-50,-748+i*9,45,-752+i*8,'rgba(245,235,215,.2)',3)}
 let angry=expr==='angry'||expr==='defensive',worried=expr==='grave'||expr==='alarmed'||expr==='shocked';
 // brows
 line(-56,-724+bob,-20,-(angry?730:718)+bob,'#493b36',6);line(20,-(angry?730:718)+bob,56,-724+bob,'#493b36',6);
 // eyes
 for(const ex of [-36,36]){g.fillStyle='#f4eadd';g.beginPath();g.ellipse(ex,-693+bob,17,11,0,0,Math.PI*2);g.fill();g.fillStyle='#536064';g.beginPath();g.arc(ex,-692+bob,6,0,Math.PI*2);g.fill();g.fillStyle='#171b1a';g.beginPath();g.arc(ex,-692+bob,3,0,Math.PI*2);g.fill()}
 // nose, expression mouth, facial creases
 line(0,-687+bob,-6,-657+bob,'#986c5a',4);line(-6,-657+bob,7,-653+bob,'#986c5a',3);
 if(p.age>45){line(-57,-675+bob,-34,-671+bob,'rgba(102,66,55,.5)',2);line(34,-671+bob,57,-675+bob,'rgba(102,66,55,.5)',2)}
 g.beginPath();if(speaking){g.ellipse(0,-638+bob,expr==='shocked'?16:12,9+Math.abs(Math.sin(t*13))*12,0,0,Math.PI*2)}else if(angry){g.moveTo(-18,-635+bob);g.quadraticCurveTo(0,-646+bob,18,-635+bob)}else if(worried){g.moveTo(-17,-639+bob);g.quadraticCurveTo(0,-626+bob,17,-639+bob)}else{g.moveTo(-16,-638+bob);g.quadraticCurveTo(0,-629+bob,16,-638+bob)}g.strokeStyle='#693f3b';g.lineWidth=5;g.stroke();if(speaking){g.fillStyle='#5b3435';g.fill()}
 if(id==='ethan_hayes'){line(-20,-520,20,-520,'rgba(220,231,236,.55)',3)}
 g.restore();
}
function keyProp(x,y,scale=1,rot=0){g.save();g.translate(x,y);g.rotate(rot);g.scale(scale,scale);g.strokeStyle='#d4b05f';g.lineWidth=13;g.beginPath();g.arc(-26,0,25,0,Math.PI*2);g.moveTo(-1,0);g.lineTo(72,0);g.lineTo(72,18);g.moveTo(48,0);g.lineTo(48,15);g.stroke();g.restore()}
function ledger(x,y,s=1){g.save();g.translate(x,y);g.scale(s,s);rr(-110,-75,220,150,12,'#503225','#c39b64',7);line(-80,-42,82,-42,'#d1b37f',4);line(-80,-10,60,-10,'#d1b37f',4);line(-80,22,76,22,'#d1b37f',4);rr(-10,-75,12,150,4,'#b28d58');g.restore()}
function hospitalPatient(x,y,t){
  // Resting profile, pillow, hospital gown and blanket are drawn independently
  // of the full-body rig so Richard reads as lying in the hospital bed.
  rr(x-205,y-75,390,175,52,'#e6e1d5','#f4f0e6',4);
  rr(x-110,y+30,420,210,45,'#d1d9d6','#f0ede2',4);
  g.fillStyle='#eef0e9';g.beginPath();g.ellipse(x-20,y-42,115,93,-.12,0,Math.PI*2);g.fill();g.strokeStyle='#806252';g.lineWidth=5;g.stroke();
  g.fillStyle='#92938c';g.beginPath();g.moveTo(x-123,y-50);g.quadraticCurveTo(x-125,y-146,x-12,y-142);g.quadraticCurveTo(x+86,y-130,x+91,y-45);g.quadraticCurveTo(x+22,y-94,x-35,y-87);g.closePath();g.fill();
  g.fillStyle='#d4a587';g.beginPath();g.ellipse(x-15,y-35,85,67,-.12,0,Math.PI*2);g.fill();
  line(x-77,y-55,x-42,y-53,'#594943',5);line(x+10,y-55,x+43,y-53,'#594943',5);
  line(x-73,y-54,x-43,y-54,'#624942',3);line(x+8,y-54,x+39,y-54,'#624942',3);
  line(x-28,y-38,x-31,y-20,'#986c5a',3);line(x-41,y-8,x-14,y-8,'#714b43',3);
  for(let i=0;i<3;i++)line(x-62,y-103+i*9,x+45,y-104+i*8,'rgba(245,235,215,.22)',2);
  // rising blanket hides the lower body and keeps the bedside monitor visible
  g.beginPath();g.moveTo(x-210,y+90);g.quadraticCurveTo(x-55,y+18,x+115,y+95);g.lineTo(x+195,y+232);g.lineTo(x-236,y+232);g.closePath();g.fillStyle='#718896';g.fill();g.strokeStyle='#bccbd0';g.lineWidth=4;g.stroke();
  line(x+82,y-10,x+198,y-98,'#8f4040',3);
}
function paperReveal(t){
 rr(150,1220,780,350,15,'#201b17','#b7986d',5);rr(190,1190,700,290,8,'#eee1c2','#c3a77b',4);
 // aged photograph with a warehouse and a fire glow
 rr(215,1212,238,156,2,'#382f2b','#88735a',3);g.fillStyle='#56473c';g.fillRect(230,1290,206,63);rr(275,1252,102,52,2,'#372f2b');glow(330,1294,98,'rgba(218,101,48,.55)');
 rr(478,1212,365,160,5,'#e2d2ad','#c3ad82',2);text('OCT  •  INCIDENT REPORT',501,1248,18,'#554a3d','Arial');line(501,1272,812,1272,'#a6977c',2);line(501,1296,787,1296,'#a6977c',2);line(501,1320,806,1320,'#a6977c',2);
 rr(226,1380,620,95,3,'#f4e8cc','#c3a77b',2);text('NOVEMBER 17, 2011 — THE NIGHT EVERYTHING CHANGED.',248,1417,21,'#423c34','Georgia');text('THE BOY WAS NEVER SUPPOSED TO BE THERE.',248,1450,23,'#6b312a','Georgia');
}
function activeLine(abs){return lines.find(l=>abs>=l.at&&abs<l.at+ (l.end_seconds-l.start_seconds))}
function drawScene(abs){
 let index=0,offset=0,scene;for(const s of scenes){if(abs<offset+s.duration_seconds){scene=s;break}offset+=s.duration_seconds;index++}if(!scene){scene=scenes.at(-1);offset=DURATION-scene.duration_seconds;index=scenes.length-1}
 const local=abs-offset, t=local;
 roomBase(scene.location_id,t);
 // restrained top vignette and episode slug
 let vg=g.createLinearGradient(0,0,0,470);vg.addColorStop(0,'rgba(5,11,16,.8)');vg.addColorStop(1,'transparent');g.fillStyle=vg;g.fillRect(0,0,W,470);
 text('THE LAST LEDGER',72,100,25,'#d7bd8c','Arial');text(String(index+1).padStart(2,'0')+'   /   '+scene.title.toUpperCase(),72,174,47,'#f0e7d9','Georgia');line(72,208,286,208,'#c49c5d',3);
 let spoken=activeLine(abs);
 if(index===0){
   // desk foreground
   if(t<15.8){person('richard_hayes',724,1470,840,t>9?'grave':'neutral',spoken?.speaker_id==='richard_hayes',t,t>9&&t<15.8?'clutch':'stand');ledger(535,1327,.78);}
   else {g.save();g.translate(900,1320);g.rotate(-Math.PI/2);person('richard_hayes',0,0,790,'shocked',false,t,'fall');g.restore();ledger(540,1360,.62);keyProp(545,1300,.72,.1)}
   if(t>8.5&&t<14){let fall=(t-8.5)/5.5;keyProp(535+Math.sin(fall*3)*22,850+fall*440,1.1,fall*2)}
   // Repaint the desk foreground from the original study illustration over the seated figure.
   if(t<15.8){g.drawImage(studyArt,113,106+1203*.64,672,1203*.36,0,1228,W,692);ledger(535,1327,.78);}
 } else if(index===1){
   // Richard in bed; Daniel and Victoria frame him; Ethan enters from the door
   person('daniel_hayes',180,1280,620,'grave',spoken?.speaker_id==='daniel_hayes',t,'stand');person('victoria_hayes',890,1280,635,'grave',spoken?.speaker_id==='victoria_hayes',t,'stand');
   let x=t<3?1140:755-(Math.min(1,(t-3)/2)*65);person('ethan_hayes',x,1325,665,'alarmed',spoken?.speaker_id==='ethan_hayes',t,'stand');
   hospitalPatient(500,1088,t);
 } else if(index===2){
   person('ethan_hayes',275,1430,900,'angry',spoken?.speaker_id==='ethan_hayes',t,'stand');person('daniel_hayes',620,1430,850,'defensive',spoken?.speaker_id==='daniel_hayes',t,'stand');person('victoria_hayes',855,1430,850,'grave',spoken?.speaker_id==='victoria_hayes',t,'stand');
   rr(300,1453,520,24,12,'#513e31','#a78661',3);rr(350,1477,23,155,8,'#46342b');rr(747,1477,23,155,8,'#46342b');
   if(t<12)keyProp(840,1450,.72,Math.sin(t*2)*.06);else keyProp(455,1450,.76,Math.sin(t*2)*.06);
 } else {
   if(t<4)person('ethan_hayes',930-(Math.min(1,t/4)*385),1440,900,'neutral',false,t,'stand');
   else person('ethan_hayes',550,1420,890,t>14?'shocked':'neutral',spoken?.speaker_id==='ethan_hayes',t,'stand');
   // reveal drawer, key and evidence in timed beats
   rr(190,1120,700,105,13,'#493529','#ad8d62',4);rr(215,1151,650,52,8,'#171918','#7f694c',3);
   if(t>6){let open=Math.min(1,(t-6)/2);g.save();g.translate(540,1165+open*60);rr(-340,0,680,150,10,'#71523b','#c4a878',4);keyProp(-205,58,.58);g.restore()}
   if(t>9)paperReveal(t);
 }
 // subtle camera drift and film grain specks
 let caption=spoken;
 if(caption){
   rr(56,1635,968,190,18,'rgba(8,13,17,.82)','rgba(208,178,121,.65)',2);
   text(names[caption.speaker_id].toUpperCase(),88,1684,22,'#d9bb7a','Arial');
   let words=caption.text.split(' '),rows=[],row='';for(const word of words){if((row+' '+word).trim().length>41){rows.push(row);row=word}else row=(row+' '+word).trim()}if(row)rows.push(row);
   rows.slice(0,3).forEach((r,i)=>text(r,88,1732+i*43,30,'#f4eee5','Georgia'));
 }
 // scene transition fade
 let alpha=Math.min(1,t/.55,(scene.duration_seconds-t)/.55);if(alpha<1){g.fillStyle='rgba(3,7,11,'+Math.max(0,1-alpha)+')';g.fillRect(0,0,W,H)}
 if(index===3&&t>17){g.fillStyle='rgba(3,5,8,'+Math.min(.94,(t-17)/1.6)+')';g.fillRect(0,0,W,H);if(t>18){text('THE LAST LEDGER',W/2,850,52,'#d7bd8c','Georgia','center');line(330,895,750,895,'#a17c45',3);text('EPISODE 2  •  COMING SOON',W/2,952,26,'#eee5d7','Arial','center')}}
}
function tick(now){if(!start)start=now;const t=Math.min(DURATION,(now-start)/1000);g.save();g.scale(S,S);drawScene(t);g.restore();if(t>=DURATION){rec.stop();return}requestAnimationFrame(tick)}
window.begin=()=>{const stream=c.captureStream(FPS);rec=new MediaRecorder(stream,{mimeType:'video/webm;codecs=vp9',videoBitsPerSecond:9000000});rec.ondataavailable=e=>{if(e.data.size)parts.push(e.data)};rec.onstop=async()=>{const blob=new Blob(parts,{type:'video/webm'});const ab=await blob.arrayBuffer();window.renderBytes=Array.from(new Uint8Array(ab));window.renderDone=true};rec.start(1000);requestAnimationFrame(tick)};
</script></body></html>`;

function synthScore(file) {
  const rate=48000, samples=duration*rate, data=Buffer.alloc(samples*4);
  const chords=[[110,130.81,164.81],[98,123.47,146.83],[82.41,110,138.59],[92.5,116.54,146.83]];
  for(let i=0;i<samples;i++){
    const t=i/rate, chord=chords[Math.floor(t/19.5)%chords.length];
    let s=0;
    for(let n=0;n<chord.length;n++)s+=Math.sin(2*Math.PI*chord[n]*t+n*.3)*(.019/(n+1));
    s+=Math.sin(2*Math.PI*55*t)*.022;
    const beat= t<19 ? Math.exp(-(((t%1.1)-.02)**2)/.008)*.11 : t<38 ? Math.sin(2*Math.PI*1.0*t)*.006 : t<58 ? Math.exp(-(((t%1.05)-.02)**2)/.01)*.065 : Math.sin(2*Math.PI*1.7*t)*.007;
    s+=beat;
    if(t>9&&t<10.4)s+=Math.sin(2*Math.PI*(700-490*(t-9))*t)*.025*Math.max(0,1-(t-9)/1.4);
    const fade=Math.min(1,t/1.2,(duration-t)/2);s*=Math.max(0,fade);
    const v=Math.max(-1,Math.min(1,s));const sample=Math.round(v*32767);
    data.writeInt16LE(sample,i*4);data.writeInt16LE(sample,i*4+2);
  }
  const header=Buffer.alloc(44);header.write('RIFF',0);header.writeUInt32LE(36+data.length,4);header.write('WAVE',8);header.write('fmt ',12);header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);header.writeUInt32LE(rate,24);header.writeUInt32LE(rate*4,28);header.writeUInt16LE(4,32);header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(data.length,40);fs.writeFileSync(file,Buffer.concat([header,data]));
}

async function main(){
  const browserExe=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Google/Chrome/Application/chrome.exe'].find(fs.existsSync);
  if (!browserExe) throw new Error('Microsoft Edge or Google Chrome must be installed.');
  const browser=await chromium.launch({headless:true,executablePath:browserExe,args:['--autoplay-policy=no-user-gesture-required']});
  const page=await browser.newPage({viewport:{width:w,height:h},deviceScaleFactor:1});
  await page.setContent(pageHtml,{waitUntil:'load'});await page.evaluate(async()=>{await studyArt.decode();window.begin()});
  await page.waitForFunction(()=>window.renderDone===true,null,{timeout:110000});
  const bytes=await page.evaluate(()=>Uint8Array.from(window.renderBytes));await browser.close();
  const silent=path.join(temp,'episode.webm');fs.writeFileSync(silent,Buffer.from(bytes));
  const tts=path.join(repo,'episodes/ep01/production/generate_dialogue.ps1');
  const synth=spawnSync('powershell.exe',['-NoProfile','-ExecutionPolicy','Bypass','-File',tts,'-EpisodePath',episodePath,'-OutputDirectory',temp],{encoding:'utf8',timeout:90000});
  if(synth.status!==0)throw new Error(`Speech synthesis failed: ${synth.stderr||synth.stdout}`);
  synthScore(path.join(temp,'score.wav'));
  const args=['-y','-hide_banner','-loglevel','error','-i',silent,'-i',path.join(temp,'score.wav')];
  const filters=['[1:a]volume=0.8[score]'];
  dialogue.forEach((line,i)=>{const wav=path.join(temp,`line-${String(i+1).padStart(2,'0')}.wav`);args.push('-i',wav);const delay=Math.round(line.at*1000);filters.push(`[${i+2}:a]aresample=48000,adelay=${delay}|${delay},volume=1.3[v${i}]`)});
  filters.push(`[score]${dialogue.map((_,i)=>`[v${i}]`).join('')}amix=inputs=${dialogue.length+1}:duration=longest:normalize=0,alimiter=limit=0.95[a]`);
  args.push('-filter_complex',filters.join(';'),'-map','0:v:0','-map','[a]','-t',String(duration),'-r',String(fps),'-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',output);
  const render=spawnSync(ffmpeg,args,{encoding:'utf8',timeout:240000});if(render.status!==0)throw new Error(`FFmpeg render failed: ${render.stderr}`);
  const probe=spawnSync(ffprobe,['-v','error','-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration,size','-of','json',output],{encoding:'utf8'});
  if(probe.status!==0)throw new Error(probe.stderr);const info=JSON.parse(probe.stdout);const video=info.streams.find(s=>s.codec_type==='video'),audio=info.streams.find(s=>s.codec_type==='audio');
  if(video.width!==w||video.height!==h||video.r_frame_rate!==`${fps}/1`||!audio||Math.abs(Number(info.format.duration)-duration)>.2)throw new Error(`Rendered file failed format checks: ${probe.stdout}`);
  console.log(JSON.stringify({output,duration_seconds:Number(info.format.duration),size_bytes:Number(info.format.size),video,audio,dialogue_lines:dialogue.length},null,2));
  fs.rmSync(temp,{recursive:true,force:true});
}
main().catch(e=>{console.error(e.stack||e);process.exitCode=1});
