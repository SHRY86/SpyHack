// Mel-spaced display. At close zoom recompute a 2048-point Hann FFT from the original PCM.
export const mel = f => Math.log1p(f/700)/Math.log1p(8000/700);
export const hz = fraction => 700*Math.expm1(fraction*Math.log1p(8000/700));

const n = 2048;
const reverse = Uint16Array.from({length:n},(_,i)=>parseInt(i.toString(2).padStart(11,"0").split("").reverse().join(""),2));
const cos = Float64Array.from(reverse,(_,i)=>Math.cos(-2*Math.PI*i/n));
const sin = Float64Array.from(reverse,(_,i)=>Math.sin(-2*Math.PI*i/n));
function fft(pcm, centre, re, im) {
  im.fill(0);
  for(let i=0;i<n;i++) re[reverse[i]] = (pcm[centre+i-n/2] || 0)*(1-cos[i])/65536;
  for(let half=1;half<n;half*=2) {
    for(let i=0;i<n;i+=2*half) {
      for(let j=i;j<i+half;j++){
        const k=j+half, w=(j-i)*n/(2*half);
        const a=re[k]*cos[w]-im[k]*sin[w], b=re[k]*sin[w]+im[k]*cos[w];
        re[k]=re[j]-a; im[k]=im[j]-b;
        re[j]+=a; im[j]+=b;
      }
    }
  }
}
export function spectrum(pcm,bins,span) {
  const detail=span<=12, count=detail?n/2:256;
  const ranges=Uint16Array.from({length:257},(_,y)=>Math.floor(hz(y/256)*count/8000));
  const re=new Float64Array(n),im=new Float64Array(n),peak=new Uint8Array(count);
  return (a,b,column)=>{
    if(detail){
      fft(pcm,(a+b)>>1,re,im);
      for(let i=0;i<count;i++) peak[i]=Math.max(0,Math.min(255,255+27.5*Math.log10((re[i]**2+im[i]**2)/(n/4)**2+1e-14)));
    }else{
      peak.fill(0);
      for(let j=(a>>8)*256;j<b;j+=256)
        for(let i=0;i<256;i++) peak[i]=Math.max(peak[i],bins[j+i]);
    }
    for(let y=0;y<256;y++){
      let value=peak[ranges[y]];
      for(let i=ranges[y]+1;i<ranges[y+1];i++) value=Math.max(value,peak[i]);
      column(y,value);
    }
  };
}
