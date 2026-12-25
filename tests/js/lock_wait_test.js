// lockWaitMinutes ของ userscript: อ่านเวลารอจากข้อความล็อกของ ChatGPT (นาที / ชั่วโมง / เวลาบนนาฬิกา)
const fs = require('fs');
const assert = require('assert');
const s = fs.readFileSync(process.argv[2], 'utf8');
const block = s.slice(s.indexOf('    const LOCK_LEAD'), s.indexOf('    function findLockMessage'));
const lockWaitMinutes = new Function(block + '\nreturn lockWaitMinutes;')();
const now = new Date(2026, 11, 24, 8, 20, 0);
for (const [text, want] of [
    ['เรากำลังตรวจสอบสั้นๆ เพื่อให้ ChatGPT ทำงานได้เสถียร ลองอีกครั้งหลัง 08:54', 34],
    ['ลองอีกครั้งใน29 นาที', 29],
    ['Try again in 2 hours.', 120],
    ['ลองใหม่อีกครั้งหลังจาก 15 นาที', 15],
    ['You can try again after 8:54 PM.', 754],
    ['ลองอีกครั้งหลัง 08:10', 1430],
    ['no lock here', null],
]) assert.strictEqual(lockWaitMinutes(text, now), want, text);
console.log('ok');
