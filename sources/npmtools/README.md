# The packers

Small Node.js programs that turn models into the files the game loads: one `*.gltf.json` with the geometry inside (compressed with meshoptimizer) and WebP pictures next to it. The other folders of `sources` use them.

```
cd sources/npmtools
npm ci                  # once; needs Node.js 22.15 or newer. 55 MB in node_modules
```

| Program | What it does |
|---|---|
| `pack.mjs <in.gltf> <folder> <name> <ratio> <error> [mats.json]` | packs a model from Blender for the game. `ratio` 1 keeps all triangles. `mats.json` holds the settings of the materials and the sizes of the pictures |
| `lod.mjs <in.gltf.json> <out.gltf.json> <ratio> <error> [flags]` | makes a lighter version of a packed model with fewer triangles |
| `plain.mjs <in.gltf.json> <folder> <name>` | unpacks a model of the game into `.gltf`, `.bin` and pictures that Blender can open |
| `compare.mjs <a.gltf.json> <b.gltf.json>` | says whether two packed models are the same, and if not, what differs |

`package-lock.json` holds the exact versions: glTF Transform 4.5.1, gltfpack 1.3.0, meshoptimizer 1.3.0 (all MIT) and sharp 0.35.6 (Apache-2.0; it brings libvips, LGPL-3.0-or-later).
