import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';

// Fresh browser context: only the built-in demo and the generated bracket are filmed.
const where=path.resolve(process.env.FILM_DIR??'dist/film','takes');
await fs.mkdir(where,{recursive:true});
const sampleURL=process.env.FILM_APP_URL??'http://127.0.0.1:5173/';
const w=1440,h=900,dpr=1.25;
const records={size:[w,h],dpr,takes:{}};

// An original, small Y-up GLB with three named sub-assemblies. Dimensions are metres.
class Reader extends EventTarget {
  readAsArrayBuffer(blob){blob.arrayBuffer().then(array=>{this.result=array;this.onloadend?.();});}
}
globalThis.FileReader??=Reader;
function bracket(){
  const scene=new T.Scene(); scene.name='Field kit';
  const metal=new T.MeshStandardMaterial({color:0x398388,metalness:.2,roughness:.44});
  const fastener=new T.MeshStandardMaterial({color:0xa2c0c5,metalness:.28,roughness:.38});
  const plastic=new T.MeshStandardMaterial({color:0xe19d52,metalness:.02,roughness:.44});
  const dark=new T.MeshStandardMaterial({color:0x253942,metalness:.06,roughness:.62});
  const n=0.001;
  function profile(coords,holes=[]){
    const s=new T.Shape();coords.forEach(([x,y],i)=>i?s.lineTo(n*x,n*y):s.moveTo(n*x,n*y));s.closePath();
    for(const [x,y,r] of holes){const p=new T.Path();p.absarc(n*x,n*y,n*r,0,Math.PI*2,true);s.holes.push(p);}return s;
  }
  function extrude(shape,thickness,materials){return new T.Mesh(new T.ExtrudeGeometry(shape,{depth:thickness*n,bevelEnabled:false,curveSegments:18}),materials);}
  const body=new T.Group(); body.name='Bracket body';scene.add(body);
  const base=extrude(profile([[-40,-28],[40,-28],[45,-23],[45,23],[40,28],[-40,28],[-45,23],[-45,-23]], [[-34,-18,3.1],[34,-18,3.1],[-34,18,3.1],[34,18,3.1]]),4,metal);
  base.rotation.x=-Math.PI/2;body.add(base);
  const wall=extrude(profile([[-40,4],[40,4],[40,34],[35,39],[-35,39],[-40,34]],[[-29,23,3], [29,23,3],[-11,23,3],[11,23,3]]),4,metal);
  wall.position.z=-.027;body.add(wall);
  for(const x of [-32,32]){
    const gusset=extrude(profile([[-22,4],[16,4],[16,27],[10,27]]),3,metal);
    gusset.rotation.y=Math.PI/2;gusset.position.set(x*n,0,-.006);body.add(gusset);
  }
  const sensor=new T.Group(); sensor.name='Sensor module';scene.add(sensor);
  const chip=new T.Mesh(new T.BoxGeometry(.036,.023,.009),plastic); chip.position.set(0,.023,-.015);sensor.add(chip);
  const inner=new T.Mesh(new T.BoxGeometry(.024,.014,.003),dark);inner.position.set(0,.023,-.0091);sensor.add(inner);
  const window=new T.Mesh(new T.BoxGeometry(.009,.006,.0016),plastic);window.position.set(0,.023,-.0067);sensor.add(window);
  const screws=new T.Group();screws.name='Steel fasteners';scene.add(screws);
  for(const x of [-29,29]){
    const cap=new T.Mesh(new T.CylinderGeometry(.0044,.0044,.003,6),fastener);cap.rotation.x=Math.PI/2;cap.position.set(x*n,.023,-.021);screws.add(cap);
  }
  return scene;
}
const fixture=Buffer.from(await new GLTFExporter().parseAsync(bracket(),{binary:true}));
await fs.writeFile(path.join(where, 'sensor-bracket.glb'), fixture);
const browser=await chromium.launch({
  executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,
  args:['--no-zygote','--single-process','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-timer-throttling'],
});
const page=await browser.newPage({viewport:{width:w,height:h},deviceScaleFactor:dpr,reducedMotion:'reduce',acceptDownloads:true});
page.setDefaultTimeout(13000);
const errors=[];
page.on('pageerror',error=>errors.push(error.message));
page.on('console',message=>{if(message.type()==='error')console.log(`Browser: ${message.text()}`);});
const btn=(name,scope=page)=>scope.getByRole('button',{name,exact:typeof name==='string'});
const dial=(name)=>page.getByRole('dialog',{name});
const ready=()=>page.locator('.model-stage[data-ready=true]').waitFor();
let cursor;
const center=(box)=>[box.x+box.width*.5,box.y+box.height*.5];
const round=(n)=>Math.round(n*10)/10;
async function move(x,y){cursor=[round(x),round(y)];await page.mouse.move(x,y);}
async function over(locator){await locator.scrollIntoViewIfNeeded();const box=await locator.boundingBox();assert.ok(box,`Not visible: ${locator}`);await move(...center(box));}
async function click(locator){await over(locator);await page.mouse.click(...cursor);}
const settle=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
async function region(locator){if(!await locator.count())return null;const rect=await locator.first().boundingBox();return rect&&[rect.x,rect.y,rect.width,rect.height].map(round);}
async function pieces(){
  return {
    stage:await region(page.locator('.model-stage')),
    inspector:await region(page.locator('.inspector-pane')),
    tree:await region(page.locator('.tree-pane')),
    dialog:await region(page.locator('dialog[open]')),
    console:await region(page.locator('.console')),
    measurement:await region(page.getByRole('region',{name:'Measurement evidence'})),
    pending:await region(pending()),
    savedViews:await region(page.getByRole('region',{name:'Saved views'})),
    savedToast:await region(page.getByText('Review saved to this project.',{exact:true})),
    prompt:await region(page.getByRole('textbox',{name:'Command or ask Orion'})),
  };
}
async function snap(name,index){
  await settle();
  const jpeg=await page.screenshot({type:'jpeg',quality:96,scale:'device',timeout:13000});
  const file=index===undefined?`${name}.jpg`:`${name}/${String(index).padStart(4,'0')}.jpg`;
  await fs.writeFile(path.join(where,file),jpeg);
  records.takes[name].frames.push({file,cursor:cursor?cursor.map(round):null});
}
async function take(name,count,act, options={}){
  if(count>1)await fs.mkdir(path.join(where,name),{recursive:true});
  records.takes[name]={frames:[],regions:await pieces(),...options};
  const at=Date.now();
  for(let frame=0;frame<count;frame++){
    await act?.(frame,frame/Math.max(count-1,1));
    await snap(name,count===1?undefined:frame);
  }
  if(count===1)records.takes[name].regions=await pieces();
  await fs.writeFile(path.join(where,'takes.json'),JSON.stringify(records,null,2));
  console.log(`${name} · ${count} frame${count===1?'':'s'} · ${((Date.now()-at)/1000).toFixed(2)}s`);
}
const still=(name)=>take(name,1);
async function orbit(name,count,xspan,yspan){
  const rect=await page.locator('.model-stage').boundingBox();
  const x=rect.x+rect.width*.51,y=rect.y+rect.height*.47;
  await move(x,y);await page.mouse.down();
  try{await take(name,count,(_,t)=>move(x+xspan*t,y+yspan*Math.sin(t*Math.PI*.8)),{motion:'orbit'});}
  finally{await page.mouse.up();}
}
const smooth=x=>x*x*(3-2*x);
async function range(name,label,from,to,frames){
  const loc=page.getByRole('slider',{name:label,exact:true});
  const el=await loc.elementHandle();const box=await loc.boundingBox();
  const min=+await loc.getAttribute('min'),max=+await loc.getAttribute('max'),step=+await loc.getAttribute('step');
  assert.ok(el&&box);
  await take(name,frames,async(_,t)=>{
    const value=Math.round((from+(to-from)*smooth(t))/step)*step;
    await move(box.x+7+(box.width-14)*(value-min)/(max-min),box.y+box.height/2);
    await el.evaluate((input,value)=>{
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,String(value));
      input.dispatchEvent(new Event('input',{bubbles:true}));
      input.dispatchEvent(new Event('change',{bubbles:true}));
    },value);
  },{motion:'control'});
}
function pending(){return page.getByRole('region',{name:'Pending review'});}
async function command(text){
  const field=page.getByRole('textbox',{name:'Command or ask Orion'});
  await field.fill(text);await field.press('Enter');
}
try{
  await page.goto(sampleURL);await ready();await page.evaluate(()=>document.fonts.ready);
  await page.getByRole('region',{name:'Measurement evidence'}).getByText('+2.0 mm',{exact:true}).waitFor();
  await still('wide');
  await orbit('hook-orbit',181,73,16);
  await orbit('workspace-orbit',121,-26,-10);
  await click(btn('Switch project'));await click(btn('New project'));
  await page.getByRole('textbox',{name:'Project name'}).fill('Field kit');
  await click(btn('Create project'));
  await page.getByRole('heading',{name:'Drop a model here'}).waitFor();
  await still('empty');
  const dt=await page.evaluateHandle((b64)=>{
    const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
    const data=new DataTransfer();data.items.add(new File([bytes],'sensor-bracket.glb',{type:'model/gltf-binary'}));return data;
  },fixture.toString('base64'));
  const stage=page.locator('.model-stage');
  await stage.dispatchEvent('dragenter',{dataTransfer:dt});await stage.dispatchEvent('dragover',{dataTransfer:dt});
  await move(700,415);await still('drag');
  await stage.dispatchEvent('drop',{dataTransfer:dt});await dt.dispose();
  const imp=dial('Import 3D model');await imp.waitFor();await imp.getByRole('textbox',{name:'Asset name'}).fill('Sensor bracket');
  await over(btn('Import model',imp));await still('import-dialog');
  await click(btn('Import model',imp));await page.getByRole('heading',{name:'Sensor bracket',exact:true}).waitFor();await ready();
  await click(btn('Confirm scale'));await dial('Verify source scale').waitFor();
  await over(btn('Confirm scale',dial('Verify source scale')));await still('scale-dialog');
  await click(btn('Confirm scale',dial('Verify source scale')));
  await page.getByRole('heading',{name:'Sensor bracket',exact:true}).waitFor();
  await still('imported');await orbit('import-orbit',72,-77,20);

  await click(btn('Switch project'));await click(btn('Bench enclosure'));
  await ready();await click(btn('Discard',pending()));
  await click(btn('Assembly check'));await ready();
  await command('explode 0');
  await click(btn('Mount plate'));await still('part-select');
  await click(btn('Explode assembly'));
  await range('pull-apart','Explode offset',0,18,45);
  assert.match(await btn('Explode assembly').innerText(),/18 mm/);
  await click(btn('Done'));await still('exploded');
  await click(btn('Section plane'));
  await page.getByRole('checkbox',{name:'Enable section'}).check();
  await range('section','Section offset',100,2,43);
  await click(btn('Done'));await still('sectioned');
  await click(btn('Section plane'));await page.getByRole('checkbox',{name:'Enable section'}).uncheck();await click(btn('Done'));

  await over(btn('Pin r06 baseline'));await still('pin-baseline');
  await click(btn('Pin r06 baseline'));await ready();
  await click(btn('Baseline comparison'));
  await over(btn('Side by side'));await still('baseline-menu');await click(btn('Side by side'));
  await page.locator('.model-stage[data-comparison=split]').waitFor();await ready();await still('split');
  await orbit('split-orbit',110,24,-6);
  await over(btn('Open evidence M-014'));await still('evidence-trigger');
  await click(btn('Open evidence M-014'));await dial('Hole spacing').waitFor();await still('evidence-dialog');
  await click(btn('Close',dial('Hole spacing')));
  await click(btn('Baseline comparison'));await click(btn('Overlay shared origin'));await ready();
  await click(btn('Fit selection'));
  const line=page.getByRole('textbox',{name:'Command or ask Orion'});
  await click(line);
  const intent='Compare these revisions and prepare a review view.';
  await take('type',intent.length+1,async(i)=>{
    if(i)await line.pressSequentially(intent.slice(i-1,i));
  },{motion:'type'});
  assert.equal(await line.inputValue(),intent);
  await line.press('Enter');await pending().waitFor();await still('staged');
  await over(btn(/Save review/,pending()));await still('approve');
  await click(btn(/Save review/,pending()));
  await page.getByText('Review saved to this project.',{exact:true}).waitFor();
  await still('saved');
  await click(btn('Overview'));await ready();await still('other-view');
  await page.reload();await ready();await over(btn('Hole spacing'));await still('after-reload');
  await click(btn('Hole spacing'));await ready();
  await page.getByRole('region',{name:'Measurement evidence'}).getByText('+2.0 mm',{exact:true}).waitFor();
  await still('reopened');
  await click(btn('Export current review'));await dial('Export inspection').waitFor();
  await over(btn(/Viewport PNG/,dial('Export inspection')));await still('export-dialog');
  const png=page.waitForEvent('download');await click(btn(/Viewport PNG/,dial('Export inspection')));
  const exported=await png;await exported.saveAs(path.join(where,'mount-plate-viewport.png'));
  await click(btn('Done',dial('Export inspection')));
  const centerStage=center(await stage.boundingBox());
  await move(...centerStage);await page.mouse.wheel(0,206);await settle();
  await orbit('end-orbit',119,-46,-9);
  assert.deepEqual(errors,[]);
  console.log(`Captured ${Object.keys(records.takes).length} takes, imported original GLB, saved/reloaded proof, exported ${exported.suggestedFilename()}.`);
} catch(error){
  console.error(error);await page.screenshot({path:path.join(where,'capture-error.png')}).catch(()=>{});process.exitCode=1;
} finally {await browser.close();}
