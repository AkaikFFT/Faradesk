import {keys,mods,chord,normalize,textStrokes} from '/keys.js';
const tr=(en,ru)=>document.documentElement.lang==='ru'?ru:en;
const $=id=>document.getElementById(id);
let settings={speed:2,invert:false,tap:true,bindings:{},dragSpeed:"gnome",language:"en"};
try{
  const saved=JSON.parse(localStorage.getItem('fara-desk-settings-v1'));
  if(saved&&typeof saved==='object'){
    settings.speed=[1,2,3,4].includes(saved.speed)?saved.speed:2;
    settings.invert=saved.invert===true;settings.tap=saved.tap!==false;
    if(['gnome','slow','fast'].includes(saved.dragSpeed))settings.dragSpeed=saved.dragSpeed;
    if(['ru','en'].includes(saved.language))settings.language=saved.language;
    for(const [k,v] of Object.entries(saved.bindings||{})){
      if(Object.hasOwn(keys,k)&&typeof v==='string'&&chord(v))settings.bindings[k]=v;
    }
  }
}catch{}
const save=()=>{try{localStorage.setItem('fara-desk-settings-v1',JSON.stringify(settings));}catch{}};
let hostPlatform='unknown';
let authenticated=false,state='off',generation=0,url=null,statusBusy=false;
let queue=[],sending=false,tracked=new Map(),latches=new Set(),pointer=null,pendingMove=null;
let rightClick=false,drag=false,raf=0,localNote='';
let dragPick=null,dragTimer=0,dragBusy=false,frameW=0,frameH=0;
const recent=new Map(), mouseRecent=new Map();
const loopback=['localhost','127.0.0.1'].includes(location.hostname);
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function showNote(text=''){$('feedback').textContent=text;}
async function request(path,data,keepalive=false){
  const init=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),keepalive};
  return fetch('/api/'+path,{cache:'no-store',...init,signal:keepalive?undefined:AbortSignal.timeout(4500)});
}
async function errorText(response){try{return (await response.json()).error||tr("Connection error.","Ошибка подключения.");}catch{return tr("Connection error.","Ошибка подключения.");}}
function paint(data={}){
  const before=state;
  if(['linux','windows','macos','hyprland'].includes(data.platform))hostPlatform=data.platform;
  const consent={linux:tr("Approve screen sharing and control in the GNOME system dialog.","Подтверди экран и управление в системном диалоге GNOME."),windows:tr("Approve the session in the local Windows terminal (Y or N).","Подтверди сеанс в локальном терминале Windows (Y или N)."),macos:tr("Approve the session in the local Terminal (Y or N). macOS capture and input permissions are required.","Подтверди сеанс в локальном Terminal (Y или N). Для захвата и ввода нужны разрешения macOS."),hyprland:tr("Approve screen capture in the Hyprland system dialog and local control.","Подтверди захват экрана в системном диалоге Hyprland и локальное управление.")};
  const permission={linux:tr("Ubuntu GNOME Wayland permission is required.","Нужно разрешение Ubuntu GNOME Wayland."),windows:tr("Owner approval in the Windows terminal is required.","Нужно подтверждение владельца в терминале Windows."),macos:tr("Owner approval and macOS Screen Recording / Accessibility permissions are required.","Нужно подтверждение владельца и разрешения Screen Recording / Accessibility в macOS."),hyprland:tr("Owner approval and Hyprland permissions are required.","Нужно подтверждение владельца и разрешение Hyprland.")};
  const shortcut=hostPlatform==='macos'?tr("Ctrl+Space","Ctrl+Пробел"):hostPlatform==='hyprland'?tr("Super+Space (if configured)","Super+Пробел (если настроено)"):tr("Super/Win+Space","Super/Win+Пробел");
  $('switch-lang').title=shortcut;
  $('language').setAttribute('aria-label',tr("System keyboard layout","Раскладка системы"));
  document.querySelector('[data-chord="MetaLeft"]').textContent=hostPlatform==='macos'?'Cmd':hostPlatform==='windows'?'Win':'Super';
  state=authenticated?data.state||'off':'off';
  $('status').dataset.state=state;
  $('status').textContent=({on:tr("Connected","Подключён"),waiting:tr("Waiting…","Ожидание…"),off:tr("Disconnected","Не подключён")})[state];
  $('pair').hidden=authenticated;$('instance').hidden=authenticated;$('session-controls').hidden=!authenticated;
  $('start').hidden=!authenticated||state!=='off';
  $('subtitle').textContent=!authenticated?tr("Pairing code from terminal.","Код из терминала."):
    state==='waiting'?(consent[hostPlatform]||tr("Approve the connection on the computer.","Подтверди подключение на компьютере.")):
    state==='on'?tr("Connecting…","Подключение…"):
    (permission[hostPlatform]||tr("Owner approval is required.","Необходимо разрешение владельца."));
  $('stop').disabled=state==='off';
  $('quick-drag').disabled=state!=='on';
  if(!authenticated){$('settings').hidden=true;}
  if(state!=='on'){$('extra-keys').hidden=true;$('virtual-keys').hidden=true;}
  $('quick').hidden=state!=='on'; $('full').disabled=state!=='on';
  if(state==='off'&&data.note&&!localNote)showNote(data.note);
  if(before!==state&&state!=='on'){
    ++generation;dragBusy=false;clearInput(false);
    const old=url;url=null;$('frame').removeAttribute('src');if(old)URL.revokeObjectURL(old);
    $('frame').hidden=true;$('empty').hidden=false;
    if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
    document.body.classList.remove('immersive');
  }
  if(before!=='on'&&state==='on'){showNote();frames(++generation,data.fps||12);}
}
async function status(){
  if(statusBusy)return;
  statusBusy=true;
  try{
    const reply=await request('status');
    authenticated=reply.ok;
    paint(reply.ok?await reply.json():{});
  }catch{if(state!=='off'){paint({});showNote(tr("Connection to the computer was lost.","Связь с компьютером пропала."));}}
  finally{statusBusy=false;}
}
async function frames(gen,fps){
  while(gen===generation&&state==='on'){
    const start=performance.now();
    try{
      const response=await request('frame');
      if(response.status===401){authenticated=false;paint(); return;}
      if(response.ok&&response.status===200){
        const blob=await response.blob();
        if(gen!==generation)return;
        if(!blob.size)continue;
        const old=url;
        url=URL.createObjectURL(blob);
        $('frame').src=url;
        if(old)URL.revokeObjectURL(old);
      }
    }catch{}
    await delay(Math.max(8,1000/fps-(performance.now()-start)));
  }
}
$('frame').addEventListener('load',()=>{
  if(state==='on'){frameW=$('frame').naturalWidth;frameH=$('frame').naturalHeight;$('frame').hidden=false;$('empty').hidden=true;}
});
$('pair').addEventListener('submit',async e=>{
  e.preventDefault();showNote();localNote='';
  const submit=$('pair').querySelector('button[type="submit"]');
  if(submit.disabled)return;
  submit.disabled=true;
  try{
    const result=await request('pair',{secret:$('password').value});
    if(!result.ok){showNote(await errorText(result));return;}
    $('password').value='';await status();
  }catch{showNote(tr("Cannot reach the app on the computer.","Нет связи с приложением на компьютере."));}
  finally{submit.disabled=false;}
});
$('start').onclick=async()=>{
  $('start').disabled=true;showNote();localNote='';
  try{
    const reply=await request('start',{});
    if(!reply.ok)showNote(await errorText(reply));
    await status();
  }catch{showNote(tr("Could not start the connection.","Не удалось начать подключение."));}
  finally{$('start').disabled=false;}
};
async function end(path){
  clearInput(false);
  try{
    const result=await request(path,{});
    if(!result.ok)throw new Error(await errorText(result));
    localNote='';showNote();authenticated=path!=='logout';paint();
    await status();
  }catch{localNote=tr("Disconnect was not confirmed. If the connection is lost, the session ends after 10 seconds.","Отключение не подтверждено. Если связи нет, сеанс завершится через 10 секунд.");showNote(localNote);}
}
$('stop').onclick=()=>end('stop');$('logout').onclick=()=>end('logout');
$('full').onclick=async()=>{
  if(document.fullscreenElement){await document.exitFullscreen().catch(()=>{});return;}
  if(document.body.classList.contains('immersive')){document.body.classList.remove('immersive');return;}
  try{await $('viewer').requestFullscreen();}catch{document.body.classList.add('immersive');}
};
$('options').onclick=()=>{clearInput();$('info').hidden=true;$('settings').hidden=!$('settings').hidden;};
$('info-open').onclick=()=>{clearInput();$('settings').hidden=true;$('info').hidden=!$('info').hidden;};
$('info-close').onclick=()=>{$('info').hidden=true;};
new ResizeObserver(()=>{$('viewer').style.setProperty('--bar-height',Math.ceil($('toolbar').getBoundingClientRect().height)+'px');}).observe($('toolbar'));
$('close-options').onclick=()=>{$('settings').hidden=true;};
function refreshOptions(){
  $('speed').value=settings.speed;$('speed-value').value=settings.speed;
  $('invert').checked=settings.invert;$('tap').checked=settings.tap;$('drag-speed').value=settings.dragSpeed;
  $('bindings').replaceChildren(...Object.entries(settings.bindings).map(([k,v])=>{
    const row=document.createElement('li'),label=document.createElement('span'),del=document.createElement('button');
    label.textContent=k+' → '+v;
    del.textContent=tr("Delete","Удалить");del.setAttribute('aria-label',tr("Delete binding ","Удалить назначение ")+k);
    del.onclick=()=>{delete settings.bindings[k];save();refreshOptions();};row.append(label,del);return row;
  }));
}
$('speed').oninput=e=>{settings.speed=Number(e.target.value);save();refreshOptions();};
$('invert').onchange=e=>{settings.invert=e.target.checked;save();};
$('drag-speed').onchange=e=>{settings.dragSpeed=e.target.value;save();};
$('tap').onchange=e=>{settings.tap=e.target.checked;save();};
$('from').onkeydown=e=>{
  if(e.code==='Tab')return;
  e.preventDefault();
  if(Object.hasOwn(keys,e.code))e.target.value=e.code;
};
$('bind').onsubmit=e=>{
  e.preventDefault();
  const from=$('from').value,to=$('to').value.trim();
  if(!Object.hasOwn(keys,from)||!chord(to)){$('bind-note').textContent=tr("Press a source key and enter a shortcut such as Ctrl+S.","Нажми исходную клавишу и введи комбинацию вроде Ctrl+S.");return;}
  settings.bindings[from]=to;save();refreshOptions();e.target.reset();$('bind-note').textContent=tr("Binding saved.","Назначение сохранено.");
};
$('reset').onclick=()=>{
  settings={speed:2,invert:false,tap:true,bindings:{},dragSpeed:"gnome",language:"en"};
  save();refreshOptions();renderLanguage();$('bind-note').textContent=tr("Settings reset.","Настройки сброшены.");
};
function active(){return state==='on'&&!$('frame').hidden&&$('settings').hidden&&$('info').hidden;}
function send(...events){
  if(state!=='on')return;
  if(queue.length>192){clearInput();return;}
  queue.push(...events);flush();
}
async function flush(){
  if(sending)return;
  sending=true;
  try{
    while(queue.length&&state==='on'){
      const count=queue.findIndex(e=>['drag','typing','layout'].includes(e[0]));
      const events=queue.splice(0,count===0?1:count>0?Math.min(count,40):40);
      const dragging=events[0][0]==='drag';
      const typing=events[0][0]==='typing';
      const switching=events[0][0]==='layout';
      if(loopback&&typing)for(const [code] of events[0][1])for(const down of [0,1])recent.set(code+':'+down,performance.now()+1400);
      if(loopback&&switching)for(const code of [125,57])for(const down of [0,1])recent.set(code+':'+down,performance.now()+600);
      if(dragging&&loopback)for(const down of [0,1])mouseRecent.set('272:'+down,performance.now()+800);
      if(loopback)for(const e of events){
        if(e[0]==='key')recent.set(e[1]+':'+e[2],performance.now()+220);
        if(e[0]==='button')mouseRecent.set(e[1]+':'+e[2],performance.now()+220);
      }
      const result=await request('input',{events});
      if(dragging){if(loopback)mouseRecent.set('272:1',performance.now()+150);dragBusy=false;setDragGuide(result.ok?tr("Drag sent.","Перенос отправлен."):tr("Could not complete the drag.","Не удалось выполнить перенос."),false,1300);}
      if(!result.ok){
        if(typing||switching)noteTyping(tr("Input was not confirmed: check the connection.","Ввод не подтверждён: проверь подключение."));
        queue=[];break;
      }
      if(typing&&!queue.some(e=>e[0]==='typing'))noteTyping(tr("Keys sent. Verify the text on the computer.","Клавиши отправлены. Проверь текст на компьютере."));
    }
  }catch{queue=[];dragBusy=false;releaseLocal(); noteTyping(tr("Connection interrupted. Check what was typed.","Связь прервана. Проверь, что напечаталось.")); await status();}
  finally{sending=false;}
}
function releaseLocal(){
  cancelDrag();
  tracked.clear();latches.clear();pointer=null;pendingMove=null;
  rightClick=false;drag=false;
  for(const button of $('quick').querySelectorAll('[data-chord][aria-pressed],#secondary,#drag'))button.setAttribute('aria-pressed','false');
}
function clearInput(remote=true){
  queue=[];releaseLocal();
  if(remote&&state==='on')send(['release']);
}
function closeTab(){
  if(state==='on'||state==='waiting'){request('stop',{},true).catch(()=>{});}
}
window.addEventListener('pagehide',closeTab);
window.addEventListener('blur',()=>clearInput());
document.addEventListener('visibilitychange',()=>{if(document.hidden)clearInput();});
function keyEvent(code,down){return ['key',keys[code],down?1:0];}
function runChord(parts){
  const press=parts.filter(code=>!latches.has(code)&&![...tracked.values()].flat().includes(code));
  send(...press.map(code=>keyEvent(code,true)),...press.slice().reverse().map(code=>keyEvent(code,false)));
}
document.addEventListener('keydown',e=>{
  if(!$('info').hidden&&e.code==='Escape'){e.preventDefault();$('info').hidden=true;return;}
  if(dragPick){
    if(e.code==='Escape'){e.preventDefault();cancelDrag();}
    return;
  }
  if(dragBusy)return;
  if(!active()||e.target.closest?.('input,button,textarea,select')||!Object.hasOwn(keys,e.code))return;
  const stamp=keys[e.code]+':1';
  if(loopback&&recent.get(stamp)>performance.now()){recent.delete(stamp);return;}
  e.preventDefault();
  if(e.repeat||tracked.has(e.code))return;
  const bind=settings.bindings[e.code];
  if(bind){tracked.set(e.code,[]);runChord(chord(bind));}
  else {tracked.set(e.code,[e.code]);send(keyEvent(e.code,true));}
});
document.addEventListener('keyup',e=>{
  const stamp=keys[e.code]+':0';
  if(loopback&&recent.get(stamp)>performance.now()){recent.delete(stamp);return;}
  if(!tracked.has(e.code))return;
  e.preventDefault();const events=tracked.get(e.code);tracked.delete(e.code);
  send(...events.map(code=>keyEvent(code,false)));
});
$('quick').addEventListener('click',e=>{
  const button=e.target.closest('button[data-chord]');
  if(!button||!active())return;
  const code=button.dataset.chord;
  if(mods.has(code)){
    if(latches.has(code)){latches.delete(code);send(keyEvent(code,false));}
    else {latches.add(code);send(keyEvent(code,true));}
    button.setAttribute('aria-pressed',String(latches.has(code)));
  }else runChord([code]);
  button.blur();
});
$('secondary').onclick=()=>{rightClick=!rightClick;$('secondary').setAttribute('aria-pressed',String(rightClick));};
$('drag').onclick=()=>{drag=!drag;$('drag').setAttribute('aria-pressed',String(drag));};
let noteTimer=0;
function noteTyping(text){
  clearTimeout(noteTimer);
  if(text)noteTimer=setTimeout(()=>{$('typing-note').hidden=true;},text.includes(tr('different keyboard layout','другой раскладки'))?12000:4500);
  $('typing-note').textContent=text;
  $('typing-note').hidden=!text;
}
function renderLanguage(){
  $('language').value=settings.language;
  const chars=settings.language==='ru'?'йцукенгшщзхъфывапролджэячсмитьбюё':'qwertyuiopasdfghjklzxcvbnm';
  $('virtual-keys').replaceChildren(...[...chars,' ','⌫'].map(character=>{
    const button=document.createElement('button');button.type='button';
    button.textContent=character===' '?tr("Space","Пробел"):character;
    button.onclick=()=>{
      if(!active()||dragPick||dragBusy)return;
      if(character==='⌫'){runChord(['Backspace']);return;}
      const text=latches.has('ShiftLeft')?character.toUpperCase():character;
      sendText(text);
    };
    return button;
  }));
}
function sendText(value){
  const strokes=textStrokes(value,settings.language);
  if(!strokes){noteTyping(tr("The text contains characters from a different keyboard layout. Select the matching layout on the desktop and here, or send the text in parts.","В тексте есть символы другой раскладки. Выбери соответствующую в системе и на сайте, либо отправь текст частями."));return false;}
  if(strokes.length>120){noteTyping(tr("You can send up to 120 characters at a time.","За раз можно отправить до 120 символов."));return false;}
  // Text always starts with released modifiers, not a lingering Ctrl or Shift.
  releaseLocal();
  for(let i=0;i<strokes.length;i+=24)send(['typing',strokes.slice(i,i+24)]);
  if(strokes.length)noteTyping(tr("Sending keys…","Отправляю клавиши…"));
  return true;
}
$('language').onchange=e=>{settings.language=e.target.value;save();renderLanguage();noteTyping(tr("Make sure the system indicator shows the same keyboard layout.","Убедись, что системный индикатор показывает ту же раскладку."));};
$('switch-lang').onclick=()=>{
  if(!active()||dragPick||dragBusy)return;
  clearInput();
  send(['layout']);
  settings.language=settings.language==='ru'?'en':'ru';
  save();renderLanguage();
  noteTyping(tr("Layout switch sent. Check the system indicator; if the layout differs, select it manually.","Переключение отправлено. Проверь системный индикатор; если раскладка другая, укажи её вручную."));
};
$('extra-toggle').onclick=()=>{
  $('extra-keys').hidden=!$('extra-keys').hidden;
  $('virtual-keys').hidden=true;
  $('keyboard-toggle').setAttribute('aria-pressed','false');
  $('extra-toggle').setAttribute('aria-pressed',String(!$('extra-keys').hidden));
};
$('keyboard-toggle').onclick=()=>{
  $('extra-keys').hidden=true;$('extra-toggle').setAttribute('aria-pressed','false');
  $('virtual-keys').hidden=!$('virtual-keys').hidden;
  $('keyboard-toggle').setAttribute('aria-pressed',String(!$('virtual-keys').hidden));
};
$('typing').onsubmit=e=>{
  e.preventDefault();
  if(!active()||dragPick||dragBusy)return;
  if($('text').value && sendText($('text').value)){$('text').value='';$('text').blur();}
};
const frame=$('frame'), mouse=[272,274,273];
function setDragGuide(message,canCancel,hideAfter=0){
  clearTimeout(dragTimer);
  $('drag-message').textContent=message;
  $('drag-guide').hidden=!message;
  $('drag-cancel').hidden=!canCancel;
  if(hideAfter)dragTimer=setTimeout(()=>setDragGuide('',false),hideAfter);
}
function cancelDrag(){
  dragPick=null;
  $('drag-point').hidden=true;
  $('quick-drag').setAttribute('aria-pressed','false');
  $('screen').classList.remove('drag-select');
  setDragGuide('',false);
}
$('quick-drag').onclick=()=>{
  if(!active()||dragBusy)return;
  if(dragPick){cancelDrag();return;}
  clearInput();
  dragPick={source:null};
  $('quick-drag').setAttribute('aria-pressed','true');
  $('screen').classList.add('drag-select');
  setDragGuide(tr("1/2 · Click an icon or item.","1/2 · Нажми на значок или объект."),true);
  dragTimer=setTimeout(cancelDrag,15000);
};
$('drag-cancel').onclick=cancelDrag;
frame.addEventListener('click',e=>{
  if(!dragPick||dragBusy||!active())return;
  const xy=position(e);if(!xy)return;
  e.preventDefault();
  if(!dragPick.source){
    dragPick.source=xy;
    const rect=$('screen').getBoundingClientRect();
    $('drag-point').style.left=(e.clientX-rect.left)+'px';
    $('drag-point').style.top=(e.clientY-rect.top)+'px';
    $('drag-point').hidden=false;
    setDragGuide(tr("2/2 · Click the destination.","2/2 · Нажми, куда переместить."),true);
    dragTimer=setTimeout(cancelDrag,15000);
  }else{
    const source=dragPick.source;
    cancelDrag();dragBusy=true;
    setDragGuide(tr("Dragging…","Переношу…"),false);
    send(['drag',...source,...xy,settings.dragSpeed]);
  }
});
window.addEventListener('resize',()=>{if(dragPick)cancelDrag();});

function position(e,clamp=false){return normalize(e.clientX,e.clientY,frame.getBoundingClientRect(),frameW,frameH,clamp);}
function evMove(xy){return ['move',...xy];}
function enqueueMove(xy){
  pendingMove=xy;
  if(!raf)raf=requestAnimationFrame(()=>{
    raf=0;if(pendingMove){send(evMove(pendingMove));pendingMove=null;}
  });
}
function wheel(axis,value){
  if(!value)return;
  send(['wheel',axis,Math.min(8,Math.max(-8,value*(settings.invert?-1:1)))]);
}
frame.addEventListener('pointerdown',e=>{
  if(!active()||pointer||dragPick||dragBusy)return;
  const xy=position(e);if(!xy)return;
  const synthetic=mouse[e.button]+':1';
  if(loopback&&e.pointerType==='mouse'&&mouseRecent.get(synthetic)>performance.now()){
    mouseRecent.delete(synthetic);return;
  }
  e.preventDefault();
  if(document.activeElement instanceof HTMLElement)document.activeElement.blur();
  frame.setPointerCapture(e.pointerId);
  const touch=e.pointerType==='touch';
  const code=touch?(rightClick?273:272):mouse[e.button];
  pointer={id:e.pointerId,x:e.clientX,y:e.clientY,last:e.clientY,touch,code,tap:true,down:!!code&&(!touch||drag)};
  if(pointer.down)send(evMove(xy),['button',code,1]);
});
frame.addEventListener('pointermove',e=>{
  if(!active()||dragPick||dragBusy)return;
  if(e.pointerType==='touch'&&pointer?.id!==e.pointerId)return;
  const xy=position(e,!!pointer);if(!xy)return;
  if(pointer?.touch&&!pointer.down){
    if(Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>9)pointer.tap=false;
    if(!pointer.tap){
      const step=Math.trunc((pointer.last-e.clientY)/(24/settings.speed));
      if(step){wheel(0,step);pointer.last=e.clientY;}
    }
  }else enqueueMove(xy);
});
function endPointer(e,cancel=false){
  if(pointer?.id!==e.pointerId)return;
  const p=pointer;pointer=null;pendingMove=null;
  const xy=position(e,true);
  if(p.down){
    if(!cancel&&xy)send(evMove(xy),['button',p.code,0]);else send(['button',p.code,0]);
  }else if(!cancel&&p.touch&&p.tap&&xy&&(settings.tap||rightClick)){
    send(evMove(xy),['button',p.code,1],['button',p.code,0]);
  }
  if(p.touch&&rightClick){rightClick=false;$('secondary').setAttribute('aria-pressed','false');}
}
frame.addEventListener('pointerup',e=>endPointer(e));
frame.addEventListener('pointercancel',e=>endPointer(e,true));
frame.addEventListener('lostpointercapture',e=>endPointer(e,true));
frame.addEventListener('wheel',e=>{
  if(!active()||dragPick||dragBusy||!position(e))return;
  e.preventDefault();
  for(const [axis,value] of [[0,e.deltaY],[1,e.deltaX]]){
    if(value)wheel(axis,Math.sign(value)*Math.max(1,Math.round(Math.abs(value)*settings.speed/(e.deltaMode===0?95:4))));
  }
},{passive:false});
frame.addEventListener('contextmenu',e=>e.preventDefault());
refreshOptions();renderLanguage();status();setInterval(status,1000);
