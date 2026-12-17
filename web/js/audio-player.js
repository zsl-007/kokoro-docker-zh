export class AudioPlayer {
  constructor(){this.context=null;this.nextTime=0;this.onState=()=>{};}
  async ensure(){if(!this.context)this.context=new AudioContext({sampleRate:24000});if(this.context.state==="suspended")await this.context.resume();}
  async enqueue(buffer,sampleRate=24000){
    await this.ensure();const pcm=new Int16Array(buffer);const floats=new Float32Array(pcm.length);
    for(let i=0;i<pcm.length;i++)floats[i]=pcm[i]/32768;
    const audio=this.context.createBuffer(1,floats.length,sampleRate);audio.copyToChannel(floats,0);
    const source=this.context.createBufferSource();source.buffer=audio;source.connect(this.context.destination);
    const at=Math.max(this.context.currentTime+0.025,this.nextTime);source.start(at);this.nextTime=at+audio.duration;
    this.onState(true);source.onended=()=>{if(this.context&&this.context.currentTime>=this.nextTime-0.05)this.onState(false);};
  }
  async close(){if(this.context)await this.context.close();this.context=null;this.nextTime=0;}
}
