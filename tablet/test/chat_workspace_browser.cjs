const {waitForPageState}=require('./browser_wait.cjs');
// Regression for the reported agent exception and independent modeless chats.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const readline = require('node:readline');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright');

(async () => {
  const server = spawn('python3', ['-u', '-c', `
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye
fixture=WorkflowOperationsTest()
fixture.setUp()
for room,agent in [('Müzisyen','Müzisyen'),('Kurgu','Video Kurgucusu')]:
 fixture.api('/api/sohbet',{'work':fixture.work,'room':room,'agent':agent,'message':'Önceki sohbet kaydı korunmalı.','mode':'local','include_memory':True,'include_history':False})
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fixture.address,'token':atolye.TOKEN,'work':fixture.work}),flush=True)
 signal.pause()
finally:fixture.doCleanups()
`], {cwd:path.resolve(__dirname, '..'),stdio:['ignore','pipe','pipe']});
  let browser;
  let stderr = '';
  server.stderr.on('data', chunk => { stderr += chunk; });
  try {
    const info = await new Promise((resolve,reject) => {
      readline.createInterface({input:server.stdout}).once('line',line => resolve(JSON.parse(line)));
      server.once('exit',code => reject(Error(code + ' ' + stderr)));
    });
    browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
    const page = await browser.newPage({viewport:{width:1440,height:1000},hasTouch:true});
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on('pageerror',error => errors.push(error.message));
    await page.route('**/*',route => new URL(route.request().url()).origin === info.url ? route.continue() : route.abort());
    await page.addInitScript(value => sessionStorage.setItem('meczup-code',value),info.token);
    await page.goto(info.url);
    await page.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    const meczup = page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
    await meczup.getByLabel('Meczup’a sohbet mesajı',{exact:true}).fill('Meczup taslağı burada kalmalı.');
    assert.equal(await page.locator('#open-meczup-daily').count(),0);

    // Open the agent through the same graph controls as the user.
    await page.locator('#graph-nodes').getByRole('button',{name:'Müzik Atölyesi',exact:true}).click();
    await page.locator('#graph-agents').getByRole('button',{name:'Müzisyen',exact:true}).click();
    await page.locator('#agent-chat').click();
    const music = page.getByRole('dialog',{name:'Müzisyen sohbeti',exact:true});
    await music.getByText('Önceki sohbet kaydı korunmalı.',{exact:true}).waitFor();
    await music.getByLabel('Mesaj',{exact:true}).fill('Müzisyen için ayrı taslak.');
    await page.evaluate(work => showConversation('Kurgu','Video Kurgucusu',work),info.work);
    const edit = page.getByRole('dialog',{name:'Video Kurgucusu sohbeti',exact:true});
    await edit.getByLabel('Mesaj',{exact:true}).fill('Kurgu için ayrı taslak.');
    await page.locator('#map-title').click();
    assert.equal(await page.locator('.chat-frame').count(),3);
    if (process.env.MECZUP_082_ARTIFACT_DIR) {
      fs.mkdirSync(process.env.MECZUP_082_ARTIFACT_DIR,{recursive:true});
      await page.screenshot({path:path.join(process.env.MECZUP_082_ARTIFACT_DIR,'chat-before-actions.png'),fullPage:true});
    }

    // Opening another tool and changing room keeps each conversation intact.
    await page.locator('#open-works').click();
    await page.locator('#desk-close').click();
    assert.equal(await music.getByLabel('Mesaj',{exact:true}).inputValue(),'Müzisyen için ayrı taslak.');
    assert.equal(await edit.getByLabel('Mesaj',{exact:true}).inputValue(),'Kurgu için ayrı taslak.');
    assert.equal(await meczup.getByLabel('Meczup’a sohbet mesajı',{exact:true}).inputValue(),'Meczup taslağı burada kalmalı.');
    await edit.getByLabel('Video Kurgucusu sohbetini küçült',{exact:true}).click();
    await page.evaluate(work => showConversation('Müzisyen','Müzisyen',work),info.work);
    await music.getByRole('button',{name:'Gönder',exact:true}).click();
    await music.getByText('Müzisyen için ayrı taslak.',{exact:true}).waitFor();
    assert.equal(await edit.locator('.chat-window-body').isVisible(),false);
    // L20: ayrı sekme yok; odadan yeniden açınca aynı pencere ve taslak geri gelir.
    await page.evaluate(work => showConversation('Kurgu','Video Kurgucusu',work),info.work);
    assert.equal(await edit.getByLabel('Mesaj',{exact:true}).inputValue(),'Kurgu için ayrı taslak.');

    // Exact partial text survives focus moving from selection to its action.
    await page.evaluate(work => showConversation('Müzisyen','Müzisyen',work),info.work);
    const source = music.locator('.chat-question').filter({hasText:'Önceki sohbet'});
    await source.evaluate(node => {
      const range = document.createRange();
      range.setStart(node.firstChild,0);
      range.setEnd(node.firstChild,13);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      document.dispatchEvent(new Event('selectionchange'));
    });
    // Mesajdan talimata: seçili metin menüsünde "Parçaya ekle"; parça altınla işaretlenir, şerit "1 parça".
    await page.getByRole('toolbar',{name:'Seçili sohbet metni'}).getByRole('button',{name:'Parçaya ekle',exact:true}).click();
    await music.getByRole('region',{name:'Seçili mesajlar'}).getByText('1 parça',{exact:true}).waitFor();
    assert.equal(await music.locator('mark.chat-part').textContent(),'Önceki sohbet');
    await waitForPageState(page,async work => {
      const result = await api('/api/talimat-parcalari?' + new URLSearchParams({work,conversation:'Müzisyen:Müzisyen:'}));
      return result.parts.length === 1 && result.parts[0].text === 'Önceki sohbet';
    },info.work);
    for (const label of ['Derle','Talimata çevir','Seçimi bırak']) {
      assert.equal(await music.getByRole('region',{name:'Seçili mesajlar'}).getByRole('button',{name:label,exact:true}).count(),1);
    }

    let releaseResponse;
    const responseGate = new Promise(resolve => { releaseResponse = resolve; });
    await page.route('**/api/sohbet', async route => {
      if (route.request().method() !== 'POST') return route.continue();
      await responseGate;
      await route.continue();
    });
    await music.getByLabel('Mesaj',{exact:true}).fill('Bekleyen mesaj doğru sohbete dönmeli.');
    await music.getByRole('button',{name:'Gönder',exact:true}).click();
    await music.getByText('Hafıza okunuyor…',{exact:true}).waitFor();
    await music.getByLabel('Müzisyen sohbetini kapat',{exact:true}).click();
    await page.evaluate(work => showConversation('Müzisyen','Müzisyen',work),info.work);
    await music.getByLabel('Mesaj',{exact:true}).fill('Yanıt beklerken yazılmış yeni taslak.');
    releaseResponse();
    await music.getByText('Bekleyen mesaj doğru sohbete dönmeli.',{exact:true}).waitFor();
    assert.equal(await music.getByLabel('Mesaj',{exact:true}).inputValue(),'Yanıt beklerken yazılmış yeni taslak.');
    await page.unroute('**/api/sohbet');
    await music.getByLabel('Mesaj',{exact:true}).fill('Bunu talimat olarak al.');
    await music.getByRole('button',{name:'Gönder',exact:true}).click();
    // M17 (GEL-026-A3): taslak formu yok; son konuşma doğrudan bu ajana iş olur, cevap aynı sohbete gelir.
    await music.getByText(/Tamam, işi başlattım\. Eser: /).waitFor();
    assert.equal(await page.locator('#brief').count(),0);

    // Reopening an active chat brings the same draft forward.
    await page.evaluate(work => showConversation('Kurgu','Video Kurgucusu',work),info.work);
    assert.equal(await page.locator('.chat-frame').count(),3);
    assert.equal(await edit.getByLabel('Mesaj',{exact:true}).inputValue(),'Kurgu için ayrı taslak.');
    const header = edit.locator(':scope > .window-titlebar');
    const box = await header.boundingBox();
    await page.mouse.move(box.x+box.width/2,box.y+10);
    await page.mouse.down();
    await page.mouse.move(box.x+box.width/2+90,box.y+40);
    await page.mouse.up();
    assert.equal(await edit.evaluate(node => node.classList.contains('window-positioned')),true);
    // L20: Meczup penceresi küçülünce haritanın altında tek satır olur; harita yerinden oynamaz.
    const stage = () => page.locator('#desk-stage').evaluate(node => { const r=node.getBoundingClientRect(); return [r.x,r.y,r.width,r.height].join(); });
    await page.evaluate(() => chatWorkspace.meczupWindow(true));
    const stageOpen = await stage();
    await page.locator('#meczup-close').click();
    assert.equal(await stage(),stageOpen);
    assert.ok(await page.locator('#desk-bottom').evaluate(node => node.offsetHeight) <= 80);
    assert.equal(await meczup.getByLabel('Meczup’a sohbet mesajı',{exact:true}).isVisible(),true);
    await page.evaluate(() => chatWorkspace.meczupWindow(true));
    await edit.getByLabel('Video Kurgucusu sohbetini kapat',{exact:true}).click();
    assert.equal(await page.locator('.chat-frame').count(),2);
    await page.evaluate(work => showConversation('Kurgu','Video Kurgucusu',work),info.work);
    assert.equal(await edit.getByLabel('Mesaj',{exact:true}).inputValue(),'Kurgu için ayrı taslak.');

    if (process.env.MECZUP_082_ARTIFACT_DIR) {
      fs.mkdirSync(process.env.MECZUP_082_ARTIFACT_DIR,{recursive:true});
      await page.screenshot({path:path.join(process.env.MECZUP_082_ARTIFACT_DIR,'multi-chat.png'),fullPage:true});
    }
    await page.setViewportSize({width:390,height:844});
    await page.waitForFunction(() => [...document.querySelectorAll('.chat-frame')].every(node => {
      const r = node.getBoundingClientRect();
      return r.left >= 0 && r.top >= 0 && r.right <= innerWidth+1 && r.width <= innerWidth;
    }));
    assert.deepEqual(errors,[]);
    console.log('PASS: seeded agent history, independent chats and drafts, modeless tools, background response, partial selection, drag/resize, close/reopen and narrow layout.');
  } finally {
    await browser?.close();
    server.kill('SIGTERM');
  }
})().catch(error => { console.error(error); process.exitCode=1; });
