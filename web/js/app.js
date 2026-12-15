import {AudioPlayer} from "./audio-player.js";
import {TTSocket} from "./websocket.js";
const $=id=>document.getElementById(id), text=$("text"), voice=$("voice"), speed=$("speed");
const player=new AudioPlayer();let socket=null,composing=false,lastSent=0,sampleRate=24000,segments=0,elapsed=0;
player.onState=playing=>$("visualizer").classList.toggle("playing",playing);
function state(value,connected=false){$("state").textContent=value;$("dot").classList.toggle("on",connected);}
function update(){ $("connect").disabled=!!socket;$("flush").disabled=!socket;$("finish").disabled=!socket; }
function sendDelta(){if(!socket||composing)return;const delta=text.value.slice(lastSent);if(delta){socket.send({type:"text",text:delta});lastSent=text.value.length;}}
function connect(){
 if(socket)return;segments=0;elapsed=0;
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
window.addEventListener("beforeunload",()=>socket?.close());update();
