const { chromium, devices } = require('playwright');
const { spawn } = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const lang=process.argv[2]||'ru';
const loc=(ru,en)=>lang==='en'?en:ru;
const directory = fs.mkdtempSync(path.join(os.tmpdir(),'faradesk-fixture-'));
const ready = path.join(directory,'ready.json');
const sleep = n=>new Promise(r=>setTimeout(r,n));
const runner=spawn(process.env.PYTHON || 'python3',['-m','tests.fixture_server'],{
  cwd:path.join(__dirname,'..'),stdio:['ignore','pipe','inherit'],env:{...process.env,PYTHONIOENCODING:'utf-8',FARADESK_TEST_READY_FILE:ready,FARADESK_TEST_LANG:lang},
});
runner.stdout.resume();
let startupError;
runner.on('error',error=>startupError=error);
const eventLog=async page=>page.evaluate(async()=> (await (await fetch('/api/status')).json()).events||[]);
async function expectEvent(page,match) {
  for(let i=0;i<30;i++){
    if((await eventLog(page)).some(match))return;
    await sleep(70);
  }
  assert.fail('Expected test fixture event not received: '+match.toString());
}
async function run(){
  let connection;
  for(let i=0;i<600;i++){
    if(startupError)throw startupError;
    if(runner.exitCode!==null)throw new Error('Fixture exited with '+runner.exitCode);
    if(fs.existsSync(ready)){ connection=JSON.parse(fs.readFileSync(ready,'utf8')); break; }
    await sleep(100);
  }
  assert.ok(connection,'Fixture did not publish readiness within 60 seconds');
  const {url,code}=connection;
  const browser=await chromium.launch({
    ...(process.env.CHROMIUM ? {executablePath:process.env.CHROMIUM} : {}),
    args:process.env.BROWSER_NO_SANDBOX?['--no-sandbox']:[],
  });
  try{
    async function signIn(page){
      await page.goto(url);
      assert.equal(await page.locator('html').getAttribute('lang'),lang);
      assert.match(await page.locator('#instance code').textContent(),/^[A-F0-9]{8}$/);
      assert.match(await page.title(),/1\.0\.4/);
      if(lang==='en') assert.doesNotMatch(await page.locator('body').innerText(),/[А-Яа-яЁё]/);
      await page.locator('#password').fill('bad-code');
      await page.getByRole('button',{name:loc('Войти','Sign in')}).click();
      await page.getByText(loc('Неверный формат. Скопируй полный код из терминала (40 букв/цифр).','Invalid code format. Copy the full pairing code from the terminal (40 letters/digits).')).waitFor();
      await page.waitForTimeout(120);
      assert.equal((await page.request.get(url+'/api/frame')).status(),401);
      await page.locator('#password').fill(code.toLowerCase().match(/.{1,5}/g).join('-'));
      await page.getByRole('button',{name:loc('Войти','Sign in')}).click();
      await page.locator('#start').waitFor();
      const host=await page.evaluate(async()=> (await (await fetch('/api/status')).json()).platform);
      const note=await page.locator('#subtitle').textContent();
      const expected=({windows:'Windows',macos:'macOS',hyprland:'Hyprland',linux:'GNOME'})[host];
      assert.ok(expected && note.includes(expected), 'Platform-specific consent message: '+note);
      if(host==='windows'||host==='macos')assert.ok(!note.includes('GNOME'));
      await page.locator('#start').click();
      await page.locator('#frame').waitFor();
    }
    async function checkLayout(page,label) {
      const m=await page.evaluate(async()=>{
        const frame=document.querySelector('#frame'), bar=document.querySelector('#toolbar');
        for(let i=0;i<60&&!frame.naturalWidth;i++)await new Promise(r=>requestAnimationFrame(r));
        const r=frame.getBoundingClientRect(), b=bar.getBoundingClientRect();
        const scale=Math.min(r.width/frame.naturalWidth,r.height/frame.naturalHeight);
        return {width:innerWidth,height:innerHeight,x:r.x,y:r.y,frameWidth:r.width,frameHeight:r.height,barHeight:b.height,barBottom:b.bottom,
          renderedWidth:frame.naturalWidth*scale,renderedHeight:frame.naturalHeight*scale,
          scrollWidth:document.documentElement.scrollWidth,scrollHeight:document.documentElement.scrollHeight,
          fit:getComputedStyle(frame).objectFit};
      });
      console.log(label,JSON.stringify(m));
      assert.ok(m.frameWidth>=m.width-2 && m.y<2);
      assert.ok(Math.abs(m.barBottom-m.height)<2);
      assert.ok(m.scrollWidth<=m.width && m.scrollHeight<=m.height);
      assert.equal(m.fit,'contain');
      assert.ok(m.renderedWidth>0 && m.renderedHeight>0);
      assert.ok(m.frameHeight>=m.height*(m.width>500?.86:.70));
      return m;
    }
    const desktop=await browser.newPage({viewport:{width:1280,height:850}});
    desktop.on('pageerror',err=>console.error(err.message));
    await signIn(desktop);
    await checkLayout(desktop,'wide desktop 1280x850');
    await desktop.setViewportSize({width:813,height:842});
    await desktop.waitForTimeout(100);
    const narrow=await checkLayout(desktop,'IAB 813x842');
    assert.ok(narrow.renderedWidth>=810);
    assert.ok(narrow.renderedHeight>450);
    await desktop.locator('#info-open').click();
    await desktop.getByRole('heading',{name:loc('Инфо · гайд для агента','Info · agent guide')}).waitFor();
    if(lang==='en') assert.doesNotMatch(await desktop.locator('#info').innerText(),/[А-Яа-яЁё]/);
    assert.match(await desktop.locator('#info').innerText(),new RegExp(loc('1145 мс','1145 ms')));
    const overlay=await desktop.locator('#frame').boundingBox();
    assert.equal(overlay.height,narrow.frameHeight);
    await desktop.locator('#info-close').click();
    await desktop.setViewportSize({width:1280,height:850});
    await desktop.waitForTimeout(100);
    const frame=desktop.locator('#frame');
    const box=await frame.boundingBox();
    await desktop.mouse.click(box.x+box.width/2,box.y+box.height/2);
    await expectEvent(desktop,e=>e[0]==='move'&&Math.abs(e[1]-.5)<.05&&Math.abs(e[2]-.5)<.05);
    await expectEvent(desktop,e=>String(e)==='button,272,0');
    await desktop.mouse.wheel(0,120);
    await expectEvent(desktop,e=>e[0]==='wheel'&&e[1]===0&&e[2]>0);
    await desktop.keyboard.press('KeyA');
    await expectEvent(desktop,e=>String(e)==='key,30,1');
    await desktop.locator('#options').click();
    await desktop.locator('#from').press('F2');
    await desktop.locator('#to').fill('Ctrl+S');
    await desktop.locator('#bind').getByRole('button',{name:loc('Сохранить','Save')}).click();
    assert.match(await desktop.locator('#bindings').innerText(),/F2 → Ctrl\+S/);
    await desktop.locator('#drag-speed').selectOption('slow');
    await desktop.locator('#close-options').click();
    await desktop.locator('#frame').click();
    await desktop.keyboard.press('F2');
    await expectEvent(desktop,e=>String(e)==='key,29,1');
    await expectEvent(desktop,e=>String(e)==='key,31,1');
    await expectEvent(desktop,e=>String(e)==='key,29,0');
    const ctrl = desktop.getByRole('button',{name:'Ctrl',exact:true});
    await ctrl.click();
    assert.equal(await ctrl.getAttribute('aria-pressed'),'true');
    await desktop.waitForTimeout(260);
    await desktop.mouse.click(box.x+box.width*.42,box.y+box.height*.52);
    await desktop.waitForTimeout(260);
    await desktop.mouse.click(box.x+box.width*.57,box.y+box.height*.57);
    await ctrl.click();
    assert.equal(await ctrl.getAttribute('aria-pressed'),'false');
    await desktop.waitForFunction(async()=>{
      const reply=await (await fetch('/api/status')).json();
      return String(reply.events?.at(-1))==='key,29,0';
    });
    const selected = (await eventLog(desktop)).filter(e=>e[0]!=='move').slice(-6);
    assert.deepEqual(selected, [['key',29,1],['button',272,1],['button',272,0],['button',272,1],['button',272,0],['key',29,0]]);
    const button = desktop.locator('#quick-drag');
    const point = desktop.locator('#drag-point');
    const center = [box.x+box.width*.4,box.y+box.height*.45];
    const end = [box.x+box.width*.65,box.y+box.height*.65];
    await button.click();
    await desktop.mouse.click(...center);
    await point.waitFor();
    const before = await eventLog(desktop);
    await desktop.keyboard.press('Escape');
    await point.waitFor({state:'hidden'});
    assert.deepEqual(await eventLog(desktop), before);
    await button.click();
    await desktop.mouse.click(...center);
    await point.waitFor();
    assert.deepEqual(await eventLog(desktop), before);
    const wire=desktop.waitForRequest(r=>r.url().endsWith('/api/input') && r.postDataJSON()?.events?.[0]?.[0]==='drag');
    await desktop.mouse.click(...end);
    assert.equal((await wire).postDataJSON().events[0][5],'slow');
    await desktop.getByText(loc('Перенос отправлен.','Drag sent.')).waitFor();
    const tail=(await eventLog(desktop)).slice(-6);
    assert.deepEqual(tail.map(e=>e[0]), ['move','button','move','move','move','button']);
    assert.deepEqual(tail[1],['button',272,1]);
    assert.deepEqual(tail[5],['button',272,0]);
    assert.ok(tail[0][1] < tail[4][1] && tail[0][2] < tail[4][2]);
    await desktop.locator('#full').click();
    await desktop.waitForFunction(()=>!!document.fullscreenElement||document.body.classList.contains('immersive'));
    await desktop.locator('#stop').click();
    await frame.waitFor({state:'hidden'});
    assert.equal((await desktop.request.get(url+'/api/frame')).status(),204);
    await desktop.close();
    console.log('Chromium desktop: viewport fit, Info guide, pairing, frame, mouse, wheel, key, custom Ctrl+S, multi-select Ctrl, two-click drag with cancellation, fullscreen, stop');

    const mobile=await browser.newPage(devices['iPhone 13']);
    await signIn(mobile);
    await checkLayout(mobile,'iPhone emulation');
    assert.ok(await mobile.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    const mb=await mobile.locator('#frame').boundingBox();
    await mobile.touchscreen.tap(mb.x+mb.width/2,mb.y+mb.height/2);
    await expectEvent(mobile,e=>String(e)==='button,272,1');
    await mobile.locator('#secondary').tap();
    await mobile.touchscreen.tap(mb.x+mb.width/2,mb.y+mb.height/2);
    await expectEvent(mobile,e=>String(e)==='button,273,1');
    await mobile.locator('#language').selectOption('ru');
    await mobile.locator('#text').fill('Я');
    await mobile.locator('#typing').getByRole('button').tap();
    await expectEvent(mobile,e=>String(e)==='key,44,0');
    assert.deepEqual((await eventLog(mobile)).slice(-4),[['key',42,1],['key',44,1],['key',44,0],['key',42,0]]);
    await mobile.locator('#text').fill('latin');
    await mobile.locator('#typing').getByRole('button').tap();
    await mobile.getByText(loc('В тексте есть символы другой раскладки.','The text contains characters from a different keyboard layout.'),{exact:false}).waitFor();
    assert.equal(await mobile.locator('#text').inputValue(),'latin');
    await mobile.locator('#switch-lang').tap();
    await expectEvent(mobile,e=>String(e)===('key,'+(process.platform==='darwin'?29:125)+',0'));
    assert.equal(await mobile.locator('#language').inputValue(),'en');
    await mobile.locator('#keyboard-toggle').tap();
    await mobile.locator('#virtual-keys').getByRole('button',{name:'q',exact:true}).tap();
    await expectEvent(mobile,e=>String(e)==='key,16,0');
    await mobile.locator('#logout').tap();
    await mobile.locator('#pair').waitFor();
    assert.equal((await mobile.request.get(url+'/api/frame')).status(),401);
    console.log('Chromium mobile emulation: responsive layout, touchscreen tap, right click, Cyrillic physical keycodes, mismatched layout, switch, virtual keys, logout');
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>{runner.kill('SIGTERM');fs.rmSync(directory,{recursive:true,force:true});});
