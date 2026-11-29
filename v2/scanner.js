import {normalizeJan,isValidJan} from '../js/jan.js';
export function scanCode(raw){const code=normalizeJan(raw);return isValidJan(code)?code:null;}
export function createScanGate(clock=Date.now){let last='',at=0;return {accept(raw,busy=false){const code=scanCode(raw);if(!code||busy)return null;const now=clock();if(code===last&&now-at<1500)return null;last=code;at=now;return code;},reset(){last='';at=0;}};}
export function decodeFrame(video,canvas,reader,z){
 if(video.readyState<2||!video.videoWidth||!video.videoHeight)return null;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 for(const [fraction,scale] of [[0.65,1],[1,1],[0.65,1.5]]){
  const w=Math.round(video.videoWidth*fraction),h=Math.round(video.videoHeight*fraction);
  canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
  ctx.drawImage(video,(video.videoWidth-w)/2,(video.videoHeight-h)/2,w,h,0,0,canvas.width,canvas.height);
  for(const angle of [0,90]){
   let target=canvas;
   if(angle){target=document.createElement('canvas');target.width=canvas.height;target.height=canvas.width;const t=target.getContext('2d');t.translate(target.width,0);t.rotate(Math.PI/2);t.drawImage(canvas,0,0);}
   try{const source=new z.HTMLCanvasElementLuminanceSource(target);const bitmap=new z.BinaryBitmap(new z.HybridBinarizer(source));return reader.decodeWithState(bitmap).getText();}catch(e){if(!(e instanceof z.NotFoundException||e instanceof z.ChecksumException||e instanceof z.FormatException))throw e;}
  }
 }
 return null;
}
