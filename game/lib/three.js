// three.js, the 3D engine. Every file of the game takes it from here, so its address and its version stand in this one place. The version has to stay as it is: gfx/core.js changes parts of three.js (docs/page.md)
// The usual way would be an import map in index.html. It does not work everywhere: claude.ai asks for a module of its own before the page is read, and from then on Chrome up to 132, Firefox up to 161 and Safari up to 18.3 refuse such a map
export * from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
