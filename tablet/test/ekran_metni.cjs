// M9 (İ2): ekranda görünmemesi gereken kalıplar. Hem masa hem telefon taramasında aynı kural.
// Özel isimler (YouTube, Gemini, Suno …) ve yerleşik kısaltmalar (API, MP4, RSS …) kalıplara takılmaz.
const RULES=[
 ['ISO saat',/(?<![\w/.-])\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?(?![\w/.-])/g],
 ['iç anahtar',/(?<![\w./@:%-])[a-zçğıöşü]+(?:_[a-zçğıöşü0-9]+)+(?![\w./@-])/g],
 ['model kimliği',/\b(?:gemini|gemma|gpt|claude|lyria|imagen|veo)-[\w.-]*\d[\w.-]*/gi],
 ['ham kimlik',/\b(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9a-f]{16,})\b/g],
 ['iç kod başlık',/(?:^|[\s(“"])(?:S\d{1,2}|GEL-\d{3}|ADR-\d{3}|K\d{1,2}|D\d{1,2}|M\d{1,2})(?:-[a-zA-Z0-9]+)?\s*[·:]\s/g],
 ['iç kod',/\b(?:KURGU|HAFIZA|GEL|ADR|VERSIYON)-\d+/g],  // Tur 3 (G11): başlıkta olmasa da
 ['yüzde yazımı',/%\s?[+−-]\s?\d/g],  // "%-9,63" değil "−%9,63"
 ['ham JSON',/[{[]\s*"[^"\n]{1,40}"\s*:/g],
 ['istem etiketi',/\[(?:kural|kurallar|kararlar|dersler|eksik|çelişkiler|gündem|hafıza|ajanlar)(?:\s*[,;][^\]]*)?\]/g],  // M27
 ['İngilizce durum',/\b(?:pending|running|queued|failed|approved|rejected|completed|cancel(?:l)?ed|draft|deadline|daily_summary|undefined|null|NaN|true|false|ready|paused|uncertain|succeeded|error)\b/g],
];
function scan(text){
 const out=[];
 for(const line of String(text||'').split('\n')){
  for(const [kind,rule] of RULES){rule.lastIndex=0;let m;while((m=rule.exec(line))){out.push({kind,match:m[0].trim(),line:line.trim().slice(0,160)});}}
 }
 return out;
}
module.exports={scan,RULES};
// M9-b: zengin fikstürlü mevcut tarayıcı testleri akışlarının sonunda ekranı bununla tarar.
// Katlanır bölümler açılır; bulgu varsa düşer (M9_RAPOR=1: yazdırır, düşmez).
async function assertCleanScreen(page,where){
 for(let i=0;i<4;i++){const n=await page.evaluate(()=>{const c=[...document.querySelectorAll('details:not([open])')];c.forEach(d=>d.open=true);return c.length;});if(!n)break;await page.waitForTimeout(300);}
 const found=scan(await page.evaluate(()=>document.body.innerText)).map(f=>`[${where}] ${f.kind}: ${f.match} ⟨${f.line}⟩`);
 const unique=[...new Set(found)];
 if(process.env.M9_RAPOR==='1'){for(const f of unique)console.log(f);return;}
 if(unique.length)throw new Error('Ekranda iç metin (M9):\n'+unique.join('\n'));
}
module.exports.assertCleanScreen=assertCleanScreen;
