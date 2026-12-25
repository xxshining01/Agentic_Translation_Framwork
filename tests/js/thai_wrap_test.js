// Minimal MV stand-ins to exercise ATF_ThaiSupport.js wrapping (char width = 10px, box = 100px)
const fs = require('fs');
const assert = require('assert');
global.window = global;
const made = [], handlers = {}, timers = [];
global.document = { createElement(tag) { const e = { tag, style: {}, appendChild(c) { c.parentNode = e; }, removeChild(c) { c.parentNode = null; } }; made.push(e); return e; }, createTextNode() {}, head: { appendChild() {} } };
document.body = document.createElement('body');
global.addEventListener = (e, f) => { handlers[e] = f; };
global.removeEventListener = (e) => { delete handlers[e]; };
global.setTimeout = (f) => { timers.push(f); };
function Scene_Boot() {}
Scene_Boot.prototype.isReady = () => true;
global.Scene_Boot = Scene_Boot;
global.PluginManager = { parameters: () => ({ langId: 'th', credits: 'img/cover.jpg' }) };
function Window_Base() {}
Window_Base.prototype.textWidth = function (s) { return s.length * 10; };
Window_Base.prototype.contentsWidth = function () { return 100; };
Window_Base.prototype.contents = { height: 50 };
Window_Base.prototype.processNormalCharacter = function (ts) {
  const c = ts.text[ts.index++]; this.out[this.out.length - 1] += c; ts.x += this.textWidth(c);
};
Window_Base.prototype.processNewLine = function (ts) { ts.x = ts.left; ts.y += 1; ts.index++; this.out.push(''); };
Window_Base.prototype.processEscapeCharacter = function () {};
Window_Base.prototype.processCharacter = function (ts) {
  const c = ts.text[ts.index];
  if (c === '\n') this.processNewLine(ts);
  else if (c === '\x1b') { const m = /^\x1b[A-Z]+\d*(\[[^\]]*\])?/i.exec(ts.text.slice(ts.index)); ts.index += m[0].length; }
  else this.processNormalCharacter(ts);
};
Window_Base.prototype.draw = function (text, y0) {
  this.out = [''];
  const ts = { text, index: 0, x: 0, y: y0 || 0, left: 0 };
  while (ts.index < ts.text.length) this.processCharacter(ts);
  return this.out;
};
global.Window_Base = Window_Base;
global.Bitmap = { load: url => url };
global.HTMLImageElement = class { get src() { return this._s; } set src(v) { this._s = v; } };
global.XMLHttpRequest = class {
  open() {} overrideMimeType() {}
  send() { this.status = 200; this.responseText = JSON.stringify({ images: { 'img/pictures/g/ภาพ': 'b_th' }, embedded: { ['122:' + 'x'.repeat(61)]: 'img/atf_embedded/1_th.png' } }); }
};
global.ImageManager = { loadBitmap: (folder, name) => folder + '|' + name };
// the game's own language switch, with Japanese selected
global.ConfigManager = { mveeLang: 'ja', makeData() { return { mveeLang: this.mveeLang }; }, applyData(c) { this.mveeLang = c.mveeLang || 'ja'; } };
global.MveeLang = { current: () => ConfigManager.mveeLang, langs: [{ id: 'ja' }] };
eval(fs.readFileSync(process.argv[2], 'utf8'));

// first launch after patching is Thai, with or without an old config; a saved choice is kept afterwards
ConfigManager.applyData({});
assert.strictEqual(ConfigManager.mveeLang, 'th');
ConfigManager.applyData({ mveeLang: 'ja' });
assert.strictEqual(ConfigManager.mveeLang, 'th');
ConfigManager.mveeLang = 'ja';
ConfigManager.applyData(ConfigManager.makeData());
assert.strictEqual(ConfigManager.mveeLang, 'ja');
const DATA = 'data:image/png;base64,' + 'x'.repeat(100), im = new HTMLImageElement();
assert.strictEqual(Bitmap.load('img/pictures/g/' + encodeURIComponent('ภาพ') + '.png'), 'img/pictures/g/' + encodeURIComponent('ภาพ') + '.png');  // ja: untouched
im.src = DATA;
assert.strictEqual(im.src, DATA);
const boot = new Scene_Boot(), press = () => handlers.keydown({ stopPropagation() {} });
assert.strictEqual(boot.isReady(), false);  // credits show in every language
delete global.MveeLang;

// images loaded without ImageManager, and images embedded in data files
assert.strictEqual(Bitmap.load('img/pictures/g/' + encodeURIComponent('ภาพ') + '.png?v=1'), 'img/pictures/g/b_th.png?v=1');
assert.strictEqual(Bitmap.load('img/pictures/other.png'), 'img/pictures/other.png');
im.src = DATA;
assert.strictEqual(im.src, 'img/atf_embedded/1_th.png');
im.src = DATA + 'x';
assert.strictEqual(im.src, DATA + 'x');

// loadPicture('sub/name') reaches the language table as folder + bare name
assert.strictEqual(ImageManager.loadBitmap('img/pictures/', 'menu/card', 0, true), 'img/pictures/menu/|card');
assert.strictEqual(ImageManager.loadBitmap('img/pictures/', 'card', 0, true), 'img/pictures/|card');

// credits: boot waits, ignores input until the 5 s are up, then any input closes it
const img = made.find(e => e.tag === 'img');
img.onload();
press();
assert.strictEqual(boot.isReady(), false);
timers.forEach(f => f());
press();
assert.strictEqual(boot.isReady(), true);
assert.deepStrictEqual(Object.keys(handlers), []);

const w = new Window_Base();
const Z = '​';
// breaks at ZWSP between words, never inside a word
assert.deepStrictEqual(w.draw(['aaaa', 'bbbb', 'cccc'].join(Z)).map(s => s.replace(/​/g, '')), ['aaaabbbb', 'cccc']);
// spaces stay on the line they end; escape codes are not measured
assert.deepStrictEqual(w.draw('aaaa bbbb \x1bC[2]cc dd'), ['aaaa bbbb ', 'cc dd']);
assert.deepStrictEqual(w.draw('aaaa \x1bF1[XXXXXXXXXXXX]bbbb'), ['aaaa bbbb']);
// a word longer than the box is not broken at line start (nothing to gain)
assert.deepStrictEqual(w.draw('aaaaaaaaaaaa b'), ['aaaaaaaaaaaa ', 'b']);
// explicit newlines still work and reset the word state
assert.deepStrictEqual(w.draw('aa\nbbbbbbbbbb' + Z + 'c').map(s => s.replace(/\u200b/g, '')), ['aa', 'bbbbbbbbbb', 'c']);
// measuring off-screen (textWidthEx draws at y = contents.height): never wrap
assert.deepStrictEqual(w.draw(['aaaa', 'bbbb', 'cccc'].join(Z), 50).length, 1);
// other language selected in MveeLang: no wrapping
global.MveeLang = { current: () => 'ja' };
assert.deepStrictEqual(w.draw(['aaaa', 'bbbb', 'cccc'].join(Z)).length, 1);
console.log('wrap ok');
