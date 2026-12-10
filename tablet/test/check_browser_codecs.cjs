// Fail clearly if the CI browser cannot exercise the real MP4 acceptance path.
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  const page=await browser.newPage();
  const codecs=await page.evaluate(()=>({
   h264:document.createElement('video').canPlayType('video/mp4; codecs="avc1.42E01E"'),
   aac:document.createElement('audio').canPlayType('audio/mp4; codecs="mp4a.40.2"')
  }));
  console.log(await browser.version(),codecs);
  if(!codecs.h264||!codecs.aac)throw Error('Acceptance requires actual H.264/AAC playback; use Chrome with these decoders.');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
