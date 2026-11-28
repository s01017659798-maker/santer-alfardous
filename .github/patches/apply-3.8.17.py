from pathlib import Path
import re

root = Path(".")
html_path = root / "app/src/main/assets/index.html"
html = html_path.read_text(encoding="utf-8")

old = '  <p>رقم واتساب الأعمال: <strong dir="ltr">01063637705</strong></p><button class="btn light" type="button" onclick="openBusinessWhatsApp()">فتح واتساب أعمال السنتر</button>'
new = '''  <p>رقم واتساب الأعمال: <strong id="businessPhoneDisplay" dir="ltr">01063637705</strong></p><button class="btn light" type="button" onclick="openBusinessWhatsApp()">فتح واتساب أعمال السنتر</button>
  <form id="centerContactForm" class="panel" style="margin-top:14px"><h3>بيانات إدارة السنتر الظاهرة للمدرسين</h3><label>اسم المدير</label><input id="centerManagerName" value="سالم فوزي محمد شتا" readonly><label>رقم هاتف / واتساب الإدارة</label><input id="centerAdminPhone" type="tel" inputmode="tel" maxlength="20" placeholder="010xxxxxxxx"><button class="btn gold" type="submit">حفظ رقم الإدارة</button><p class="hint">يظهر رقم الإدارة أسفل اسم كل مدرس في حسابه. اسم المدير يظل ثابتًا كما هو.</p></form>'''
if 'id="centerContactForm"' not in html:
    assert old in html
    html = html.replace(old, new, 1)

old_fn = "function openBusinessWhatsApp(){window.open('https://wa.me/201063637705','_blank','noopener');}"
new_fn = """function centerContactPhone(){return String(db.settings?.centerAdminPhone||BUSINESS_WHATSAPP).trim()}
function openBusinessWhatsApp(){let digits=centerContactPhone().replace(/[^0-9]/g,'');if(digits.startsWith('0'))digits='20'+digits.slice(1);if(!digits){alert('أدخل رقم واتساب الإدارة من الإعدادات أولًا.');return}window.open('https://wa.me/'+digits,'_blank','noopener');}"""
if new_fn not in html:
    assert old_fn in html
    html = html.replace(old_fn, new_fn, 1)

module = r"""
<footer id="accountIdentityFooter" dir="rtl" style="margin:22px auto 14px;padding:14px 16px;max-width:1100px;border-top:2px solid var(--gold);background:#f8f7f2;color:#14243a;text-align:center;border-radius:12px;line-height:1.9;font-size:14px">
 <strong id="identityPrimary">سنتر الفردوس — سالم فوزي محمد شتا</strong>
 <div id="identitySecondary" style="font-size:13px;color:#4b5563"></div>
</footer>
<script>
/* 3.8.17: role-aware identity footer and editable center contact number. */
(function(){
 const MANAGER_DISPLAY_NAME='سالم فوزي محمد شتا';
 const phoneInput=document.getElementById('centerAdminPhone');
 const phoneDisplay=document.getElementById('businessPhoneDisplay');
 const form=document.getElementById('centerContactForm');
 function adminPhone(){return String(db.settings?.centerAdminPhone||BUSINESS_WHATSAPP).trim();}
 function renderIdentityFooter(){
  const primary=document.getElementById('identityPrimary'),secondary=document.getElementById('identitySecondary');
  if(!primary||!secondary)return;
  const adminNumber=adminPhone();
  if(currentCenterAccount?.role==='teacher'){
   const teacher=(db.teachers||[]).find(t=>String(t.id)===String(currentCenterAccount.personId));
   const teacherName=teacher?.name||currentCenterAccount.personName||'المدرس';
   const teacherPhone=String(teacher?.phone||'').trim();
   primary.textContent='المدرس: '+teacherName;
   secondary.textContent='هاتف المدرس: '+(teacherPhone||'غير مسجل')+'  |  إدارة السنتر: '+MANAGER_DISPLAY_NAME+'  |  هاتف الإدارة: '+adminNumber;
  }else if(currentCenterAccount?.role==='student'){
   primary.textContent='سنتر الفردوس — بوابة الطالب';
   secondary.textContent='إدارة السنتر: '+MANAGER_DISPLAY_NAME+'  |  هاتف الإدارة: '+adminNumber;
  }else{
   primary.textContent='المدير: '+MANAGER_DISPLAY_NAME;
   secondary.textContent='هاتف الإدارة: '+adminNumber;
  }
  if(phoneInput)phoneInput.value=adminNumber;
  if(phoneDisplay)phoneDisplay.textContent=adminNumber;
 }
 if(form)form.addEventListener('submit',e=>{
  e.preventDefault();
  if(currentCenterAccount){alert('تعديل بيانات الإدارة متاح للمدير فقط.');return;}
  const value=String(phoneInput?.value||'').trim();
  const digits=value.replace(/[^0-9]/g,'');
  if(!/^\+?[0-9 ()-]{8,20}$/.test(value)||digits.length<8||digits.length>15){alert('أدخل رقم هاتف صحيحًا من 8 إلى 15 رقمًا.');return;}
  db.settings||={};
  const previous=db.settings.centerAdminPhone;
  db.settings.centerAdminPhone=value;
  if(!save()){db.settings.centerAdminPhone=previous;return;}
  renderIdentityFooter();
  alert('تم حفظ رقم هاتف إدارة السنتر.');
 });
 const previousApply=window.applyCenterAccountUI;
 window.applyCenterAccountUI=function(){if(typeof previousApply==='function')previousApply();renderIdentityFooter();};
 const previousRender=window.render;
 if(typeof previousRender==='function')window.render=function(){const result=previousRender.apply(this,arguments);renderIdentityFooter();return result;};
 renderIdentityFooter();
})();
</script>
"""
if 'id="accountIdentityFooter"' not in html:
    marker = '</body></html>'
    assert marker in html
    html = html.rsplit(marker, 1)[0] + module + marker
html = html.replace('<meta name="app-version" content="3.8.16">','<meta name="app-version" content="3.8.17">',1)
html_path.write_text(html, encoding="utf-8")

gradle_path = root / "app/build.gradle"
gradle = gradle_path.read_text()
gradle = gradle.replace("versionCode 397", "versionCode 398").replace("versionName '3.8.16'", "versionName '3.8.17'")
gradle_path.write_text(gradle)

readme_path = root / "README-AR.txt"
readme = readme_path.read_text(encoding="utf-8")
readme = readme.replace("النسخة المستقلة 3.8.15", "النسخة المستقلة 3.8.17")
readme = readme.replace("الإصدار: 3.8.15 — versionCode 396", "الإصدار: 3.8.17 — versionCode 398")
readme += """
تحديث 3.8.17 — هوية حساب المدرس وبيانات الإدارة:
- يظهر في أسفل حساب المدرس اسمه المسجل ورقم هاتفه المسجل.
- يظهر أسفل بيانات المدرس اسم مدير السنتر ورقم هاتف الإدارة.
- يظل حساب المدير باسم سالم فوزي محمد شتا ولا يتغير عند الدخول بحساب مدرس.
- أضيف إعداد للمدير لحفظ رقم هاتف الإدارة، مع قيمة افتراضية من رقم واتساب الأعمال الموجود مسبقًا.
- رقم هاتف المدرس محفوظ في سجل المدرس ويظهر من بياناته، دون نسخ رقم المدير مكانه.
"""
readme_path.write_text(readme, encoding="utf-8")

for name in ["feature-regression.test.cjs", "security-hardening.test.cjs", "teacher-ownership.test.cjs"]:
    path = root / "tests" / name
    if path.exists():
        data = path.read_text()
        data = data.replace("versionCode 397", "versionCode 398")
        data = data.replace(r"3\.8\.16", r"3\.8\.17")
        data = data.replace("new build version is 3.8.16", "new build version is 3.8.17")
        path.write_text(data)

test_path = root / "tests/teacher-identity.test.cjs"
test_path.write_text(r'''const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'app/src/main/assets/index.html'), 'utf8');
const gradle = fs.readFileSync(path.join(root, 'app/build.gradle'), 'utf8');

test('teacher identity footer uses the logged-in teacher record and phone', () => {
  assert.match(html, /currentCenterAccount\?\.role==='teacher'/);
  assert.match(html, /db\.teachers\|\|\[\]/);
  assert.match(html, /teacher\?\.name\|\|currentCenterAccount\.personName/);
  assert.match(html, /teacher\?\.phone\|\|''/);
  assert.match(html, /المدرس: '\+teacherName/);
  assert.match(html, /هاتف المدرس:/);
});

test('manager identity remains fixed and administration phone is manager-controlled', () => {
  assert.match(html, /MANAGER_DISPLAY_NAME='سالم فوزي محمد شتا'/);
  assert.match(html, /id="centerAdminPhone"/);
  assert.match(html, /db\.settings\.centerAdminPhone=value/);
  assert.match(html, /تعديل بيانات الإدارة متاح للمدير فقط/);
  assert.match(html, /المدير: '\+MANAGER_DISPLAY_NAME/);
});

test('footer refreshes after account switch and render', () => {
  assert.match(html, /window\.applyCenterAccountUI=function\(\)[\s\S]*?renderIdentityFooter\(\)/);
  assert.match(html, /window\.render=function\(\)[\s\S]*?renderIdentityFooter\(\)/);
});

test('version advances for teacher identity update', () => {
  assert.match(gradle, /versionCode 398/);
  assert.match(gradle, /versionName '3\.8\.17'/);
  assert.match(html, /<meta name="app-version" content="3\.8\.17">/);
});
''', encoding="utf-8")
