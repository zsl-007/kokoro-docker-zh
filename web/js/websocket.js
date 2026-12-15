export class TTSocket {
  constructor(onEvent,onAudio,onState){this.onEvent=onEvent;this.onAudio=onAudio;this.onState=onState;this.ws=null;}
  connect(){const scheme=location.protocol==="https:"?"wss":"ws";this.ws=new WebSocket(`${scheme}://${location.host}/ws`);this.ws.binaryType="arraybuffer";this.ws.onopen=()=>this.onState("connected");this.ws.onclose=()=>this.onState("disconnected");this.ws.onerror=()=>this.onEvent({type:"error",message:"WebSocket 连接错误"});this.ws.onmessage=e=>{if(typeof e.data!=="string"){this.onAudio(e.data);return;}try{this.onEvent(JSON.parse(e.data));}catch{this.onEvent({type:"error",message:"服务端消息格式错误"});}};}
  send(value){if(this.ws?.readyState===WebSocket.OPEN)this.ws.send(JSON.stringify(value));}
  close(){this.ws?.close();this.ws=null;}
}
