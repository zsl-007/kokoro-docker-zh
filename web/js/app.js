import {AudioPlayer} from "./audio-player.js";
import {TTSocket} from "./websocket.js";
const $=id=>document.getElementById(id), text=$("text"), voice=$("voice"), speed=$("speed");
const player=new AudioPlayer();let socket=null,composing=false,lastSent=0,sampleRate=24000,segments=0,elapsed=0,voicesReady=false;
player.onState=playing=>$("visualizer").classList.toggle("playing",playing);
function state(value,connected=false){$("state").textContent=value;$("dot").classList.toggle("on",connected);}
function update(){$("connect").disabled=!!socket||!voicesReady;$("flush").disabled=!socket;$("finish").disabled=!socket;}
async function loadVoices(){
 try{
  const response=await fetch("/v1/voices");
  if(!response.ok)throw new Error(`音色列表加载失败：HTTP ${response.status}`);
  const result=await response.json(), voices=result.data||[];
  voice.replaceChildren();
  const groups=[
   {label:"中文音色",items:voices.filter(item=>item.language==="zh")},
   {label:"英文音色",items:voices.filter(item=>item.language==="en")},
   {label:"其他音色",items:voices.filter(item=>!["zh","en"].includes(item.language))}
  ];
  for(const group of groups){
   if(!group.items.length)continue;
   const optgroup=document.createElement("optgroup");optgroup.label=group.label;
   for(const item of group.items){
    const option=document.createElement("option");option.value=item.id;
    option.textContent=`${item.name}（${item.id}）`;optgroup.append(option);
   }
   voice.append(optgroup);
  }
  if(!voices.length)throw new Error("服务器 models/voices 目录中没有找到 .pt 音色文件");
  voice.value=voices.some(item=>item.id===result.default)?result.default:voices[0].id;
  voicesReady=true;
  state(`已加载 ${voices.length} 个本地音色`);
 }catch(error){voice.replaceChildren(new Option(error.message,""));state(error.message);}
 update();
}
function sendDelta(){if(!socket||composing)return;const delta=text.value.slice(lastSent);if(delta){socket.send({type:"text",text:delta});lastSent=text.value.length;}}
function connect(){
 if(socket||!voicesReady)return;segments=0;elapsed=0;
 socket=new TTSocket(event=>{
  if(event.type==="status")state(event.state||"已连接",true);
  if(event.type==="audio_start")sampleRate=event.sample_rate||24000;
  if(event.type==="audio_end"){segments++;elapsed+=event.synthesis_seconds||0;$("metrics").textContent=`片段 ${segments} · 推理 ${elapsed.toFixed(2)}s`;}
  if(event.type==="done"){state(event.cancelled?"已取消":"已完成");socket?.close();socket=null;update();}
  if(event.type==="error")state(event.message,false);
 },data=>player.enqueue(data,sampleRate).catch(e=>state(e.message,false)),s=>{
  if(s==="connected"){socket.send({type:"start",voice:voice.value,speed:Number(speed.value)});state("会话已连接",true);}
  else if(s==="disconnected"&&socket){socket=null;update();state("连接已断开");}
 });
 socket.connect();update();
}
$("connect").addEventListener("click",connect);
$("flush").addEventListener("click",()=>{sendDelta();socket?.send({type:"flush"});});
$("finish").addEventListener("click",()=>{sendDelta();socket?.send({type:"finish"});});
$("clear").addEventListener("click",()=>{text.value="";lastSent=0;});
text.addEventListener("compositionstart",()=>composing=true);
text.addEventListener("compositionend",()=>{composing=false;sendDelta();});
text.addEventListener("input",sendDelta);
speed.addEventListener("input",()=>$("speedValue").textContent=`${Number(speed.value).toFixed(1)}×`);
window.addEventListener("beforeunload",()=>socket?.close());
update();loadVoices();
