// The three places inland: the Punic ruins, the spring in the pine wood, the orchard with its water wheel.
// Each one is a file here (what there is to do) and a file in gfx/ (how it looks). Where they are stands in INLAND in gfx/terrain.js.
// A place exports an object with any of these; quests.js calls them with `api`, its own tools (see `const api` there):
//   quests(api)                 list of quests, same form as QUESTS in quests.js
//   build(api)                  once, when the world is built: things, spots, walls. api.also(person, { item: f }) lets somebody take an item
//   talk(api, npc, ask, line)   lines for 'tomeu', 'pepa', 'bruno': ask(quest, key, Name), line(condition, key, action)
//   refresh(api)                things appear or vanish by what is saved
//   update(dt, time, api)       every frame
import { ruins } from './ruins.js';
import { spring } from './spring.js';
import { orchard } from './orchard.js';
export const INLAND_PLACES = [ruins, spring, orchard];
