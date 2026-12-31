// Adds the words of a place to those of the game: deep(TXT.en, { L: { … }, items: { … }, Q: { … }, QS: { … }, DQ: { … } }), and the same for TXT.es. How the words are ordered stands at the top of docs/code.md
import { TXT } from '../story.js';
export { TXT };
export const deep = (a, b) => { for (const k in b) { const v = b[k]; if (v && typeof v === 'object' && !Array.isArray(v) && a[k] && typeof a[k] === 'object' && !Array.isArray(a[k])) deep(a[k], v); else a[k] = v; } return a; };
