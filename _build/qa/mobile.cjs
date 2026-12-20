const { chromium, devices }=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
const base=process.env.QA_BASE||'https://www.versoaltoyouthsports.com/';
const reg='https://forms.fillout.com/t/osyju2Cwhzus';
const interest='https://docs.google.com/forms/d/1PZcpAY_OP1VVB4GeXCgl2Py-XU9SOIxdt931PGv9zgM/viewform';
fs.mkdirSync('qa-screenshots',{recursive:true});
(async()=>{
const browser=await chromium.launch({headless:true});
try{
 for(const device of ['iPhone 13','Pixel 7']){
   const context=await browser.newContext({...devices[device],timezoneId:'America/Phoenix',reducedMotion:'reduce'});
   const page=await context.newPage();
   await page.clock.install({time:new Date('2026-12-31T12:00:00-07:00')});
   let errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('https://forms.fillout.com/**',r=>r.abort());
   await page.route('https://docs.google.com/forms/**',r=>r.abort());
   const deviceName=device.replace(/ /g,'-');
   async function layout(name){
     await page.locator('h1').first().waitFor({state:'visible'});
     const data=await page.evaluate(()=>({viewport:document.documentElement.clientWidth,width:document.documentElement.scrollWidth,body:document.body.scrollWidth,h1:document.querySelector('h1').getBoundingClientRect().width,menu:document.querySelector('#burger')?.getBoundingClientRect().width}));
     assert(data.width<=data.viewport+2&&data.body<=data.viewport+2,'Horizontal overflow: '+JSON.stringify(data));
     assert(data.h1>0&&data.h1<=data.viewport+2,'Heading overflow');
     assert(data.menu>=40,'Menu target too small');
     console.log('PASS '+device+' '+name+' layout '+JSON.stringify(data));
     await page.screenshot({path:'qa-screenshots/'+deviceName+'-'+name+'.png',animations:'disabled'});
   }
   await page.goto(base,{waitUntil:'domcontentloaded'});await layout('home');
   const burger=page.locator('#burger');
   assert(await burger.isVisible());await burger.tap();
   await page.locator('body.menu-open').waitFor();
   const menu=page.locator('#mobileMenu');const cta=menu.locator('[data-soccer-registration]');
   assert.equal(await burger.getAttribute('aria-expanded'),'true');
   assert.equal(await cta.getAttribute('href'),interest);
   await menu.getByRole('button',{name:'Show Sports pages'}).tap();
   const soccer=menu.getByRole('link',{name:/soccer/i}).filter({hasNotText:/registration/i}).first();
   await soccer.waitFor({state:'visible'});
   await page.screenshot({path:'qa-screenshots/'+deviceName+'-menu.png',animations:'disabled'});
   console.log('PASS '+device+' mobile menu and sports expansion, prelaunch interest link');
   await soccer.tap();await page.waitForURL(/\/sports\/soccer\//);
   await layout('soccer');
   await page.clock.setFixedTime(new Date('2027-01-01T00:00:01-07:00'));
   await page.clock.fastForward(1200);
   for(const a of await page.locator('a[data-soccer-registration]').all())assert.equal(await a.getAttribute('href'),reg);
   assert.match(await page.locator('[data-soccer-status]').innerText(),/open.*100/i);
   await page.clock.setFixedTime(new Date('2027-01-25T00:00:01-07:00'));await page.clock.fastForward(1200);
   assert.match(await page.locator('[data-soccer-status]').innerText(),/120/);
   await page.clock.setFixedTime(new Date('2027-03-02T00:00:01-07:00'));await page.clock.fastForward(1200);
   for(const a of await page.locator('a[data-soccer-registration]').all())assert.equal(await a.getAttribute('href'),interest);
   assert.match(await page.locator('[data-soccer-status]').innerText(),/closed/i);
   console.log('PASS '+device+' registration open, rate change, close (simulated Arizona dates, no forms submitted)');
   await page.getByRole('link',{name:'parent waiver',exact:true}).tap();await page.waitForURL(/\/policies\/waiver\//);await layout('waiver');
   assert.deepEqual(errors,[],'Page JavaScript errors');
   await context.close();
 }
}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
