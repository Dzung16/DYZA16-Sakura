# Ba Dinh V0.7 — replacement preflight
Read-only terrain survey. No map replacement yet.
Source: https://github.com/alberttheprince/FiveM-Golf/blob/main/client.lua (golfArea polygon, 42 points), community boundary, not native collision.
Candidate: GTA XY anchor (-1200,-35), rotate local model +140.5 degrees about Z.
Local footprint rectangles (minX,maxX,minY,maxY): [-183.5,183.5,-152,-15],[-91,91,-22,12],[-23,23,-30,30],[-100,100,3,11].
Grid search: full 367x183 rectangle did not fit tested candidates (best sampled margin -12.73m); revised modular envelope sampled margin +3.73m. Not a proof of exact boundary containment. Remove unused full-width rear foundation; move rear trees inward; no rescaling of main square.
Survey starts automatically within 110m per axis of (-1162,11). Visit the golf course in Story Mode, keep player nearby, do not install any V06 offshore or experimental replacement to affect samples. Wait for in-game completion notice, send scripts/DYZA16-BaDinh-V07-Terrain.csv. Remove survey DLL afterwards. CSV reports ground and water separately; missing samples are not treated as ground. Runtime compatibility on iOS unverified.
Original assets needed for replacement: x64l.rpf/levels/gta5/_cityw/beverly_01/bh1_43.rpf and beverly_metadata.rpf; active patch/hei equivalents, associated YBN, LOD, navmesh and road dependencies. Do not overwrite whole archives or delete original entities until actual resource bounds and dependencies inspected. Public references: https://forge.plebmasters.de/objects/bh1_43_golf_1b_o/ and https://gtahash.com/ymaps/AzXrSnjc.
