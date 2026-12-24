# Sources and licences of the film music

The composition is made for this game and uses its own tune. Everything you hear is either a CC0 recording (real instruments, sea, wind) or calculated by the scripts here. No other music was used.

| What | Source | Licence |
|---|---|---|
| Strings (violins, violas, cellos, double bass, also tremolo and pizzicato), flute, horn | VSCO 2 Community Edition, https://github.com/sgossner/VSCO-2-CE (commit 4403009) by Versilian Studios / Sam Gossner and Ivy Audio / Simon Dalzell | CC0 1.0 (`smp/vsco/LICENSE`) |
| Harp, glockenspiel, frame drum, bass drum, suspended cymbal, mark tree, wood blocks (tuned down: castanets), alto recorder (breath of the flute) | Versilian Community Sample Library, https://github.com/sgossner/VCSL (commit c1ea7bc) by Versilian Studios LLC | CC0 1.0 (`smp/vcsl/LICENSE`) |
| Guitar | Spanish classical guitar, https://github.com/freepats/spanish-classical-guitar (commit 6f4eb1b), recorded for the FreePats project | CC0 1.0 (`smp/guitar/LICENSE`) |
| Sea and wind (quiet bed) | the field recordings already used in the game (`amb_waves.mp3`, `amb_wind.mp3`) by SecureSubset and felix.blume, Freesound, see CREDITS.txt of the game | CC0 |
| Quill, lantern handle, gull, the dog's breath, cloth, the room (reverb) | own work, calculated in `src/sounds.py` and `src/engine.py` | own |

CC0 asks for nothing. Versilian Studios politely ask for a credit and a link to the VSCO: CE homepage. Suggested line for the credits of the game:

> Film music: own composition. Instruments: VSCO 2 CE and VCSL by Versilian Studios (Sam Gossner) and Ivy Audio (Simon Dalzell), Spanish classical guitar by FreePats, all CC0.

The recordings themselves are not in the repository: `fetch_samples.py` gets them at the commits above. `samples_used.txt` lists the 121 that sound, `samples.sha256` holds the checksums of all 690 that were measured.
