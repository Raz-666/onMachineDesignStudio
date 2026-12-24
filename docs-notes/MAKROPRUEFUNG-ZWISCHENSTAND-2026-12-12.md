# Isolierte Makroprüfung: offene Einzelbefunde

Gezielter Lauf `tools/macro_render_test.py`: 1894 von 2085 Prüfungen bestanden, 191 fehlgeschlagen. Diese Liste nennt die Fehlprüfungen; jede ist gegen Produktvertrag und Sicherheitsanforderungen zu prüfen. Kein Gesamt-CI-Nachweis. Das ausführliche temporäre Log liegt unter `.cache/arena-ci/macro-isolated5.log`.

```text
FAIL  RUN_PRINT_START full
FAIL  CANCEL full cleanup (R46)
FAIL  R223 _GEN_QUEUE_CLEAR CONFIRM: bumps the nonce (the watcher clears queue + keys + gen_busy)
FAIL  RUN PA smooth OFF -> no smooth
FAIL  R54 SOLID setter = stub hint
FAIL  R54 INNER accel setter = stub hint
FAIL  R54 IRONING accel setter = stub hint
FAIL  LCD labels <=16 chars incl. value
FAIL  R51 PRINT BUTTON while waiting: refused
FAIL  R52 CANCEL with encoder: encoder back on
FAIL  R59+R240/R250 LCD: the 16 feature activators live IN the Pre-Print submenus (File info keeps only the __acc info row) - the Live > Features twin is GONE, its job is done by the four quick lists
FAIL  R62 SET_LAYER_RANGE: start/end/floor/top/brim + nonce + beep
FAIL  R61 SET_LAYER_RANGE: invalid refused
FAIL  R143 SET_LAYER_RANGE: refuses while printing (audit F6) - no nonce bump, a clear notice instead
FAIL  R62 make_range: PRINT_START head + Z0.2 on the bed (no mid-air!)
FAIL  R62 plotter SVG: vector paths -> moves, colors grouped (c2 default keeps 2 darkest)
FAIL  R62 FORCE_END_PRINT: stops everything, heaters off, state clean
FAIL  R80 labels: long text GROWS the label (was: error) + stays readable
FAIL  R63 LABEL_GENERATE: bumps the nonce + announces
FAIL  R63/R83 SYS_SAVE_CONFIG: nothing pending + CONFIRM -> restart anyway
FAIL  R63 SYS_SAVE_CONFIG: pending + CONFIRM -> SAVE_CONFIG with warning first
FAIL  R63 SYS_SAVE_CONFIG: blocked during a print
FAIL  R64 bridge: file name + layer math (30mm top -> 152 layers)
FAIL  R64 RESONANCE_DIAGRAM: saves axis/mode + bumps the nonce
FAIL  R64 RESONANCE_DIAGRAM: only when idle
FAIL  R64 BRIDGE_TEST: bumps the nonce + announces
FAIL  R64 BRIDGE_TEST: only when idle
FAIL  R64 PLOT_TEXT: stores the file + bumps the nonce
FAIL  R64 PLOT_TEXT: paths rejected (basename only)
FAIL  R64 PLOT_STATUS: bumps the nonce
FAIL  R67 all 6371 menu templates render with mock printer (names+enable+gcode)
FAIL  R69 static gate: no bare VALUE=" (the shutdown class) in any cfg line
FAIL  R69 PLOT_TEXT with a space in FILE saves clean
FAIL  R74 _peek_file_info: parses every _FILE_INFO key (not just the old 14)
FAIL  R74 SET_LAYER_RANGE: END capped to the file layer count + says so
FAIL  R74 SET_LAYER_RANGE: shape + fill parameters persist
FAIL  R75/R84/R89 _PREVIEW card: 30 in-memory variables (name..pens + slicer/fw/vol/retract+status+moverate R235)
FAIL  R79 _SELECT_FILE: waiting -> latch and verify old reader before selecting (preheat stays)
FAIL  R79 _SELECT_FILE: idle -> selects the generated file (dialog asks anew)
FAIL  R79 _SELECT_FILE: printing -> never swaps under a running print
FAIL  R79 watcher: generator output follows gen_out (R109: _sel_line everywhere)
FAIL  R79/R83 _RUN_PRINT_START: absent feature overrides parked (IRONING)
FAIL  R79 APPLY_TYPE: parked feature does NOT apply (plain global branch)
FAIL  R80 labels: Garage! @6.0mm caps on 60x15 builds (was: ERROR x4)
FAIL  R83 make_range (R133f): 00_+V name, NEVER overwrites - every run bumps, version param retired, source never touched
FAIL  R85 FIX_FILE RETRACT: queues the selected file + nonce + start beep
FAIL  R85 FIX_FILE VOL: queues the volumetric conversion
FAIL  R216 FIX_FILE QUALITY: queues the golden-rule travel fix
FAIL  R216 FIX_FILE SPEED: queues direct ways + ironing skip
FAIL  R85 FIX_FILE: held dialog must be resolved before a fix is queued
FAIL  R85 FIX_FILE: blocked during a print
FAIL  R85 SET_LAYER_RANGE: 11 writes paced (~no disk burst)
FAIL  R86/R160 CABLE_TIE_GENERATE: valid -> nonce bump + creating (console = single shot, no arm needed)
FAIL  R86/R160 ANGLE_GENERATE: valid -> angle_nonce bump + creating
FAIL  R89 ties: file name 00_+_V01, TAG, PRINT_START, 6 exclude objects
FAIL  R86 angles: name + L-outline polygon (6 pts) + 2 plates + rib layers
FAIL  R86 flat: own file name + both halves share the SAME hole pattern
FAIL  R86.2 SET_LAYER_RANGE: 13 writes incl. holes, paced, no adjacency
FAIL  R86.2 SET_LAYER_RANGE: hole announce lines (E14/E27 hint, bridge-first)
FAIL  R86.2 SET_LAYER_RANGE: hole defaults 0 (no holes, unchanged path)
FAIL  R87/R169 LCD: 15 top-level R2 menus (.43 FLOW SD controls) (+ R169 Rate print? + Optimized + the R236 Gen queue, R238 renamed to __queue = directly above the SD card) + the hidden stock overrides (OctoPrint/Temperature/Setup R135 + the R151 SD Card browser)
FAIL  R90.1a multi: 10x15 -> Part A (frame alone), TAG + PRINT_START
FAIL  R90.1a multi: end-of-plate hint + beeps in A, NO auto-start
FAIL  R90.1a single: 9x13 border 6 = ONE file frame+plate + PRINT_END
FAIL  R90.1a: 13x18 border 8 = 2 plates (multi-plate BEFORE kit)
FAIL  R90.1a kit: frame alone too tall -> 4 strips on A + plate on B
FAIL  R90/R160 FRAME_GENERATE: valid settings bump frame_nonce 3 -> 4
FAIL  R92 litho: TYPES list = bottom/solid/top + brim + ironing + the R214 stand features (WALL-OUTER fins, BRIDGE ribs)
FAIL  R91 fuzzy: ALL outer vertices scattered, original untouched
FAIL  G4 bumps: relative E sum is conserved across added samples
FAIL  R91: collision appends B, no version and no overwrite
FAIL  R91/R175: file without outer walls -> clear ValueError (v3 refuses to silently fake a texture)
FAIL  R91 TEXTURE_APPLY: bad mode rejected
FAIL  R91 TEXTURE_APPLY: queued - the SELECTED file becomes the target + nonce bump (R189: preview_file wins over _PREVIEW.name - it is set synchronously WITH the subfolder path)
FAIL  R91 TEXTURE_APPLY: nothing selected -> error, nonce untouched
FAIL  R224 TEXTURE_APPLY: PRESET=ROPE -> BUMPS ROPE size 14.0 zsize 10.0 depth 0.5
FAIL  R224 TEXTURE_APPLY: PRESET=BASKET -> BUMPS BASKET size 10.0 zsize 10.0 depth 0.35
FAIL  R224 TEXTURE_APPLY: PRESET=CHESS -> BUMPS CHECKER size 12.0 zsize 12.0 depth 0.4
FAIL  R224 TEXTURE_APPLY: fuzzy presets untouched (GRIP)
FAIL  R224 BASKET: weave - continuous spines (max step 0.04), backs above 0.8 (max 0.90) with deep grooves below 0.1 (min 0.17)
FAIL  R224 task15 BUMPS (same inner winding): inner walls FOLLOW the embossing - angularly matched distance stays near one line width (0.42: min 0.418 max 0.426), valleys carve into both walls (outer r 19.49 carved from 20.0, inner r 19.07 carved from 19.58); inner_shifted=868
FAIL  R224 task15 BUMPS (reversed inner winding): inner walls FOLLOW the embossing - angularly matched distance stays near one line width (0.42: min 0.418 max 0.426), valleys carve into both walls (outer r 19.49 carved from 20.0, inner r 19.07 carved from 19.58); inner_shifted=868
FAIL  R93 FILE_CHECK: RETAG + CONFIRM -> retag=1 + nonce + disarm
FAIL  R93 watcher: file_check_nonce handler + .r2bak backup + print guard
FAIL  R92.1 ironing flow: legacy 110% x global 90% = 99%
FAIL  R95 texture: arc E preserved (chords sum to the arc total)
FAIL  R95 TEXTURE_APPLY: PRESET=ORCA sets FUZZY 0.3 / 100%
FAIL  R95 TEXTURE_APPLY: PRESET=LAYERS sets FUZZY 0.25 (hide layer lines)
FAIL  R98 source: deferred files are NOT marked seen (retried next pass)
FAIL  R106/R123/R124/R168/R174b+R240 menus: 184 feature items (80 + 32 PA + 96 spd/flw/acc quick entries + R168 Custom/Overhang/IntBridge/PrimeTower on+fs) hide when the file lacks them; the 16 feature ON-toggles stay clickable with a (parked) name (R174b; R240: the 16 former File-info activators joined them) - available-but-off stay visible
FAIL  R106 COMPAT SWEEP: 2452 menu exprs + 466 macro bodies render on reference AND minimal (1 Z, no mesh/shaper/objects/probe/TMC/outputs) printer
FAIL  R109 watcher: selection pushes FILE_PROFILE_AUTO + gen_out gates every generator
FAIL  R169 _OPT_QUEUE_JOB: nonce bump + honest message
FAIL  R171 string art PHOTO: greedy planner lays 50 chords from a dark disc, stem without extension in the name
FAIL  R172 wiring: separator-tolerant lookup used by ALL map consumers + watcher RETAG=2 branch (backup, max 20)
FAIL  R172 LCD: Re-fix types arm/NOW (2-press, own armed flag) + FILE_CHECK RETAG=2 renders without a semicolon in strings
FAIL  R111 FIX_FILE WHAT=FLOWCAP: arms the watcher nonce (cap 5.5)
FAIL  R111 FIX_FILE WHAT=TRAVELACC: arms the watcher nonce (6000 mm/s2)
FAIL  R112 LCD: RetFix file gated on the verdict (fix/can), not just style
FAIL  R115 _SELECT_FILE: generator takeover does NOT kill the preheat
FAIL  R213/R250 LCD: the live PA inputs are the PA quick list now - one row per feature code (the numbered C1..C9 slots stay in Pre-Print where the custom blocks are managed)
FAIL  R119/R160 default path byte-identical across builds (frozen md5, R159 speed image + R160 file info)
FAIL  R119/R160 explicit defaults == implicit (no hidden coupling)
FAIL  R119 _FILE_INFO carries SPARSE-INFILL only for tall bases
FAIL  R120 COLORPIC_CREATE: slot 1 -> litho_file saved + nonce bump
FAIL  R120 GEN_COLORPIC: 8 params saved, paced, chains CREATE
FAIL  R121 FIX_FILE TRAVEL: saves speed+accel+nonce, explains live markers
FAIL  R121 FIX_FILE TRAVEL: 0/0 = pure live markers, no rewrite
FAIL  R121b BRICK_CREATE: queue -> nonce bump + confirm + thread note
FAIL  R122 PLOT_CAL: idle -> nonce bump + explains the three tests
FAIL  R122 PLOT_CAL: printing -> blocked
FAIL  R123 LCD: PA quick lists in Live AND Pre-Print (16 features each)
FAIL  R124 LCD: Spd/Flw/Acc quick lists in Live AND Pre-Print (17/16/17 entries)
FAIL  R125b GEN_BRICKKIT (R133d): no params -> the SELECTED file wins, nonce bumps (never a guessed newest job)
FAIL  R125b GEN_BRICKKIT: path in SRC rejected (no nonce)
FAIL  R125b GEN_BRICKKIT: full params -> all five saved + paced
FAIL  R126 GEN_FIGURES: no params -> saved vars win, nonce bumps
FAIL  R132 GEN_FIGURES: full param set saved + paced
FAIL  R126 GEN_FIGURES: params saved + paced
FAIL  R130 COLORPIC_CREATE: .png SRC accepted -> litho_file saved + nonce bump
FAIL  R134 PLOT SELECTION: image in the file list -> plot mode (plot_src + plot_nonce bump), NO print start, NO preheat
FAIL  R134 PLOT SELECTION: text source -> plot mode too
FAIL  R134 PLOT SELECTION while waiting: refused like any print
FAIL  R135 menu inventory: NOTHING lost - every vanished path is a documented merge/rename, every new one planned (golden = pre-.104, 1657 paths)
FAIL  R175b Live Motion submenu: Velocity -> Extrusion (PA+smooth moved in) -> Retraction (the four loose rows became a submenu)
FAIL  R175b Pre-Print Tools submenu + Motion split (R259: +Toolchain after Mirror)
FAIL  R158/R160 labels E2E: legacy 00_Garage_V05 + 00_V04_Alt in the folder -> the next file is V06_R2-D2.gcode, the one after V07 - the number never repeats across ALL THREE name formats (field log .98 rule, folder-global)
FAIL  R146 generator folders (source wiring): all 24 watcher call sites route into _gensub subfolders (no flat out_dir=directory left), gen_files lists RELATIVE paths incl. legacy root files, delete joins the subpath (R224: +Mirror; R267: +Stencil; R270: +Mold; R273: +Blank mold)
FAIL  R160 _GEN_GO: second press = disarm + silent start-dialog cancel (quiet flag, no r2_sad) + the r2_gen start chirp
FAIL  R160 CABLE_TIE_GENERATE CONFIRM=1 armed: second press = _GEN_GO + the nonce bump
FAIL  R160 File info: temp rows fall back to the material PRESET when the file carries none (generated files heat via PRINT_START)
FAIL  R160 status plot: V01_R2_Status.gcode (the .115 residuum - the old 00_R2_Status_V01 name finally migrated)
FAIL  R160b texture source: keeps the SUBFOLDER path (the old basename strip made every follow-up texture die with one error beep - the TX output auto-selects itself as Texture/Vnn_...
FAIL  R160b range/plot: the range build runs as a QUEUED job (it froze the poller), the plot source keeps its subfolder path
FAIL  R160b/R162 worker sounds: a queued job chirps when it ACTUALLY builds, says WHY it waits - printer busy OR too little RAM (a stuck state used to swallow jobs silently), and a crash beeps r2_error
FAIL  File-fix admission requires a positive idle snapshot and motion check; this is not an exclusive reservation
FAIL  R160b/26.36 range: FULL source object, tool-first (version prefixes stripped) - source V05_Vase_klein -> Range-V06a-Vase-klein--L2-3 (the source counts in the sequence), legacy 00_Garage_V05 -> Range-V07a-Garage--L2-3 (was a useless 00V)
FAIL  R160b/26.36 texture tool: shared letter-aware legacy reader and atomic publisher
FAIL  R174 SD browser: the watcher copies the image (nonce channel + job)
FAIL  R174c/R214 preset engine: INFO lists the names (console check; R214 counts user and library separately)
FAIL  R175 params: SIZE/ZSIZE/DEPTH/SEED/MAP stored (old names stay aliases)
FAIL  R175 watcher: zsize/seed/map flow into the job + the answer reports the snapped counts
FAIL  R175 sounds: the RANGE job finally confirms with r2_done (the .129 field log: no sound when the excerpt was ready)
FAIL  R176 non-uniform 200/100: axis moves x 2.0 (sx*sy), the 45deg diagonal x 2.5 ((sx^2+sy^2)/2)
FAIL  R176 name + never overwrite: _S200-100.gcode, second run numbers (_2)
FAIL  R176 guard: 300%% of a 100mm part (300mm) refuses with the bed size in the message
FAIL  R176 guard: 100/100 is refused (nothing to do)
FAIL  R176 SCALE_APPLY: queued with the selected file + nonce bump
FAIL  R177 parts and naming: LOWER/UPPER alone, 0.5 deg grid is enforced (10.3 -> 10.5), never overwrites (_2 suffix)
FAIL  R177 CAKE_APPLY: queues with all plane values + nonce bump
FAIL  R178 STRINGART_APPLY: queues SPIRAL with all values + nonce bump
FAIL  R179 validator: a menu with input_initial instead of input is rejected statically (boot halt caught before the printer sees it)
FAIL  R185 current-only manual: no version-history appendix, no era annotations, nine fonts + current version line documented (changelog = README)
FAIL  R188/R224/R226/R227 watcher: job/fix holds and stale flag reconciliation remain wired; CLEAR no longer races worker flag writes
FAIL  R189 texture: empty _PREVIEW.name falls through to preview_file WITH its subfolder path (the push only carries the basename)
FAIL  R189 texture: nothing selected anywhere -> honest error (nonce untouched)
FAIL  R189b queue stall: a parked job SPEAKS within 10s (the .132 cake silence cannot happen again)
FAIL  R214/R253/R265/R266.2/R266.3/R286 texture library: 226 looks / 113 patterns live in the macro config (appearance names, full 9-key sets, ranges valid)
FAIL  R214 preset load: an OLDER sparse preset keeps unknown settings as-is and SAYS so (the frame-dimensions mystery answered)
FAIL  R286 texture library parity: one look per engine pattern (r2_texture.PATTERN_NAMES), the Vorlagen title counts itself
FAIL  R286/R2.14 OBJ export: macro (idle gate + nonce channel) and the Pre-Print > File menu entry (STL removed)
FAIL  R224 mirror X: flips around the OWN center - same bbox, X80 prints as X40, Y untouched, E verbatim
FAIL  R224 mirror Y: Y30 prints as Y70, X untouched
FAIL  R224 MIRROR_APPLY macro: arms on CONFIRM, queues nonce + file + axis (the R160 double-press pattern)
FAIL  R224 MIRROR_APPLY renders: axis Y saved, file adopted, nonce bumped, honest queue message
FAIL  R259 TOOLCHAIN_APPLY macro: arms on CONFIRM, saves preset + file, bumps the nonce (the R160 double-press pattern)
FAIL  R259 TOOLCHAIN_APPLY renders: preset + file saved, nonce bumped, honest one-job message
FAIL  R260 TOOLCHAIN_APPLY: subfolder FILE accepted (Range/Scale outputs are chainable), path saved verbatim
FAIL  R285 TOOLCHAIN_APPLY: job list + file -> nonce bumped, no preset file involved
FAIL  R224 queue: a STUCK build HOLDS gen_busy + the queue while its thread lives (the .136u clear/timeout freed them - a print could start into the overload)
FAIL  R224 queue clear: drops the QUEUED jobs but keeps gen_busy while the build thread lives (honest message, no silent flag drop)
FAIL  R224 queue: the stuck build's end releases everything (queue free + gen_busy down) - and jobs queued AFTER that run again
FAIL  R224 queue clear (idle): acknowledged without a competing busy write
FAIL  R237 TEXTURE_APPLY: MAP falls back to the picked browser image
FAIL  R237 TEXTURE_APPLY: a stored texture_map wins, the job queues
FAIL  R237 watcher: the texture map resolves to an ABSOLUTE path (subfolder pick first, then its root copy)
FAIL  R238 _GEN_QUEUE_SKIP: running -> kill nonce + mode SKIP
FAIL  R238 _GEN_QUEUE_SKIP: idle -> honest answer, no nonce
FAIL  R238 _GEN_QUEUE_STOP: CONFIRM -> kill mode STOP + nonce
FAIL  R238 TEXTURE_APPLY: MAPMODE/MAPPOS pass through quoted
FAIL  G2 TEXTURE_APPLY TILT=ON stores the opt-in setting
FAIL  G2 TEXTURE_APPLY TILT=OFF stores the explicit off setting
FAIL  R238 OBJ_EXPORT: the message names the STL folder + the ending trick (Mainsail shows the file; STL removed R2.14)
FAIL  R249 ironing flow: BOTH quick rows (live + pre-print) set the same value in the slicer scale - one flow, two places to reach it
FAIL  R266 absolute-E honesty: deep mode stays slicer-true (every input E value survives as a chord-group end, the file max E is unchanged) and the header SAYS so
FAIL  R266 regression guard: amp <= 1.0 stays the legacy contract - NOT deep, no E touched, file E total EXACT
FAIL  R266 range: 0.05..4.0 with an honest refusal beyond (the LCD depth entry inherits the new ceiling)
FAIL  R266.2 toolchain: TEXTURE_PATTERNS congruent with the engine (the R265/R265.3 twelve had never been added there - latent inconsistency, fixed with the organics)
FAIL  R266.3 registration: the six decor patterns are in the engine, _TX_PATTERN and the toolchain (no silent half-registration)
FAIL  R267 stencil macros: STENCIL_INFO + STENCIL_CREATE with the arm/confirm pattern, reusing the litho image slots
FAIL  R287/26.29 SET_LAYER_RANGE CONFIRM=1: 2nd press creates excerpt + disarms
```
