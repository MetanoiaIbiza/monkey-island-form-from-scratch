// node g_play.js <en|es> <1|2|3|4|5>     the whole game in five parts, each part goes on from the saved game of the one before
// en = touch, typed names with html in them, goat solved with the ball · es = keyboard and mouse, default names, goat solved with the biscuit
const { robot } = require('./g_robot.js'), { log, outDir } = require('./g_lib.js'), fs = require('fs'); const [lang = 'en', part = '1'] = process.argv.slice(2), dir = outDir('state');
const en = lang === 'en', file = n => `${dir}/${lang}_${n}.json`, YOU = '<u>Zoë & Co</u>', DOG = '<s>"Bo"</s> 🐕';
(async () => {
  const from = part > 1 ? JSON.parse(fs.readFileSync(file(part - 1))) : {}, R = await robot({ lang, touch: en, name: `playthrough ${lang} part ${part}`, save: from.save, profile: from.profile }), { B, ev, p } = R; log('loaded');
  const goal = async (k, w) => B.is(await R.goal() === k, `goal is "${k}" ${w || ''}`, await R.state());
  const dogHere = async w => B.is(await ev(() => Math.hypot(__g.dog.root.position.x - __g.player.root.position.x, __g.dog.root.position.z - __g.player.root.position.z) < 9 && (__g.dog.root.parent === __g.active)), 'the dog is with the player ' + w, await R.state());
  const page = async k => { await R.verb('page_' + k, 'take'); B.is(await R.f('pg_' + k), 'page found: ' + k); await R.close(); };
  if (part === '1') {
    B.is(await p.isHidden('#mContinue'), 'no "Continue" without a saved game');
    if (en) { // the names are typed like a person would
      await R.tap('#title [data-open="duo"]'); await R.tap('#dYou'); await p.keyboard.type(YOU); await R.tap('#dDog'); await p.fill('#dDog', ''); await p.keyboard.type(DOG); await R.tap('#duo label:has([value="gala"])'); await R.tap('#duo label:has([value="black"])'); await R.tap('#duo label:has([value="bow"])'); await R.tap('#duo [data-back]');
      B.is(await p.isVisible('#title'), 'back on the title');
    }
    await R.tap('#mNew'); await R.until(() => __g.STATE === 'play', null, 'the game to start'); log('started'); await dogHere('in the first second');
    B.is((await R.text()).includes('1712'), 'first card'); await R.hear(); await R.close(); await goal('meet');
    await R.verb('tomeu', 'talk'); if (en) { B.is(/jacket|white|gala|cloth|fine|laund/i.test(await R.text()), 'Tomeu says something about the white jacket', await R.text()); await R.hear(1); }
    await R.say('D.t1'); await R.hear(1); await R.say('D.t2'); await R.hear(1); await R.say('D.t3'); await R.hear(1); if (en) { await R.say('D.t5'); B.is(await R.f('askedDog'), 'Tomeu tells about the chest'); await R.hear(1); } await R.say('D.t4'); await R.close(); await goal('drift'); log('Tomeu done');
    await R.verb('drift', 'look'); await R.verb('drift', 'take'); B.is(await R.has('driftwood'), 'driftwood taken'); await goal('door');
    await R.verb('shell', 'take'); B.is(await R.has('shell'), 'shell taken'); await page('beach'); log('beach done');
    await R.verb('pepa', 'talk'); if (en) await R.hear(1); await R.say('D.p1'); await R.hear(1); await R.say('D.p2'); await R.hear(1); if (!en) { await R.say('D.p5'); B.is(await R.f('askedDog'), 'Pepa tells about the chest'); await R.hear(1); } await R.say('D.p3'); await R.hear(1); await R.say('D.p4'); await R.close();
    await R.verb('jar', 'take'); B.is(await R.has('biscuit'), 'biscuit taken'); await R.verb('keyhook', 'take'); B.is(await R.has('key'), 'key taken'); await page('bar'); await dogHere('at the bar'); log('bar done');
  }
  if (part === '2') {
    await R.tap('#mContinue'); await R.close(); await goal('door');
    if (en) { await R.verb('chest', 'look'); await R.use('key', 'chest'); B.is(await R.f('free') && !await R.has('key'), 'chest is open, key is gone', await R.state()); await R.until(() => __g.duo.ball.visible, null, 'the ball to appear'); await R.close(); await R.until(() => __g.duo.mode === 'follow', null, 'the dog to finish with the ball'); await R.verb('chest', 'look'); log('chest done'); }
    await R.verb('post', 'look'); await R.travel(-139, 6, 1); await R.frames(10);
    if (en) { B.is(!await R.f('goatJoke'), 'no hiding when he has the ball'); await R.close(); }
    await R.use('driftwood', 'door'); B.is(await R.f('door'), 'door is open'); await R.close(); await goal('oar'); await R.verb('oar', 'take'); B.is(await R.has('oar'), 'oar taken'); await page('tower'); await dogHere('at the tower'); log('tower done');
    if (en) { if (!await R.f('goat')) await R.travel(-138, .5, .8); await R.until(() => __g.F.goat, null, 'the dog to solve the goat with the ball'); B.is(await R.has('biscuit'), 'the biscuit was not needed'); await R.close(); }
    else { await R.travel(-138, .5, .8); await R.until(() => __g.F.goatJoke, null, 'the dog to hide'); await R.close(); await R.use('biscuit', 'goat'); B.is(await R.f('goat') && !await R.has('biscuit'), 'goat follows the biscuit'); await R.close(); }
    await R.until(() => !__g.goatWay, null, 'the goat to trot away'); await R.verb('rose', 'take'); B.is(await R.has('rosemary'), 'rosemary taken'); log('goat done');
  }
  if (part === '3') {
    await R.tap('#mContinue'); await R.close(); await goal('giveOar'); await R.verb('bruno', 'talk'); if (en) { B.is(/canvas/i.test(await R.text()), 'Bruno says something about the white jacket', await R.text()); await R.hear(1); } await R.say('D.b1'); await R.hear(1); await R.say('D.b2'); await R.hear(1); await R.say('D.b3'); await R.hear(1); await R.say('D.b4'); await R.close(); await R.use('shell', 'bruno'); B.is(await R.has('line'), 'fishing line', { said: await R.text(), sel: await ev(() => __g.sel), ...await R.state() }); await page('quarry'); await R.verb('easel', 'look'); await R.close(); await dogHere('at the quarry'); log('quarry done');
    await R.tap('#mapbtn'); await R.tap(`${en ? '#plist' : '#pins'} [data-place="beach"]`); await R.settle(); B.is(await ev(() => __g.placeKey()) === 'beach', 'fast travel to the beach'); await dogHere('after the fast travel'); await R.close();
    if (!en) { await R.travel(-117, 21, 1); await R.use('key', 'chest'); B.is(await R.f('free'), 'chest opened later'); await R.close(); await R.until(() => __g.duo.mode === 'follow', null, 'the dog to finish with the ball'); await R.travel(20, 6, 2); }
    for (let n = 0; n < 4 && !await R.has('fish'); n++) {
      if (!await R.has('mussel')) await R.verb('pool', 'take'); await R.close(); await R.travel(2, 1.2, .8); await R.tap('#inv [data-k="line"]'); await R.close(); await ev(() => { __g.cam.yaw = 0; __g.cam.pitch = .32; __g.snapCamera(); }); await R.seconds(2.5);
      // tap the water in front of the feet
      const at = await ev(() => { __g.camera.updateMatrixWorld(); const v = new __g.THREE.Vector3(__g.player.root.position.x, 0, -9).project(__g.camera); return [(v.x * .5 + .5) * innerWidth, (-v.y * .5 + .5) * innerHeight]; }); en ? await p.touchscreen.tap(...at) : await p.mouse.click(...at);
      if (!await R.until(() => document.querySelector('#fn'), null, 'the fishing game')) break; const box = await p.locator('#reel').boundingBox(); await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      for (let i = 0; i < 9 && await p.isVisible('#reel'); i++) { await p.waitForFunction(() => { const n = document.querySelector('#fn'), z = document.querySelector('#fz'); if (!n) return true; const x = parseFloat(n.style.left), a = parseFloat(z.style.left), w = parseFloat(z.style.width), was = window.__x ?? x; window.__x = x; return Math.abs(x - was) < 6 && x > a + w * .15 && x < a + w * .7 && Math.abs(x - a - w / 2) < Math.abs(was - a - w / 2) + .01; }, null, { polling: 5, timeout: 9000 }); await p.mouse.down(); await p.mouse.up(); await p.waitForTimeout(120); }
      log('fishing try', n + 1, await R.has('fish')); await R.close();
    }
    B.is(await R.has('fish'), 'fish caught'); await R.travel(60, 9, 2);
  }
  if (part === '4') {
    await R.tap('#mContinue'); await R.close(); await R.use('rosemary', 'pepa'); B.is(await R.f('gaveRose'), 'Pepa has the rosemary'); await R.use('fish', 'pepa'); B.is(await R.has('lantern'), 'lantern'); if (!en) { await R.talk('pepa'); await R.say('D.p5'); B.is((await R.text()).length > 20, 'Pepa about the open chest'); await R.hear(1); await R.say('D.p4'); } log('bar done');
    await R.use('oar', 'tomeu'); B.is(await R.f('oarGiven'), 'oar given'); await R.use('lantern', 'tomeu'); B.is(await R.f('lanternGiven'), 'lantern given'); await R.hear(2);
    // the crossing itself has its own test (n_trip.js); here it is skipped the way a player would: pause, or the button on the screen
    await R.until(() => __g.active === __g.cave || (__g.trip.active && __g.STATE === 'sail'), null, 'the crossing to start', 20000); await ev(() => { window.__sailed = !!__g.trip.active; });
    if (await ev(() => __g.trip.active && __g.active !== __g.cave)) { await R.seconds(3); await R.skipTrip(); }
    await R.until(() => __g.active === __g.cave && __g.STATE === 'play' && !__g.busy, null, 'the cave', 20000); await R.frames(10); log('crossing', await ev(() => window.__sailed) ? 'started and skipped' : 'is still the empty version'); await dogHere('in the cave'); await goal('cave1', 'after the crossing');
  }
  if (part === '5') {
    await R.tap('#mContinue'); await R.settle(); B.is(await ev(() => __g.active === __g.cave), 'continue in the cave'); await R.close(); await dogHere('in the cave'); await goal('cave1'); await R.verb('ctomeu', 'talk');
    await R.use('lantern', 'niche'); B.is(await R.f('lit'), 'light'); await goal('cave2'); await page('cave'); await R.go('niche');
    // the four stones are pressed on the picture of the wall
    const stone = async id => {
      await R.close(); if (await ev(() => __g.player.root.position.z) < -2.2) await R.walk(1.2, -.6, .5);
      // like a person: turn the view until the stone lies free, not under the stick or a button
      let at = null; for (const turn of [0, .25, -.25, .5, -.5, .75, -.75]) { await ev(y => { __g.cam.yaw = y; __g.cam.pitch = .12; __g.cam.dist = 5; __g.snapCamera(); }, turn); await R.frames(25); at = await ev(id => { const v = new __g.THREE.Vector3(); __g.camera.updateMatrixWorld(); __g.CAVE.stones[id].getWorldPosition(v); v.project(__g.camera); const x = (v.x * .5 + .5) * innerWidth, y = (-v.y * .5 + .5) * innerHeight, e = document.elementFromPoint(x, y), h = e && e.id === 'c' ? __g.pickAt(x, y) : null; return [x, y, !!(h && h.spot && h.spot.id.includes(id)) || (e && e.id === 'c' && !h ? 'nothing there' : e ? e.id || e.className || e.tagName : 'outside') + (h && h.spot ? ' ' + h.spot.id : '')]; }, id); if (at[2] === true) break; }
      if (at[2] !== true) log('   stone', id, 'is covered by', at[2]); en ? await p.touchscreen.tap(at[0], at[1]) : await p.mouse.click(at[0], at[1]); await R.frames(4); await R.until(() => !document.querySelector('#sheet').hidden, null, 'an answer of the stone ' + id);
    };
    await stone('moon'); B.is(await ev(() => __g.S.seq.length) === 0, 'wrong stone starts again'); for (const s of ['sun', 'wave', 'moon']) await stone(s); B.is(await R.f('open'), 'the wall opens', await R.state()); await R.close(); await goal('cave3'); log('stones done');
    await R.verb('keeper', 'talk'); const cards = []; for (let i = 0; i < 6 && await p.isVisible('#msg .cont:not([data-auto])'); i++) { cards.push(await R.text()); await R.hear(1); } B.is(cards.length === 3, 'the Keeper says three things (glasses are on)', cards); await R.say('S.riddleA1'); await R.hear(1); await R.say('S.riddleA2'); await R.hear(1);
    await R.until(() => !document.querySelector('#end').hidden, null, 'the ending', 30000); const end = await ev(() => ({ title: document.querySelector('#endTitle').textContent, all: document.querySelector('#end').innerText, view: document.querySelector('#endView').getBoundingClientRect().toJSON(), still: document.querySelector('#endView').classList.contains('still'), stage: __g.duo.stage.mode })); log('end card:', end.title); B.is(end.stage === 'end' && !end.still && end.view.height > 120, 'live picture of the two', end.view);
    B.is(await ev(() => ['beach', 'bar', 'tower', 'quarry', 'cave'].every(k => __g.F['pg_' + k])), 'all five pages'); if (en) B.is(end.all.includes(YOU) && end.all.includes(DOG), 'typed names in the ending', end.all.slice(0, 500)); else B.is(end.all.includes('Ferrer') && end.all.includes('Happy'), 'default names in the ending');
    const kept = await ev(() => Object.keys(__g.F).length); await R.tap('#again'); B.is(await p.isVisible('#confirm'), 'a new voyage asks first'); await R.tap('#confirm [data-back]'); B.is(await p.isVisible('#end') && await ev(() => Object.keys(__g.F).length) === kept, 'No leads back to the ending, nothing is lost');
    await R.tap('#endBack'); await R.until(() => __g.STATE === 'play' && !__g.busy, null, 'back on the island'); await R.close(); await goal('free', 'after the ending'); B.is(await ev(() => __g.active === __g.world && !!__g.F.open) && await ev(() => Object.keys(__g.F).length) >= kept, 'the story is kept'); await dogHere('after the ending');
    await R.tap('#menubtn'); await R.tap('#pMain'); await R.tap('#mNew'); await R.tap('#cYes'); await R.until(() => __g.STATE === 'play', null, 'a new voyage'); await goal('meet', 'after the reset'); B.is(await ev(() => !__g.S.inv.length && !__g.F.free && __g.active === __g.world), 'everything is reset'); await dogHere('after the reset');
  }
  if (en) B.is(await ev(() => !document.querySelector('u, s')), 'names never become html');
  await R.close(); fs.writeFileSync(file(part), JSON.stringify(await R.storage())); await R.finish(); fs.writeFileSync(`${dir}/texts_${lang}_${part}.txt`, R.texts.join('\n'));
})().catch(e => { console.log('FAILED', e.stack.slice(0, 1500)); process.exit(1); });
