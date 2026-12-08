const fs=require('fs'); const {readPsd}=require('ag-psd');
const {initializeCanvas}=require('ag-psd'); initializeCanvas((w,h)=>({width:w,height:h,getContext:()=>({createImageData:(w,h)=>({width:w,height:h,data:new Uint8ClampedArray(w*h*4)}),putImageData(){},drawImage(){}})}));
for (const f of process.argv.slice(2)){
  try{
    const psd=readPsd(fs.readFileSync(f),{useImageData:true,skipThumbnail:true});
    const out=[];
    const walk=(ch,d)=>{for(const l of (ch||[]).slice().reverse()){out.push('  '.repeat(d)+(l.children?'[G] ':'')+l.name+(l.hidden?' (hidden)':'')+(l.protected&&Object.values(l.protected).some(x=>x)?' (locked:'+Object.keys(l.protected).filter(k=>l.protected[k]).join('+')+')':'')+(l.children?'':` ${l.right-l.left}x${l.bottom-l.top}@${l.left},${l.top}`)); if(l.children) walk(l.children,d+1);}};
    walk(psd.children,1);
    console.log(`${f}: OK ${psd.width}x${psd.height} composite=${psd.imageData?psd.imageData.width+'x'+psd.imageData.height:'none'}`); console.log(out.join('\n'));
  }catch(e){console.log(`${f}: FAIL ${e.message}`)}
}
