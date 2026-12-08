const fs=require('fs');const {readPsd,initializeCanvas}=require('ag-psd');
initializeCanvas((w,h)=>({width:w,height:h,getContext:()=>({createImageData:(w,h)=>({width:w,height:h,data:new Uint8ClampedArray(w*h*4)}),putImageData(){},drawImage(){}})}));
const [f,o]=process.argv.slice(2);const p=readPsd(fs.readFileSync(f),{useImageData:true,skipThumbnail:true});
fs.writeFileSync(o,Buffer.from(p.imageData.data.buffer));
// also dump layer OBJ_003 / '3' pixels
const find=(ch)=>{for(const l of ch||[]){if(l.name==='OBJ_003'||l.name==='3')return l; const r=find(l.children); if(r) return r;}};
const l=find(p.children); fs.writeFileSync(o+'.layer',Buffer.from(l.imageData.data.buffer)); console.log(l.imageData.width,l.imageData.height);
