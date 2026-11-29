from pathlib import Path
import re
root=Path('.')
p=root/'app/src/main/assets/index.html'
s=p.read_text(encoding='utf-8')
old_boot="let db=JSON.parse(localStorage.getItem('fardousDB')||'{\"students\":[],\"payments\":[],\"attendance\":[],\"groups\":[]}');\nlet storageReady=false;\nlet indexedDbWriteQueue=Promise.resolve();"
new_boot="""let bootstrapLocalJson=null,bootstrapLocalError=null,db;
try{
 bootstrapLocalJson=localStorage.getItem('fardousDB');
 db=bootstrapLocalJson?JSON.parse(bootstrapLocalJson):{students:[],payments:[],attendance:[],groups:[]};
 if(!db||typeof db!=='object'||Array.isArray(db))throw new Error('بنية قاعدة البيانات المحلية غير صحيحة');
}catch(err){
 bootstrapLocalError=err;
 db={students:[],payments:[],attendance:[],groups:[]};
 console.warn('تعذر قراءة نسخة localStorage الأولية؛ سيحاول التطبيق الاستعادة من IndexedDB',err);
}
let storageReady=false;
let storageRecoveryRequired=false;
let indexedDbWriteQueue=Promise.resolve();"""
assert old_boot in s
s=s.replace(old_boot,new_boot,1)
old_lock="function initLock(){const has=localStorage.getItem('fardousPass');$('confirmLabel').classList.toggle('hidden',!!has);$('lockConfirm').classList.toggle('hidden',!!has);$('lockMessage').textContent=has?'أدخل كلمة المرور لفتح التطبيق.':'أنشئ كلمة مرور لأول استخدام.';}"
new_lock="function initLock(){const has=localStorage.getItem('fardousPass');$('confirmLabel').classList.toggle('hidden',!!has);$('lockConfirm').classList.toggle('hidden',!!has);$('lockMessage').textContent=(has?'أدخل كلمة المرور لفتح التطبيق.':'أنشئ كلمة مرور لأول استخدام.')+(storageRecoveryRequired?' تنبيه: تعذر قراءة بيانات السنتر. تم إيقاف الحفظ لحماية النسخة المتبقية؛ افتح قسم النسخ الاحتياطي واستعد ملف JSON صالحًا قبل إدخال بيانات جديدة.':'');}"
assert old_lock in s
s=s.replace(old_lock,new_lock,1)
start=s.index('function openCenterIndexedDB()')
end=s.index('function tab(id)',start)
normalize_start=s.index('function normalizeLoadedDatabase()',start)
normalize_end=s.index('async function initializeIndexedDBStorage()',normalize_start)
normalize=s[normalize_start:normalize_end]
new_storage=r'''function openCenterIndexedDB(){return new Promise((resolve,reject)=>{if(!('indexedDB' in window)){reject(new Error('IndexedDB غير مدعوم'));return}let req=indexedDB.open(STORAGE_DB_NAME,STORAGE_DB_VERSION);req.onupgradeneeded=()=>{let d=req.result;if(!d.objectStoreNames.contains(STORAGE_STORE))d.createObjectStore(STORAGE_STORE,{keyPath:'id'});};req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error||new Error('تعذر فتح قاعدة البيانات المحلية'));});}
function readIndexedDBSnapshot(){return openCenterIndexedDB().then(d=>new Promise((resolve,reject)=>{let tx=d.transaction(STORAGE_STORE,'readonly'),req=tx.objectStore(STORAGE_STORE).get('main');req.onsuccess=()=>resolve(req.result||null);req.onerror=()=>reject(req.error||new Error('تعذر قراءة قاعدة البيانات'));tx.oncomplete=()=>d.close();tx.onerror=()=>{d.close();reject(tx.error||new Error('فشلت قراءة قاعدة البيانات'));};tx.onabort=()=>{d.close();reject(tx.error||new Error('تم إلغاء قراءة قاعدة البيانات'));};}));}
function readIndexedDBBackupSnapshots(){return openCenterIndexedDB().then(d=>new Promise((resolve,reject)=>{let tx=d.transaction(STORAGE_STORE,'readonly'),req=tx.objectStore(STORAGE_STORE).getAll();req.onsuccess=()=>resolve((req.result||[]).filter(x=>String(x.id||'').startsWith('backup-')).sort((a,b)=>Number(b.updatedAt||0)-Number(a.updatedAt||0)));req.onerror=()=>reject(req.error||new Error('تعذر قراءة النسخ السابقة'));tx.oncomplete=()=>d.close();tx.onerror=()=>{d.close();reject(tx.error||new Error('فشلت قراءة النسخ السابقة'));};tx.onabort=()=>{d.close();reject(tx.error||new Error('تم إلغاء قراءة النسخ السابقة'));};}));}
function writeIndexedDBSnapshot(json,updatedAt){indexedDbWriteQueue=indexedDbWriteQueue.catch(()=>{}).then(()=>openCenterIndexedDB()).then(d=>new Promise((resolve,reject)=>{let tx=d.transaction(STORAGE_STORE,'readwrite'),store=tx.objectStore(STORAGE_STORE),currentReq=store.get('main');currentReq.onsuccess=()=>{let previous=currentReq.result;if(previous&&typeof previous.json==='string'&&previous.json!==json){let previousTime=Number(previous.updatedAt||Date.now());store.put({id:'backup-'+previousTime+'-'+Math.random().toString(36).slice(2,8),json:previous.json,updatedAt:previousTime,schemaVersion:1,kind:'automatic'});}store.put({id:'main',json,updatedAt:Number(updatedAt||Date.now()),schemaVersion:1});let allReq=store.getAll();allReq.onsuccess=()=>{let backups=(allReq.result||[]).filter(x=>String(x.id||'').startsWith('backup-')).sort((a,b)=>Number(b.updatedAt||0)-Number(a.updatedAt||0));backups.slice(3).forEach(x=>store.delete(x.id));};};tx.oncomplete=()=>{d.close();resolve(true);};tx.onerror=()=>{let e=tx.error;d.close();reject(e||new Error('فشل حفظ قاعدة البيانات'));};tx.onabort=()=>{let e=tx.error;d.close();reject(e||new Error('تم إلغاء حفظ قاعدة البيانات'));};}));return indexedDbWriteQueue;}
function parseCenterStorageCandidate(json,updatedAt,source,priority){if(typeof json!=='string'||!json.trim())return null;try{let value=JSON.parse(json);if(!value||typeof value!=='object'||Array.isArray(value))return null;let time=Number(updatedAt||0);return{json,database:value,updatedAt:Number.isFinite(time)?time:0,source,priority};}catch(e){return null;}}
function chooseCenterStorageSnapshot(localJson,localTime,main,backups){let candidates=[];let local=parseCenterStorageCandidate(localJson,localTime,'localStorage',2);if(local)candidates.push(local);let primary=parseCenterStorageCandidate(main?.json,main?.updatedAt,'indexedDB-main',3);if(primary)candidates.push(primary);(Array.isArray(backups)?backups:[]).forEach(record=>{let item=parseCenterStorageCandidate(record?.json,record?.updatedAt,'indexedDB-backup',1);if(item)candidates.push(item);});candidates.sort((a,b)=>b.updatedAt-a.updatedAt||b.priority-a.priority);return candidates[0]||null;}
function preserveCorruptLocalSnapshot(raw){if(typeof raw!=='string'||!raw)return false;try{let existing=localStorage.getItem('fardousDBRecoveryRaw');if(!existing)localStorage.setItem('fardousDBRecoveryRaw',JSON.stringify({savedAt:new Date().toISOString(),raw}));return true;}catch(err){console.warn('تعذر حفظ نسخة الاسترداد الخام من localStorage',err);return false;}}
'''+normalize+r'''
async function initializeIndexedDBStorage(){let localJson=bootstrapLocalJson,localTime=0,main=null,backups=[];try{$('lockMessage').textContent='جار فحص نسخ البيانات المحلية واختيار أحدث نسخة سليمة...';}catch(e){}try{let current=localStorage.getItem('fardousDB');if(current!==null)localJson=current;localTime=Number(localStorage.getItem('fardousDBUpdatedAt')||0);}catch(err){console.warn('تعذر قراءة localStorage أثناء الاستعادة',err);}try{main=await readIndexedDBSnapshot();}catch(err){console.warn('تعذرت قراءة النسخة الرئيسية من IndexedDB',err);}try{backups=await readIndexedDBBackupSnapshots();}catch(err){console.warn('تعذرت قراءة النسخ السابقة من IndexedDB',err);}let chosen=chooseCenterStorageSnapshot(localJson,localTime,main,backups);let anyStoredData=localJson!==null||!!main||backups.length>0||!!bootstrapLocalError;if(chosen){db=chosen.database;storageRecoveryRequired=false;if(localJson!==null&&!parseCenterStorageCandidate(localJson,localTime,'localStorage',2))preserveCorruptLocalSnapshot(localJson);normalizeLoadedDatabase();let normalizedJson=JSON.stringify(db),stamp=Date.now();try{await writeIndexedDBSnapshot(normalizedJson,stamp);}catch(err){console.warn('تعذر تثبيت النسخة المختارة في IndexedDB؛ ستظل النسخة المحلية متاحة إن وجدت',err);}try{localStorage.setItem('fardousDB',normalizedJson);localStorage.setItem('fardousDBUpdatedAt',String(stamp));}catch(err){console.warn('تعذر تحديث نسخة localStorage التوافقية',err);}}else if(anyStoredData){storageRecoveryRequired=true;preserveCorruptLocalSnapshot(localJson);console.error('لم يتم العثور على نسخة بيانات سليمة؛ تم إيقاف الحفظ لمنع الكتابة فوق النسخ المتبقية.');}else{storageRecoveryRequired=false;}normalizeLoadedDatabase();storageReady=true;try{render();updateServerStatus();initLock();if(storageRecoveryRequired)alert('تعذر قراءة نسخة بيانات صالحة. لم يتم حذف النسخ الموجودة، وتم إيقاف الحفظ لحمايتها. استعد ملف نسخة احتياطية JSON صالحًا قبل إدخال بيانات جديدة.');}catch(e){console.error('Storage initialization UI refresh failed',e);}}
let lastSavePromise=Promise.resolve(true);
function save(){if(storageRecoveryRequired){alert('الحفظ متوقف لحماية البيانات القديمة. استعد نسخة JSON سليمة أولًا.');return false;}let json;try{json=JSON.stringify(db);}catch(err){alert('تعذر تجهيز البيانات للحفظ.');console.error(err);return false;}const stamp=Date.now();let localSaved=false;try{localStorage.setItem('fardousDB',json);localStorage.setItem('fardousDBUpdatedAt',String(stamp));localSaved=true;}catch(err){console.warn('تعذر الحفظ في localStorage؛ سيتم الاعتماد على IndexedDB',err);}lastSavePromise=writeIndexedDBSnapshot(json,stamp).then(()=>true).catch(err=>{console.error('IndexedDB save failed',err);if(!localSaved)throw new Error('فشل الحفظ في التخزينين المحليين. صدّر نسخة احتياطية فورًا ولا تغلق التطبيق قبل معالجة المشكلة.');return true;});lastSavePromise.catch(err=>alert(err.message||'تعذر تأكيد حفظ البيانات.'));render();return true;}
'''
s=s[:start]+new_storage+s[end:]
old_export="async function exportBackup(){\n // 3.8.6: انتظر آخر عملية حفظ فعلية ثم ثبّت أحدث لقطة قبل إنشاء ملف النسخة."
new_export="async function exportBackup(){\n if(storageRecoveryRequired){alert('لا يمكن تصدير قاعدة فارغة فوق بيانات تالفة. استعد نسخة JSON سليمة أولًا.');return;}\n // 3.8.6: انتظر آخر عملية حفظ فعلية ثم ثبّت أحدث لقطة قبل إنشاء ملف النسخة."
assert old_export in s
s=s.replace(old_export,new_export,1)
old_import="  db=restored;\n  try{normalizeLoadedDatabase();}catch(err){console.warn('تعذر تنفيذ بعض خطوات التهيئة بعد الاستعادة',err);}"
new_import="  db=restored;\n  storageRecoveryRequired=false;\n  try{normalizeLoadedDatabase();}catch(err){console.warn('تعذر تنفيذ بعض خطوات التهيئة بعد الاستعادة',err);}\n  try{initLock();}catch(e){}"
assert old_import in s
s=s.replace(old_import,new_import,1)
s=s.replace(" const previousDb=db;\n try{", " const previousDb=db;\n const previousRecoveryState=storageRecoveryRequired;\n try{", 1)
s=s.replace(" }catch(err){\n  db=previousDb;\n  alert('تعذرت استعادة النسخة: ", " }catch(err){\n  db=previousDb;\n  storageRecoveryRequired=previousRecoveryState;\n  try{initLock();}catch(e){}\n  alert('تعذرت استعادة النسخة: ", 1)
s=s.replace('<meta name="app-version" content="3.8.17">','<meta name="app-version" content="3.8.18">',1)
p.write_text(s,encoding='utf-8')

gradle_path = root / "app/build.gradle"
gradle = gradle_path.read_text(encoding="utf-8")
gradle = gradle.replace("versionCode 398", "versionCode 399").replace("versionCode 397", "versionCode 399").replace("versionName '3.8.17'", "versionName '3.8.18'").replace("versionName '3.8.16'", "versionName '3.8.18'")
gradle_path.write_text(gradle, encoding="utf-8")

html = p.read_text(encoding="utf-8")
assert '<meta name="app-version" content="3.8.18">' in html

for test_file in (root / "tests").glob("*.test.cjs"):
    content = test_file.read_text(encoding="utf-8")
    content = content.replace("versionCode 398", "versionCode 399").replace("versionCode 397", "versionCode 399")
    content = content.replace("3.8.17", "3.8.18").replace("3.8.16", "3.8.18")
    content = content.replace(r"3\.8\.17", r"3\.8\.18").replace(r"3\.8\.16", r"3\.8\.18")
    test_file.write_text(content, encoding="utf-8")

readme = root / "README-AR.txt"
if readme.exists():
    readme_text = readme.read_text(encoding="utf-8")
    readme_text += "\nتحديث 3.8.18 — حماية التخزين المحلي:\n- قراءة localStorage بأمان حتى لا يوقف JSON التالف بدء التطبيق قبل محاولة IndexedDB.\n- اختيار أحدث نسخة سليمة بعد التحقق من JSON.\n- حفظ آخر ثلاث لقطات سابقة داخل IndexedDB مع الحفاظ على معرّف قاعدة البيانات الحالي.\n- استخدام النسخة السابقة عند تلف النسخة الرئيسية، وإيقاف الحفظ إذا لم توجد نسخة سليمة لمنع الكتابة فوق البيانات المتبقية.\n"
    readme.write_text(readme_text, encoding="utf-8")
