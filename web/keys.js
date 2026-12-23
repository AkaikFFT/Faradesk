const map = {
  Escape:1, Minus:12, Equal:13, Backspace:14, Tab:15, BracketLeft:26, BracketRight:27,
  Enter:28, ControlLeft:29, Semicolon:39, Quote:40, Backquote:41, ShiftLeft:42,
  Backslash:43, Comma:51, Period:52, Slash:53, ShiftRight:54, NumpadMultiply:55, AltLeft:56,
  Space:57, CapsLock:58, NumLock:69, ScrollLock:70, Numpad7:71,Numpad8:72,Numpad9:73,
  NumpadSubtract:74,Numpad4:75,Numpad5:76,Numpad6:77,NumpadAdd:78,Numpad1:79,Numpad2:80,
  Numpad3:81,Numpad0:82,NumpadDecimal:83,IntlBackslash:86,F11:87,F12:88,NumpadEnter:96,
  ControlRight:97,NumpadDivide:98,PrintScreen:99,AltRight:100,Home:102,ArrowUp:103,PageUp:104,
  ArrowLeft:105,ArrowRight:106,End:107,ArrowDown:108,PageDown:109,Insert:110,Delete:111,
  Pause:119,MetaLeft:125,MetaRight:126,ContextMenu:127
};
for (const [codes, start] of [['QWERTYUIOP',16],['ASDFGHJKL',30],['ZXCVBNM',44]]) {
  [...codes].forEach((letter,i)=>map['Key'+letter]=start+i);
}
[...'1234567890'].forEach((n,i)=>map['Digit'+n]=2+i);
for(let n=1;n<=10;n++)map['F'+n]=58+n;
export const keys = Object.freeze(map);
const aliases = {ctrl:'ControlLeft',control:'ControlLeft',alt:'AltLeft',shift:'ShiftLeft',
  super:'MetaLeft',cmd:'MetaLeft',win:'MetaLeft',meta:'MetaLeft',esc:'Escape',spacebar:'Space',
  left:'ArrowLeft',right:'ArrowRight',up:'ArrowUp',down:'ArrowDown',del:'Delete'};
export const mods = new Set(['ControlLeft','ControlRight','AltLeft','AltRight','ShiftLeft','ShiftRight','MetaLeft','MetaRight']);
export function chord(value){
  const parts=value.trim().split('+').map(part=>{
    const token=part.trim(), lower=token.toLowerCase();
    return aliases[lower] || (/^[a-z]$/.test(lower)?'Key'+token.toUpperCase():
      (/^[0-9]$/.test(token)?'Digit'+token:Object.keys(keys).find(k=>k.toLowerCase()===lower)));
  });
  return parts.length <= 5 && parts.every(k=>Object.hasOwn(keys,k)) &&
    new Set(parts).size===parts.length ? parts : null;
}
export function normalize(x,y,r,width,height,clamp=false) {
  if(!width||!height||!r.width||!r.height)return null;
  const scale=Math.min(r.width/width,r.height/height), w=width*scale,h=height*scale;
  const a=(x-r.left-(r.width-w)/2)/w,b=(y-r.top-(r.height-h)/2)/h;
  if(!clamp&&(a<0||a>1||b<0||b>1))return null;
  return [Math.max(0,Math.min(1,a)),Math.max(0,Math.min(1,b))];
}
export function symbol(character){
  const cp=character.codePointAt(0);
  if(cp===10||cp===13)return ['key',keys.Enter];
  if(cp===9)return ['key',keys.Tab];
  if(cp<32 || (cp>=127&&cp<160))return null;
  return ['symbol',cp<256?cp:0x1000000+cp];
}

// Standard XKB US and Russian ЙЦУКЕН, without modifier state assumptions.
const letters = {en: 'qwertyuiopasdfghjklzxcvbnm', ru:'йцукенгшщзфывапролдячсмить'};
const physical = {
 en: [...'QWERTYUIOPASDFGHJKLZXCVBNM'].map(c=>'Key'+c),
 ru: [...'QWERTYUIOPASDFGHJKLZXCVBNM'].map(c=>'Key'+c),
};
const layouts = {};
for(const lang of ['en','ru']){
  const table = new Map();
  const add=(code,base,upper)=>{table.set(base,[keys[code],false]);if(upper)table.set(upper,[keys[code],true]);};
  [...letters[lang]].forEach((letter,i)=>add(physical[lang][i],letter,letter.toUpperCase()));
  // Russian has punctuation and additional letters on different physical keys.
  if(lang==='ru'){
    for(const [code,letter] of [['BracketLeft','х'],['BracketRight','ъ'],['Semicolon','ж'],['Quote','э'],['Comma','б'],['Period','ю'],['Backquote','ё']])
      add(code,letter,letter.toUpperCase());
  }
  const numbers = lang==='ru'?'!"№;%:?*()':'!@#$%^&*()';
  [...'1234567890'].forEach((n,i)=>add('Digit'+n,n,numbers[i]));
  for(const [code,base,upper] of [
    ['Minus','-','_'],['Equal','=','+'],['Space',' ',null],['Backslash','\\',lang==='ru'?'/':'|'],
    ...(lang==='ru'?[['Slash','.',',']]:[
      ['Backquote','`','~'],['BracketLeft','[','{'],['BracketRight',']','}'],
      ['Semicolon',';',':'],['Quote',"'",String.fromCharCode(34)],['Comma',',','<'],['Period','.','>'],['Slash','/','?']
    ])
  ])add(code,base,upper);
  layouts[lang]=table;
}
export function textStrokes(value,lang){
  if(!layouts[lang])return null;
  const strokes=[];
  for(const character of value.normalize('NFC')){
    const stroke=layouts[lang].get(character);
    if(!stroke)return null;
    strokes.push(stroke);
  }
  return strokes;
}
