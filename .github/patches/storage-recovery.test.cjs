const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'app/src/main/assets/index.html'), 'utf8');
const gradle = fs.readFileSync(path.join(root, 'app/build.gradle'), 'utf8');

function loadSelector() {
  const start = html.indexOf('function parseCenterStorageCandidate(');
  const end = html.indexOf('function preserveCorruptLocalSnapshot(', start);
  assert.ok(start >= 0 && end > start, 'storage candidate selector exists');
  const context = { JSON, Number, Array };
  vm.createContext(context);
  vm.runInContext(html.slice(start, end), context);
  return context.chooseCenterStorageSnapshot;
}

test('startup parses localStorage defensively so IndexedDB recovery can still run', () => {
  assert.match(html, /let bootstrapLocalJson=null,bootstrapLocalError=null,db;[\s\S]{0,420}catch\(err\)[\s\S]{0,180}db=\{students:\[\],payments:\[\],attendance:\[\],groups:\[\]\}/);
  assert.doesNotMatch(html, /let db=JSON\.parse\(localStorage\.getItem\('fardousDB'\)/);
});

test('newest valid snapshot wins even when a newer localStorage value is corrupt', () => {
  const choose = loadSelector();
  const validDb = JSON.stringify({ students: [{ id: 'good' }], payments: [], attendance: [] });
  const chosen = choose('{broken-json', 900, { id: 'main', json: validDb, updatedAt: 700 }, []);
  assert.equal(chosen.source, 'indexedDB-main');
  assert.equal(chosen.database.students[0].id, 'good');
});

test('newer valid localStorage beats an older IndexedDB snapshot', () => {
  const choose = loadSelector();
  const local = JSON.stringify({ students: [{ id: 'local' }] });
  const older = JSON.stringify({ students: [{ id: 'idb' }] });
  const chosen = choose(local, 900, { id: 'main', json: older, updatedAt: 700 }, []);
  assert.equal(chosen.source, 'localStorage');
  assert.equal(chosen.database.students[0].id, 'local');
});

test('a valid automatic IndexedDB backup is used when both current copies are corrupt', () => {
  const choose = loadSelector();
  const backup = JSON.stringify({ students: [{ id: 'backup' }] });
  const chosen = choose('{bad-local', 1000, { id: 'main', json: '{bad-idb', updatedAt: 1200 }, [
    { id: 'backup-800-a', json: backup, updatedAt: 800 }
  ]);
  assert.equal(chosen.source, 'indexedDB-backup');
  assert.equal(chosen.database.students[0].id, 'backup');
});

test('IndexedDB writes retain up to three previous main snapshots', () => {
  assert.match(html, /id:'backup-'/);
  assert.match(html, /store\.put\(\{id:'main'/);
  assert.match(html, /backups\.slice\(3\)\.forEach\(x=>store\.delete\(x\.id\)\)/);
  assert.match(html, /function readIndexedDBBackupSnapshots\(\)/);
});

test('save and backup export are blocked when no valid copy exists, and import clears recovery mode', () => {
  assert.match(html, /function save\(\)\{if\(storageRecoveryRequired\)/);
  assert.match(html, /if\(storageRecoveryRequired\)\{alert\('لا يمكن تصدير قاعدة فارغة/);
  assert.match(html, /db=restored;\s*storageRecoveryRequired=false;/);
  assert.match(html, /storageRecoveryRequired=previousRecoveryState/);
});

test('storage hardening increments app version without changing installed application id', () => {
  assert.match(gradle, /applicationId 'eg\.alfardous\.center\.fresh'/);
  assert.match(gradle, /versionCode 399/);
  assert.match(gradle, /versionName '3\.8\.18'/);
  assert.match(html, /<meta name="app-version" content="3\.8\.18">/);
});
