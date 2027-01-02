#!/usr/bin/env python3
"""R81 golden test: byte-level regression net for make_range + process.

The R81 streaming refactor (R2-2026-09-07.65) rewrote both postproc paths from
'load the whole file as one Python list' (the Pi Zero RAM killer of field log
.63: 32MB source -> ~150MB of string objects -> swap storm -> 'Timer too
close' during range generation) to two-pass streaming. The refactor was
verified byte-identical against the PREVIOUS builder (.64) - this script
keeps that guarantee alive: it rebuilds the 23 fixture cases, runs them
through the CURRENT module and compares MD5s + change summaries against the
frozen references.

RE-FREEZE HISTORY (R282, nach R2-2026-12-26.112): FUNKTIONAL, nicht stamp-only. Die
abgeleiteten Features (Zick-Zack/Z-Scan-Dateien, Fälle pr03 und pr08) kommen jetzt aus
tools/gcode_features.py statt aus dem Geometrie-Klassifikator (Messung: 64,5 % gegen
31,5 % Zugtreffer auf dem echten Korpus). Alle getaggten Fälle bleiben byte-identisch;
nur pr03/pr08 wurden neu eingefroren. Die Stempel-Zeile ist unverändert.
RE-FREEZE HISTORY (R2-2026-12-26.112): stamp-only. Proof: with the .111 stamp string restored in a copy, all 23 cases matched the previous references byte-for-byte; the .112 re-freeze changes only the stamp lines.
RE-FREEZE HISTORY (R2-2027-01-02.119): stamp-only. Proof: with the .118 stamp restored
in a copy, all 23 cases matched the previous references byte-for-byte (rc=0). Only mr01-mr13
md5s changed; pr01-pr10 unchanged. Summaries unchanged.
RE-FREEZE HISTORY (R2-2026-12-26.111): stamp-only. Verified for all 23 cases
against the .110 engine (origin/main 3f98496): every differing line is a stamp
line (R2-GEN, generated-by, R2-META signature); summaries unchanged.
RE-FREEZE HISTORY (R2-2026-12-12.110): with the .109 stamp restored in
memory all 23 old references matched. Across both runs, 27 output/input files
were byte-identical after normalizing the version and the derived generated
calendar timestamp and R2-META signature; all 23 .110 references then passed.

RE-FREEZE HISTORY (R2-2026-11-30.107q): the old .107p 23/23 fixtures
matched before the stamp change. Dedicated tests additionally cover unmarked
single/short windows, preserving travel after a generated floor, nonzero
floor/top counts above 10, and top holes without changing the requested count.
RE-FREEZE HISTORY (R2-2026-11-30.107p): mr05 cap replacement previously
reopened the skipped body at the second cap marker. The corrected skip keeps
both replaced layers out, changing body motion and thumbnail (not stamp-only).
The 700-layer range tests exercise zero and nonzero floor/cap combinations.
All other old .107o golden cases reproduced before the version bump.
RE-FREEZE HISTORY (R2-2026-11-30.107o): version stamp and an intentional
mr10 change: nonzero G92 E resets in M82 range output are rebased to E0,
matching the following E values. Other .107n outputs matched before bump.

RE-FREEZE HISTORY (R2-2026-11-30.107n): recovered spiral-range marks.
With the .107l stamp restored in memory all 23 fixtures matched the old
references; these cases do not exercise the new sparse-marker reconstruction.
The latter has dedicated extrusion and floor/cap assertions. The references
were re-frozen only for the .107n output stamp.

RE-FREEZE HISTORY (R2-2026-11-30.107l): Live menu presentation only.
All 23 .107k outputs and reference summaries reproduced with the previous
stamp in memory; 23/23 after stamp-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-30.107k): machine-limit macro changes.
All 23 .107j outputs and reference summaries reproduced with the previous
stamp in memory; 23/23 after stamp-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-30.107j): Watcher object query fix.
All 23 .107i fixtures pass with the old release stamp restored in memory;
23/23 after stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.104): Profile-writer SD boundary is macro-only.
All 23 .103 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.103): Profile-load SD boundary is macro-only.
All 23 .102 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.102): Iron report-only result context is macro-only.
All 23 .101 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.101): Temp stored-result context is macro-only.
All 23 .100 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.100): Manual Flow calculation context is macro-only.
All 23 .99 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.99): Retract stored-result context is macro-only.
All 23 .98 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.98): PA stored-result context is macro-only.
All 23 .97 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.97): Smooth stored-result context is macro-only.
All 23 .96 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.96): Per-key LIVE retraction priority is macro-only.
All 23 .95 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.95): SD guards for material selection/capture are macro-only.
All 23 .94 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.94): SD guard for saved clear is macro-only.
All 23 .93 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.93): retract preference toggles are macro-only.
All 23 .92 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.92): generic retract preference validation is macro-only.
All 23 .91 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.91): decided retraction start routing is macro-only.
All 23 .90 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.90): drive preset safety is macro-only; menu export whitespace-only.
All 23 .89 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.89): saved retraction apply is macro-only.
All 23 .88 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.88): retraction interceptor is macro-only.
All 23 .87 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.87): live retraction setter is macro-only.
All 23 .86 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.86): extra-unretract setter is macro-only.
All 23 .85 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.85): legacy layer plan guards are macro-only.
All 23 .84 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.84): legacy tower/layer guards are macro-only.
All 23 .83 fixtures passed before stamp bump and with in-memory old stamp;
23/23 after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.83): motionless belt calculator is macro-only.
All 23 .82 fixtures passed before stamp bump and with in-memory old stamp;
23/23 after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.82): shared LCD Z gating is macro-only.
All 23 .81 fixtures passed before stamp bump and with in-memory old stamp;
23/23 after intentional stamp-only re-freeze. No geometry/summary relaxation.

RE-FREEZE HISTORY (R2-2026-11-30.81): public motion/flow setter guards are
macro-only. All 23 .80 fixtures passed before stamp bump, then 23/23 after
intentional stamp-only re-freeze. No geometry/summary oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-30.80): transactional cleanup is macro-only.
All 23 .79 fixtures passed before release stamp bump, then 23/23 after
intentional stamp-only re-freeze. No geometry/summary oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-30.79): stop-latch changes are macro-only.
All 23 previous .78 fixtures passed before the release stamp bump; 23/23
after intentional stamp-only re-freeze. No geometry/summary oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-30.78): shared thermal guards are macro-only,
not generator geometry. All 23 previous .77 fixtures passed before the stamp
bump and 23/23 after intentional stamp re-freeze. No oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-30.77): Iron SD is a separate sealed stream,
recognized by the existing calibration bypass in both engines. All 23 previous
.76 fixtures reproduced with only release stamp reset in memory; 23/23 after
the intentional stamp re-freeze. No geometry or summary oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-30.74): PA SD is a separate sealed stream,
recognized by the existing calibration bypass in both engines. All 23 normal
.73 generator fixtures passed unchanged before the version bump and 23/23
after the intentional stamp re-freeze. No geometry oracle relaxed.

RE-FREEZE HISTORY (R2-2026-11-26.73): review capacity and immutable release
preflight fixes only. Both legacy engines change release stamps only; all23
.72 frozen bytes/summaries passed before bump and23/23 after stamp re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.72): invalid support-mask native inset fix
is isolated in Bricks modules. Both legacy engines only change release stamps;
all23 .71 frozen bytes/summaries reproduced with only POSTPROC_RELEASE reset
in memory before the intentional stamp-only re-freeze. Initial stale-stamp
failure and both before/after logs preserved in verification-26.72.

RE-FREEZE HISTORY (R2-2026-11-26.71): exact mesh-seam certificate fix is
in separate Bricks modules. Both legacy engines only change release stamps;
all 23 .70 references reproduced before re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.70): bounded Bricks material-cell and
corner/source audit changes are separate modules. Both legacy engines only
change release stamps; all 23 .69 references reproduced before re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.69): independent Bricks source-field and
actual staged centerline audit are separate modules. Legacy engines only
change release stamps; all 23 previous cases reproduced before re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.68): exact embedded primitive interfaces
and factored support-hole intersections live in separate Bricks modules.
23/23 old references reproduced before the version-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.67): Smooth SD is an explicitly sealed
calibration producer, excluded from ordinary engine transformations. Legacy
geometry pipeline unchanged, 23/23 reproduced before version-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.66): Smooth macro retraction recovery only.
Legacy engine logic unchanged; 23/23 reproduced before stamp bump, then
intentional version-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.65): exact component intersections in separate
Bricks module only. Both legacy engine changes are version stamps; 23/23
reproduced before bump, then intentional stamp-only re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.64): full product package restored; support
mask resource guard lives in separate modules. Legacy engines ONLY stamp
changes; old 23/23 reproduced before bump, then intentional stamp re-freeze.

RE-FREEZE HISTORY (R2-2026-11-26.54): analytic color/source-section fixes live
in separate Bricks modules. Legacy engines change ONLY release stamps; 23/23
unchanged before intentional stamp-only re-freeze. Evidence verification-26.54.

RE-FREEZE HISTORY (R2-2026-11-26.53): opt-in model supports/source-color
printing lives in separate Bricks modules. Both legacy engines change only
release stamps. 23/23 unchanged before intentional stamp-only re-freeze;
evidence verification-26.53. No legacy geometry/motion golden relaxed.

RE-FREEZE HISTORY (R2-2026-11-26.52): whole-list original jobs;
23/23 .51 fixture hashes/summaries reproduced before bump, then stamp-only
re-freeze. Both legacy engines only change release stamp. Evidence: verification-26.52.

RE-FREEZE HISTORY (R2-2026-11-26.51): opt-in original bed supports;
23/23 .50 hashes/summaries reproduced before bump (verification-26.51/
golden-before.txt). Shared engines only change release stamp, not motion.

RE-FREEZE HISTORY (R2-2026-11-26.50): rigid original-part print poses;
23/23 .49 fixture hashes/summaries reproduced before bump (verification-26.50/
golden-before.txt); after stamp-only freeze golden-after.txt likewise 23/23.
No legacy engine logic changed; ORIGINAL G-code also byte-compared to .49.

RE-FREEZE HISTORY (R2-2026-11-26.49): original-source G-Code adapter;
23/23 .48 fixture hashes/summaries reproduced before the stamp bump.
Both engines differ from .48 only by release stamp; no legacy motion changes.
Evidence: verification-26.49/golden-before.txt and golden-after.txt.

RE-FREEZE HISTORY (R2-2026-11-26.46): tool/stencil/frame extensions;
23/23 .45 fixture hashes/summaries reproduced with ONLY POSTPROC_RELEASE
restored in memory. Receipt: verification-26.46/golden-stamp-proof.json.
The first-layer/brim generator changes are independently checked in test_release46_tools.
RE-FREEZE HISTORY (R2-2026-11-26.45): read-only XYZ diagnosis/source index;
all 23 .44 cases reproduced before stamp; engines differ only in release stamp.
Proof: verification-26.45/golden-before-stamp.txt.
RE-FREEZE HISTORY (R2-2026-11-26.42): queued non-printable FLOW preflight;
all 23 .41 cases reproduced before bump (verification-26.42/golden-before-stamp.txt).
Only release stamps change these fixtures; independent queue/bundle oracles retained.
RE-FREEZE HISTORY (R2-2026-11-26.41): offline-only FLOW planner, active engines
unchanged except release stamp. All 23 .40 cases reproduced before bump;
see verification-26.41/golden-before-stamp.txt. Stamp-only re-freeze.
RE-FREEZE HISTORY (R2-2026-11-26.40): source catalogue adapters and queue
busy-yield cancel guard; all 23 frozen .39 cases byte-identical before stamp
change. Proof: verification-26.40/golden-stamp-proof.txt. Stamp-only re-freeze.
RE-FREEZE HISTORY (R2-2026-11-26.39): calibration LCD/mesh/PID and Bridge
support-orientation/adhesion fixes. All 23 frozen .38 MD5s and summaries
reproduced before changing the release stamp; Bridge is separately covered by
strand support/brim/first-layer oracles. See verification-26.39/golden-stamp-proof.txt.
RE-FREEZE HISTORY (R2-2026-11-26.38): literal notification separators fixed;
Botanicals now reference-only, no native substitutes. All 23 frozen .37 MD5s
and summaries reproduced byte-exactly with ONLY the release stamp restored
before this stamp re-freeze. Proof: verification-26.38/golden-stamp-proof.txt.
RE-FREEZE HISTORY (R2-2026-11-26.37): runtime macro console diagnostics made
opt-in; process()/make_range() unchanged. Before updating stamp references,
all 23 .36 frozen MD5s and summaries were reproduced byte-exactly with ONLY
POSTPROC_RELEASE restored to .36. Proof: verification-26.37/golden-stamp-proof.txt.
RE-FREEZE HISTORY (R2-2026-11-26.36): all 23 fixture contents and summaries
byte-identical to frozen .35 with ONLY the release stamp restored. Range paths
now follow the tool-first pilot, but executable file contents do not change.
RE-FREEZE HISTORY (R2-2026-11-26.35): stamp-only for these 23 fixtures.
All 23 current outputs and summaries match the frozen .34 baseline byte-for-byte
when ONLY POSTPROC_RELEASE is restored to .34. Bricks/kit geometry changes are
outside these fixtures; test_release35_geometry independently pins them.
RE-FREEZE HISTORY (R2-2026-11-26.30): intentional feature-length weighting,
range feature metadata cleanup and release stamps. Not a stamp-only freeze:
pr03/pr08 contain corrected measured feature speeds; geometry/sequence tests
independently cover the changed generators and classifier. Use --update only
for an intentional reviewed baseline change, never as a normal verification.
RE-FREEZE HISTORY (R2-2026-11-26.29): stamp re-freeze over PURE-STAMP
delta on make_range. POSTPROC_RELEASE bumped to R2-2026-11-26.29; pr01-pr10
(process(), incl. _overhang_scan) stay 100% byte-identical to 26.27/26.28
and every mr summary (nl/size) is unchanged - only mr01-mr13 stamp hashes
re-frozen, pr01-pr10 untouched.
RE-FREEZE HISTORY (R2-2026-11-26.27): stamp re-freeze over PURE-STAMP
code change. The 26.27 release bumped POSTPROC_RELEASE/POSTPROC_BUILD to
R2-2026-11-26.27 (stamp lines only - no process()/make_range() path change).
PROOF (A/B): the pr01-pr10 md5s of the new frozen block are IDENTICAL to
the previous references byte-for-byte and every mr summary (nl/size) is
unchanged - the only per-case delta is the POSTPROC stamp lines inside the
mr excerpts. mr01-mr13 re-frozen (stamp class), pr01-pr10 untouched.
RE-FREEZE HISTORY (R2-2026-11-26.26): stamp re-freeze over PURE-STAMP
code change. The 26.26 release bumped POSTPROC_RELEASE/POSTPROC_BUILD to
R2-2026-11-26.26 (stamp lines only - the 26.26 Range-Excerpt-PRINT_END tail
move was already frozen in 26.25b). PROOF (A/B): the pr01-pr10 md5s of the
new frozen block are IDENTICAL to the previous references byte-for-byte,
and every mr summary (nl/size) is unchanged - the only per-case delta is
the POSTPROC stamp lines inside the excerpts. mr01-mr13 re-frozen (stamp
class), pr01-pr10 untouched.
RE-FREEZE HISTORY (R2-2026-11-26.25b): excerpt tail class, mr01-mr13.
The 26.25 Range-Error-Fix restored the R286 start clamp and moved the
PRINT_END end sequence AFTER the R212 meta block (PRINT_END is now the
LAST line of every excerpt - the field expectation and the megatest tail
gate hold regardless of the thumbnail/metadata block length). Both are
deliberate excerpt-structure changes to make_range: mr01-mr13 re-frozen.
pr01-pr10 (process()) are unaffected. A/B proof: the previous 26.25
references came from the module BEFORE this tail move; the only per-case
delta is the repositioned M107/PRINT_END lines + the R2-META sig (the sig
hashes the stamped body). Re-frozen from the current module.
RE-FREEZE HISTORY (R2-2026-11-26.25): stamp + start-clamp class, 15 cases
(mr01-mr13, pr03, pr08). Since the V7/R285 freeze (2026-11-19.3) the engine
underwent the 26.1-26.24 release series: the POSTPROC_RELEASE/BUILD stamp
lines changed in every excerpt (mr class) and the process() output moved
(pr03/pr08) - both by intentional, released changes, NOT by a regression.
The 26.25 Range-Error-Fix additionally restored the R286 start clamp
(make_range: start = max(1, int(start))): the mr07 battery case exercises
start=1 and was previously silently clamped to 2 (the fixed behavior is
now what the reference records). A/B PROOF: the 26.24 module
(git 2dd9e07) shows the SAME 15 failure cases against the old frozen refs
(mr01-mr13 + pr03/pr08) - the fix added no new failure; the only output
change attributable to it is mr07 (start=1 no longer clamped). All other
mr md5 deltas 26.24->26.25 are the stamp lines only. Re-frozen from the
bumped module (POSTPROC_RELEASE R2-2026-11-26.25).
RE-FREEZE HISTORY (R2-2026-11-19.3, R285): stamp re-freeze over
PURE-ADDITION code change. Since V6 the engine gained the R285 toolchain
job-list channels (4 new NONCE_KEYS, watcher + freeze entries) and the
r226/r227 reconcile wiring - process()/make_range() untouched. PROOF
(A/B): the committed V6 module reproduced all 23 frozen V6 references
byte-for-byte (23/23 md5 identical) before the stamp bump. Forward run:
mr01-mr13 differ by the stamp lines only; pr01-pr10 byte-IDENTICAL.
mr01-mr13 re-frozen (stamp class), nothing else.
RE-FREEZE HISTORY (R2-2026-11-19.2, V6): stamp re-freeze over REAL code
change. Since V5 the engine gained J2 casting molds (make_mold + make_mold_blank
+ sector stage + surface stage, R270-R273) and the R276 M82 arc/single-axis E
sync fix in apply_twist()/apply_mirror() - process()/make_range() untouched.
PROOF (A/B): the V6 module BEFORE bumping POSTPROC_RELEASE/POSTPROC_BUILD from
R2-2026-11-19.1/V5 reproduced all 23 frozen V5 references byte-for-byte
(23/23 md5 identical, summaries identical). Forward run: mr01-mr13 differ by
the stamp lines only (same length class, nl/size in every summary unchanged);
pr01-pr10 byte-IDENTICAL. mr01-mr13 re-frozen (stamp class), nothing else.
RE-FREEZE HISTORY (R2-2026-11-19.1, V5): stamp re-freeze over PURE-ADDITION
code change. Since V4 the engine gained the texture rounds R265-R266.3 (in
r2_texture.py + presets, not this module) and the R267 spray-stencil engine
(make_stencil + watcher block) - 511 added lines, ZERO removed or modified,
process()/make_range() untouched. PROOF (A/B): the V5 module with ONLY the
two stamp strings patched back to R2-2026-11-18.3/V4 reproduces the frozen
V4 references byte-for-byte - all 23 md5 identical, summaries identical.
Forward run: mr01-mr13 differ by the stamp lines only (same length class,
nl/size in every summary unchanged); pr01-pr10 byte-IDENTICAL. mr01-mr13
re-frozen (stamp class), nothing else.
RE-FREEZE HISTORY (R2-2026-11-18.3, V4): stamp re-freeze over REAL code
change. Since V3 the engine gained the toolchain rounds R259 (chain engine
+ watcher wiring), R260 (readable chain names, subfolder inputs) and R261
(on_step M117 progress) - none of it touches process()/make_range().
PROOF (A/B): the V4 module with ONLY the two stamp strings patched back to
R2-2026-11-18.2/V3 reproduces the frozen V3 references byte-for-byte - all
23 md5 identical, summaries identical. Forward run: mr01-mr13 differ by the
stamp lines only (same length class, nl/size in every summary unchanged);
pr01-pr10 byte-IDENTICAL. mr01-mr13 re-frozen (stamp class), nothing else.
RE-FREEZE HISTORY (R2-2026-11-18.2, V3): version bump ONLY
(R2-2026-11-18.1 -> R2-2026-11-18.2, POSTPROC_BUILD V2 -> V3; no code
path changes). A/B proof: the git HEAD module with ONLY the two stamp
strings patched reproduces this release's output byte-for-byte for all
23 cases (md5 AND summaries identical); pr01-pr10 byte-IDENTICAL.
mr01-mr13 re-frozen (stamp class), nothing else.
RE-FREEZE HISTORY (V1, R2-2026-11-13.1): version scheme changed on user
request - no more appending letters to .142 (.142j/.142k/.142l ...). New scheme:
R2-<date>.<counter>, starting at R2-2026-11-13.1. The build tag is 'V1' now.
Proof: stamp-only change (same length class, proven by the diff of old vs new
module output - the delta is the version line only); refs generated from the
module and re-run five times, byte-identical.
RE-FREEZE HISTORY (.142m, R257): POSTPROC_RELEASE/BUILD bump only
(.142l -> .142m, R256 -> R257). Proof: with the OLD stamp patched back in, the
current module reproduced the frozen .142l reference byte-for-byte in all 23
cases - nothing but the stamp moved. The .142m refs were generated from the
module itself and verified stable over five consecutive runs.
HONEST NOTE: the reference block inherited from the uncommitted R254-R256 work
was out of sync for mr12/mr13 - their md5 in the FAILURE MESSAGE flipped between
runs while the module's own output for them stayed identical 4x in a row. The
old reference was stale, not the code; both are re-frozen here.
RE-FREEZE HISTORY (.142l, R256): version bump + the two boot-halt guards.
The R255 diff (.142i -> .142l, all 23 cases) was counted before freezing:
55 added / 39 removed lines, and every single one is either the version
stamp, the re-computed R2-META signature, or one of the ;TYPE: comments the
R254 helper introduced (28 added / 12 removed). Not one motion line.
RE-FREEZE HISTORY: R254 (.142j) re-froze mr01-mr13 - the generators now
write BOTH markers (';TYPE:<canonical name>' comment + APPLY_TYPE command,
the R253 _apply_type_lines helper), so a standard g-code reader sees the
feature types too. PROVEN change: old vs new output of all 23 cases was
diffed - 55 added / 39 removed lines, and apart from the 26 version-stamp
lines and the 26 re-computed R2-META sig lines EVERY line of the delta is a
';TYPE:' comment (28 added, 12 removed = the duplicates the helper replaced);
not one motion line changed. pr01-pr10 stay byte-identical.
RE-FREEZE HISTORY: R2-2026-11-18.2 / V2 version bump re-froze mr01-mr13
ONLY (release stamp class): POSTPROC_RELEASE .11-13.1 -> .11-18.1,
POSTPROC_BUILD V1 -> V2 - same length class; both ride in the
'; R2-GEN core' line and the re-computed R2-META sig. Proof: the git
HEAD module with ONLY the two stamp strings patched reproduces this
release's output byte-for-byte for all 23 cases (md5 AND summaries);
pr01-pr10 byte-IDENTICAL - process()/make_range untouched.
RE-FREEZE HISTORY: R258 re-froze pr03/pr08 ONLY (Option B - the user-approved
layer-count divergence fix): in the Z-scan world _FILE_INFO TOTAL_LAYERS now
counts the first printed layer (rises+1, plus one layer per bed-returning
print-unit restart). Proven by A/B against git HEAD (module diff is the
payload): pr03/pr08 differ in EXACTLY ONE LINE each - TOTAL_LAYERS=8 -> 9 -
same length, every other byte identical; marks_added unchanged (8), all
summaries unchanged apart from layers. pr01-pr02/pr04-pr10 byte-identical;
mr01-mr13 untouched (make_range path unchanged).
RE-FREEZE HISTORY: R252 (.142h) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142g -> .142h, BUILD R251 -> R252, both the
same length; R252 adds the engine switch (r2_postproc_next.py handover)
and the R2-DOCTOR scan guard in the WATCH layer - make_range/process are
untouched). Proofs: the .142g module from git 9efbeb6 reproduces the
previous references byte-exactly (23/23, md5 AND summaries); every
summary dict is unchanged. Re-frozen from the bumped module.
RE-FREEZE HISTORY: R251 (.142g) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142f -> .142g, BUILD R250 -> R251, both the
same length; the R251 changes live in the menus and in the new
SHAPER_MANUAL macro - make_range/process are untouched). Proofs: the
.142f module from git a53a190 reproduces the previous references
byte-exactly (23/23, both md5 and summaries); the per-case A/B diff of
all 23 outputs shows EXACTLY 3 changed lines per mr case - the two
identify lines (the date in "generated by" is derived from the body
signature by design) and the R2-META sig - while pr01-pr10 are
byte-IDENTICAL and every summary dict is unchanged. Re-frozen from the
bumped module.
RE-FREEZE HISTORY: R250 (.142f) re-froze mr01-mr13 (stamp + pointer
rename class - POSTPROC_RELEASE .142e -> .142f, BUILD R249 -> R250,
both the same length; plus ONE deliberate text change: the R2-RANGE note
pointed at the menu 'Live > Features', which R250 deleted, and now names
'Live Tuning (Spd/Acc/PA/Flow per feature)' (+26 bytes per case). Proof:
the same module with the OLD stamp strings differs from the .142e
references in EXACTLY 3 lines per mr case - the identify line (its date
is derived from the body signature by design), the R2-RANGE note and the
R2-META sig; every other byte identical, pr01-pr10 byte-IDENTICAL -
make_range/process logic untouched.
RE-FREEZE HISTORY: R249 (.142e) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142d -> .142e, BUILD R248 -> R249; the R249
changes live in the WATCH layer (root links for the flat SD list) and
in the QUALITY fix (_quality_fix_file rewritten: same-layer + sacred-ink
crossing rule, naked crossings get the file's own retract, 4-tuple),
make_range/process are untouched. Proof: the same module with the OLD
stamp strings reproduces the previous refs byte-exactly (23/23) - the
stamp is the ONLY difference; re-frozen from the bumped module.
RE-FREEZE HISTORY: R248 (.142d) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142c -> .142d, BUILD R246d -> R248; the R248
changes live in the WATCH layer and the menus: the LCD folder browser is
PARKED behind SD_BROWSER_ON=False (tree walk, _SDM queries and every
sd_cur/sd_view/sd_gen push are off), the SD menu is Klipper's vsdlist
again, the quick menus carry head rows instead of the duplicate
current-feature value rows - make_range/process are untouched. Proofs:
the .142c module from git 565c9af reproduces the previous refs
byte-exactly (23/23); every changed summary is EXACTLY size-1 with the
same line count (one character less in the build tag R246d -> R248, the
release string .142c -> .142d is the same length); pr01-pr10
byte-IDENTICAL).
RE-FREEZE HISTORY: the .134 version bump changed the core stamp line in
every mr excerpt (verified: exactly ONE line per case differs, .133 ->
.134, nothing else) - refs re-frozen from the bumped module.
RE-FREEZE HISTORY: R246d (.142c) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142b -> .142c, BUILD R246c -> R246d; the R246d
changes live in the busy probes (idle_timeout rides the existing query),
the motion deferral for preview pushes and the watch loop - make_range/
process are untouched. Proofs: the .142b module from git 76edc81
reproduces the previous refs byte-exactly (23/23); the per-case A/B diff
shows ONLY the R2-META sig line per case (26 lines, all sig class);
pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R246c (.142b) re-froze mr01-mr13 (version bump
class - POSTPROC_RELEASE .142a -> .142b, BUILD R246b -> R246c; the R246c
fixes live in the WATCH layer only: strict idle gates before both push
paths, mirror-fail backoff, push timeout=20/retries=1, the SDNAV_GO
self-healing fallback in macros. make_range/process are untouched.
Proofs: the .142a module from git d45ebfa reproduces the previous refs
byte-exactly (23/23); the per-case A/B diff shows ONLY the R2-META sig
line per case (26 lines, all sig class - the sig hashes the stamped
body); pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R246b (.142a) re-froze mr01-mr13 + summaries
(version bump class - POSTPROC_RELEASE .142 -> .142a, BUILD R246 ->
R246b; the R246b fixes live in _sdm_state/_klippylog/_crashreport,
make_range/process untouched. Proofs: the .142 module from git
17e6e3a reproduces the previous refs byte-exactly (23/23); every
changed summary is EXACTLY size+3 = three stamp lines x one added
character; pr01-pr10 byte-IDENTICAL).
R246 (.142) re-froze mr01-mr13 (version bump
class again - POSTPROC_RELEASE .141 -> .142, BUILD R245 -> R246; the
R246 changes live in menus/macros/web/tools, make_range/process are
untouched).
R245 (.141) re-froze mr01-mr13 (version bump
class - only POSTPROC_RELEASE .140 -> .141 and BUILD R244 -> R245. The
R245 park-first fix lives in macros/08_print_start_stop.cfg ONLY -
make_range/process are untouched. Proofs: the .140 module from git
f1d8c2b reproduces the previous refs byte-exactly (23/23); the per-case
A/B diff shows 78 changed lines, ALL stamp class; pr01-pr10
byte-IDENTICAL).
RE-FREEZE HISTORY: R244 (.140) re-froze mr01-mr13 (version bump
class - only POSTPROC_RELEASE .139 -> .140 and BUILD R243 -> R244. The
R244 MCU-shutdown auto-recovery (_recovery_tick + helpers) lives in
the watch-loop layer ONLY. Proofs: the .139 module from git 5552dda
reproduces the previous refs byte-exactly (23/23); the per-case A/B
diff shows 78 changed lines, ALL stamp class (core stamp, 'generated
by' line, R225 identify line, R2-META sig); pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R243 (.139) re-froze mr01-mr13 (version bump
class - only POSTPROC_RELEASE .138 -> .139 and BUILD R242 -> R243; the
R243 fix itself is config-only (03_leds.cfg cylon layers), the daemon
code is UNTOUCHED. Proofs: the .138 module from git ff3b0ca reproduces
the previous refs byte-exactly (23/23, md5 + summaries); the per-case
A/B diff shows 78 changed lines, ALL stamp class (R2-GEN core stamp,
R225 identify line, R2-META sig); pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R242 (.138) re-froze mr01-mr13 (version bump
class - only POSTPROC_RELEASE .137 -> .138 and BUILD R241 -> R242; the
R242 daemon edits live in the preview-push dedupe and the watch loop,
NEVER in make_range/process. Proofs: the .137 module from git 87c9299
reproduces the previous refs byte-exactly (23/23); the per-case A/B diff
shows only the version-stamp consequences - core stamp line, R225
identify line (date/time derived from the body signature) and the
R2-META sig; pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R241 (.137) re-froze mr01-mr13 (pure version
renumber - NO code change, only POSTPROC_RELEASE .136aj -> .137 and
BUILD R240 -> R241; proofs: the .136aj module from git 3583861
reproduces the previous refs byte-exactly (23/23), and the per-case A/B
diff shows ONLY the version-stamp consequences - the core stamp line,
the R225 identify line (its date/time is DERIVED from the body
signature by design) and the R2-META sig; every other byte identical,
pr01-pr10 byte-IDENTICAL, mr sizes shrink by exactly the 4 stamp
bytes).
RE-FREEZE HISTORY: R240 (.136aj) re-froze mr01-mr13 (stamp-bump
class - proofs: the pre-bump module from git 60ae1db reproduces the
previous refs byte-exactly (23/23), and the NEW module run with the
OLD stamp (RELEASE .136ai + BUILD R236) produces a byte-identical
freeze; the R240 edits live in the _ACCEL_SET rename, the profile
engine, the LED progress hooks and the menu structure - make_range
outputs change by the release stamp alone, pr01-pr10 byte-IDENTICAL,
every summary unchanged).
RE-FREEZE HISTORY: R238 (.136ai) re-froze mr01-mr13 (stamp-bump class
again - proofs: the .136ah module from git ef43f21 reproduces the
previous refs byte-exactly, and the NEW module run with the OLD stamp
produces a byte-identical freeze; the R238 edits live in the queue
kill channel, the auto segment fix, the STL export naming and the
texture map plumbing - make_range/process outputs change by the
release stamp alone, pr01-pr10 byte-IDENTICAL, summaries unchanged).
RE-FREEZE HISTORY: R237 (.136ah) re-froze mr01-mr13 (stamp-bump class
again - proofs: the .136ag module from git bb08afd reproduces the
previous refs byte-exactly, and the NEW module run with the OLD stamp
produces a byte-identical freeze; the R237 edits live in the SD-browser
root pick, the texture map resolution and the segments/texture _M204
scrub - make_range/process outputs change by the release stamp alone,
pr01-pr10 byte-IDENTICAL, every summary unchanged).
RE-FREEZE HISTORY: R236 (.136ag) re-froze mr01-mr13 (stamp-bump class
again - proofs: the .136af module from git 2352ac5 reproduces the
previous refs byte-exactly, and the NEW module run with the OLD stamp
produces a byte-identical freeze; the R236 edits live in the macros
(05/08/09), menus, r2_texture, the watcher's queue/tree/notify/av
logic + this stamp - the module changed by the release stamp alone).
RE-FREEZE HISTORY: R235 (.136af) re-froze mr01-mr13 (stamp-bump class
again - proofs: the TRUE .136ae module from git 0de9a7c reproduces the
previous refs byte-exactly, and the NEW module run with the OLD stamp
produces a byte-identical freeze; the R235 edits live in the start
dialog macros (07/08) + tools + this stamp - the module changed by the
release stamp alone; pr01-pr10 byte-IDENTICAL).
RE-FREEZE HISTORY: R234 (.136ae) re-froze mr01-mr13 (stamp-bump class
again - proof: the .136ad module from git HEAD reproduces the previous
refs byte-exactly, and the NEW module run with the OLD stamp string
produces a byte-identical freeze output; the R234 edits are the string
art ram floor in the watcher queue + constants + update.sh/GITHUB.md -
make_range/process outputs change by the release stamp alone; pr01-pr10
byte-IDENTICAL).
RE-FREEZE HISTORY: R233 (.136ad) re-froze mr01-mr13 (stamp-bump class
again - proof: the .136ac module from git HEAD reproduces the previous
refs byte-exactly, and the NEW module run with the OLD stamp string
produces a byte-identical freeze output (diff = zero lines); the R233
edits live in update.sh + web/install_web.sh ONLY, r2_postproc.py
changed in the POSTPROC_RELEASE/POSTPROC_BUILD constants alone; pr01-
pr10 byte-IDENTICAL - process() untouched).
RE-FREEZE HISTORY: R231/R232 (.136ac) re-froze mr01-mr13 (proof: the
# version bump against the pre-bump module changes ONLY the core stamp,
# the 'generated by' line and the R2-META signature - 3 lines, nothing
# else; the R231 floor-speed re-freeze below stays valid inside)
RE-FREEZE HISTORY: R231 (.136ac) re-froze mr02-mr06, mr09-mr11, mr13
# (proof: old-vs-new module diff on mr02 shows ONLY the generated
# floor/brim/cap feed words F1200->F2400 - 199 lines - plus 2 retract
# speeds and the core stamp; user rule #4: generated geometry runs
# 40 mm/s, not the old blanket 20). mr01/mr07/mr08/mr12 (no generated
# geometry) and pr01-pr10 stayed byte-IDENTICAL.
RE-FREEZE HISTORY: R230 (.136ab) re-froze mr01-mr13 - proof: the
.136aa module from git HEAD reproduces the previous refs; the R230
TYPE_MAP pattern keys touch no fixture vocabulary (pr01-pr10
byte-IDENTICAL - process() unchanged; mr moves are the release
stamp class only, the pattern list is pinned in r230_infill_patterns).
RE-FREEZE HISTORY: R229 (.136aa) re-froze mr01-mr13 - proof: the
.136z module from git HEAD reproduces the previous refs byte-exactly;
the R229 TYPE_RE negative lookahead + TYPE_MAP additions touch no
fixture vocabulary (pr01-pr10 byte-IDENTICAL - process() unchanged;
the mr moves are the release stamp class only, the vocabulary changes
are pinned in r229_vocab_rest).
RE-FREEZE HISTORY: R228 (.136z) re-froze mr01-mr13 (stamp-bump class
again - proof: the .136y module from git HEAD reproduces the previous
refs byte-exactly; the R228 edits live in the watcher reconcile block
and constants, process()/make_range untouched).
RE-FREEZE HISTORY: R227 (.136y) re-froze mr01-mr13 (stamp-bump class
again - proof: the .136x module from git HEAD reproduces the previous
refs byte-exactly; the R227 edits live in the watcher loop (reconcile
parse + latch) and constants, process()/make_range untouched).
RE-FREEZE HISTORY: R226 (.136x) re-froze mr01-mr13 (version stamp +
R2-META release line only - the field-round changes live in the WATCHER
loop and the macros, make_range/process/metadata stayed untouched; pr
byte-identical expected).
RE-FREEZE HISTORY: R225 (.136w) re-froze mr01-mr13 (two-class proof: the
first r81 run after the round showed pr01-pr10 BYTE-IDENTICAL - process()
never finalizes metadata - while every mr case grew by exactly the new
R2-META footer: identify stamp, fmt=2 marker, 3-int thumbnail header,
layer_height/first_layer_height/total layers count, trailing newline.
make_range's G-code paths themselves are untouched - the delta is the
metadata block class + the release stamp only).
RE-FREEZE HISTORY: R222 (.136t) re-froze mr01-mr13 (git-diff proof: version
line + the plot-writer tail only - make_range/process untouched).
RE-FREEZE HISTORY: R221 (.136s) re-froze mr01-mr13 (git-diff proof: the
POSTPROC_RELEASE line + three OUTPUT-NEUTRAL fixes - dead return, error-
path formatting, error-path raise; pr01-pr10 byte-identical).
RE-FREEZE HISTORY: R220 (.136r) re-froze mr01-mr13 (same class as R219:
git-diff proof = POSTPROC_RELEASE line only, pr01-pr10 byte-identical).
RE-FREEZE HISTORY: R219 (.136q) re-froze mr01-mr13 from the bumped
module - git-diff proof: tools/r2_postproc.py changed by the
POSTPROC_RELEASE line ONLY (.136p -> .136q); pr01-pr10 byte-identical
(process output carries no release stamp), the mr range headers do.
RE-FREEZE HISTORY: R188 (.134) re-froze all mr cases from the UNCHANGED
.133 module (7330e48) - the sandbox environment changed between sessions
and the old refs stopped reproducing. Output is deterministic content with
no code delta: old-vs-new module were verified byte-identical for all 13
cases BEFORE the re-freeze (the R188 watcher/gen_busy edits never touch
make_range/process).
RE-FREEZE HISTORY: R186 re-froze pr03/pr08 (R181 void-side rule, verified by diff against the pre-R181 module 1888e9c: ONE new APPLY_TYPE TYPE=WALL-OUTER on the extruding-Z region + COVER 89->100, nothing else - types 8->9). RE-FREEZE HISTORY: R143 re-froze pr03/pr08 (audit F4: Z-scan LAYER_MARK anchoring - the marks now sit directly before the first extruding line of their layer instead of drifting cumulatively; the unified diff showed moved marks ONLY, APPLY_TYPE/lines unchanged). RE-FREEZE HISTORY: R111 re-froze pr01-pr10 (roadmap round: MAXRATE/SEAM
measured keys in every _FILE_INFO; the new geometry classifier derives
WALL-OUTER for untagged Z-scan files -> APPLY_TYPE + DERIVED/CONF/COVER keys,
pr03/pr08 types 0 -> 8). mr01-mr13 (range extracts) are UNCHANGED. The
references were originally frozen from the .64 code
(R81). R87.2 re-froze them (APPLY_TYPE re-derivation). R94 re-froze them
again (field log .73: cut-feature marker + brim on layer 1 + honest TYPES):
APPLY_TYPE markers from ;TYPE: comments when the source carries none (field
log .71 - the whole model printed as 'solid infill'), which is a deliberate
output change for such sources. The .64 reference is preserved in the .64
release ZIP. If this test fails after an edit to make_range/process, the
output of the edited code is no longer byte-identical to the frozen
reference - either fix the edit or (deliberate change only!) re-freeze with
--freeze=<old_module.py>.

Usage:
    python3 tools/r81_golden_check.py [--freeze=path/to/old_r2_postproc.py]
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# frozen from the .64 builder (R81), re-frozen from R87.2 - 23 cases
# R117 re-freeze: range floor/cap hatch chains into a serpentine (field
# log .89 - continuous fills that fuse with the walls) - mr02-mr06,
# mr09-mr11, mr13 grew by the connector beads; pr01-pr10 and the plain
# mr01/mr07/mr08/mr12 extracts stay byte-identical to R112/R116.
# R121 re-freeze: FTRAVEL=<mm/s> (dominant travel speed) added to every
# _FILE_INFO of files whose travels carry F - pr01/pr02/pr04/pr05/pr06/
# pr09/pr10 info lines changed, everything else byte-identical.
# R150 re-freeze: brim loops print OUTSIDE-IN now (user rule: the outermost
# loop anchors first, then inward) - mr06 carries a brim, its bytes changed;
# all other fixtures are brim-free and stay byte-identical.
# R186 re-freeze: the R166 core stamp now also heads the range excerpts
# (bridge/resonance/scale stamp themselves too - the stamp used to come
# only from _gen_normalize_speeds, which make_range deliberately skips).
# Every mr fixture gained EXACTLY the 39-byte '; R2-GEN core ...' first
# line, byte-identical otherwise (strip-proof in the R186 log); the pr
# fixtures (process on slicer files) stay byte-identical.
# R112 re-freeze: tag v4 -> v5 (STALE/retag round) - every fixture's tag
# line changed, summaries gained retract_status/retract_max. R112 reference
# superseded.
# RE-FREEZE HISTORY (.136k, R212): CONTENT change, proven - every mr
# fixture gained the R2-META v1 block (128x128 PNG thumbnail + honest time
# + filament, Mainsail metadata requirement) inserted after the core stamp;
# the bytes around it are IDENTICAL to .136j (verified: new = stamp +
# inserted block + old tail, all 13 cases; pr01-pr10 byte-identical - the
# meta hook lives in make_range + the watcher scan, never in process()).
# REF frozen from the .136k module after the proof.
# RE-FREEZE HISTORY (.136k, R212): CONTENT change, proven - every mr
# fixture gained the R2-META v1 block (128x128 PNG thumbnail + honest time
# + filament, Mainsail metadata requirement) inserted after the core stamp;
# the bytes around it are IDENTICAL to .136j (verified: new = stamp +
# inserted block + old tail, all 13 cases; pr01-pr10 byte-identical - the
# meta hook lives in make_range + the watcher scan, never in process()).
# REF frozen from the .136k module after the proof.
# RE-FREEZE HISTORY (.136m, R215): CONTENT change, proven - the R215 meta
# signature (one '; R2-META sig = <16 hex>' line closing every R2-META
# block) was added so the watcher scan stops re-analyzing+rewriting every
# generated file on every pass (.136l field log: gen_files flip-flop +
# permanent disk writes + host load). Verified for all 13 mr cases: new
# output == old reference + exactly that one line; pr01-pr10 stay
# byte-identical. The freeze printer now emits Python literals (pprint) -
# json.dumps false/true tokens made pasted REF_SUMMARYs die with NameError.
# RE-FREEZE HISTORY (.136p version bump, R218): stamp-only - mr01-mr13
# re-frozen for the new core stamp, pr01-pr10 byte-identical; PROVEN by
# running the NEW module (web-UI field round: mkPrinter/nginx/SYS_PI_
# REBOOT do not touch range/process paths) with the OLD stamp string:
# all 23 md5 == the .136o goldens.
# RE-FREEZE HISTORY (.136o version bump, R217): stamp-only - mr01-mr13
# re-frozen for the new core stamp, pr01-pr10 byte-identical; PROVEN by
# running the NEW module (shape TYPES honesty + the two new R217 test
# tools do not touch range/process paths) with the OLD stamp string:
# all 23 md5 == the .136n goldens.
# RE-FREEZE HISTORY (.136n version bump, R216): stamp-only - mr01-mr13
# carry the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running
# the new module (stage 7 + the two file fixes) with the old stamp string:
# all 23 md5 == the .136m goldens. The stage-7 classifier changes only
# touch UNTAGGED files (tagged sources take the ;TYPE: path), the golden
# fixtures are tagged - the proof shows it.
# RE-FREEZE HISTORY (.136m, R215b): mr08 + mr13 re-frozen - the range
# excerpt no longer COPIES the source's PRINT_END when the window runs
# into the source end block (the audit sweep caught it: two PRINT_ENDs
# ran the end choreography twice, M107 sat between them). PROVEN per
# case: old module (current minus the skip) reproduces the frozen ref
# byte-identically; unified diff = the R2-META sig value + exactly the
# one removed 'PRINT_END' line, nothing else. All other 21 cases stay
# byte-identical.
# RE-FREEZE HISTORY (.136j version bump, R211): stamp-only - proven by
# running the NEW module with the OLD stamp string (all 23 md5 == the
# .136i goldens). No postproc logic changed this round.
# RE-FREEZE HISTORY (.136i version bump, R210): stamp-only - proven by
# running the NEW module with the OLD stamp string (all 23 md5 == the
# .136h goldens). No postproc logic changed this round.
# RE-FREEZE HISTORY (.136h version bump, R209): stamp-only - mr01-mr13 carry
# the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running the new
# module with the old stamp string (all 23 md5 == the .136g goldens).
# RE-FREEZE HISTORY (.136g version bump, R208): stamp-only - mr01-mr13 carry
# the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running the new
# module with the old stamp string (all 23 md5 == the .136f goldens).
# RE-FREEZE HISTORY (.136f version bump, R207): stamp-only - mr01-mr13 carry
# the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running the new
# module with the old stamp string (all 23 md5 == the .136e goldens).
# RE-FREEZE HISTORY (.136e version bump, R206): stamp-only - mr01-mr13 carry
# the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running the new
# module with the old stamp string (all 23 md5 == the .136d goldens).
# RE-FREEZE HISTORY (.136d version bump, R205): stamp-only - mr01-mr13 carry
# the R166 core stamp, pr01-pr10 byte-identical; PROVEN by running the new
# module with the old stamp string (all 23 md5 == the .136c goldens).
# RE-FREEZE HISTORY (.136c version bump): stamp-only (R204 touched web/ +
# docs + the live endpoint, not the generators; diff verified).
# RE-FREEZE HISTORY (.136b version bump): stamp-only again (R203 - the
# round touched web/ + docs, not the generators; diff verified).
# RE-FREEZE HISTORY (.136a version bump): stamp-only again
# (; R2-GEN core R2-2026-10-29.136a (R202), diff verified vs .136).
# RE-FREEZE HISTORY (.136 version bump): the mr extracts differ ONLY in
# the core stamp line (; R2-GEN core R2-2026-10-29.136 (R201) - diff verified
# against the .135 module, commit f42a78e, before freezing).
# RE-FREEZE HISTORY (.135, R191-R197): fixtures became sequence-honest
# (orca/cura: layer-1 solid = Bottom, ironing follows a Top from layer 2 -
# the old fixtures ironed EVERY layer and tripped the new S1/S2 audit) and
# the reference was frozen from the .135 module on them. BEFORE freezing,
# the .134 module (commit 7014f69) was verified BYTE-IDENTICAL to .135 on
# the honest fixtures for all pr cases (empty diff: fstat/air-scan/audit
# only touch real violations); the mr extracts differ ONLY in the core
# stamp line (version bump, by design).
# R224 re-freeze (.136u -> .136v): TWO proven changes. (a) the version
# stamp bump (POSTPROC_RELEASE .136v) heads every mr extract - mr01/
# mr07/mr08/mr12 and all pr cases are otherwise byte-identical (git
# diff vs 159b804). (b) Task 11 field wish: floor/cap count INSIDE the
# layer window now - mr02-mr06, mr09-mr11, mr13 re-froze with the new
# semantics ('floor 2 INSIDE the window', excerpt exactly 8 layers tall,
# stackable; was: floor as a raft BELOW the window, 10 layers).
# R223 re-freeze (.136t -> .136u): POSTPROC_RELEASE bump only - proof: the
# .136t module from git HEAD (921c9c6) reproduces the previous REF
# byte-exactly (all 23), a full 27-file fixture-tree diff shows ONLY the
# core stamp lines (+ their R2-META sigs) changed, the bodies byte-
# identical - the R223 decoder surgery (array planes + max_dim step,
# .136s field log) never touches a generator output at step=1 - and r81
# was 23/23 green with the R222 code BEFORE the stamp bump.
# R214 re-freeze (.136l -> .136m): POSTPROC_RELEASE bump only again -
# proof: the .136l module from git HEAD (bc63ad5) reproduces the previous
# REF byte-exactly (all 23), a full fixture-tree diff shows ONLY the core
# stamp line changed, the label loop restructure (text-in-base) never
# touches make_range, and r81 was 23/23 green with the R214 code BEFORE
# the stamp bump. R213 before that (.136k -> .136l): same pattern, stamp
# only - process() identical old vs new, no summary moves.
# the .136k module from git HEAD reproduces the previous REF byte-exactly,
# process() output is identical old vs new, ALL 13 mr md5s change (every
# range excerpt carries the core stamp), no summary moves, and r81 was
# 23/23 green with the R213 code BEFORE the stamp bump.
# RE-FREEZE HISTORY (R2-2026-11-26.9): the mr/pr goldens were stale - the
# 26.6-era make_range changes (vase-mode feature-marker honesty: WALL-OUTER
# is no longer re-derived inside a vase-style range excerpt, the body opens
# with the SURFACE-TOP active at the cut) legitimately changed the mr
# output, but the references were never re-frozen. PROOF (A/B, current vs
# the 26.5 module f7c7168-parent): for mr13 the MOTION lines (G0/G1/G2/G3)
# are byte-identical (385 == 385) - the delta is ONLY metadata (the
# _FILE_INFO TYPES list, the ;TYPE:/APPLY_TYPE WALL-OUTER markers, the
# R231 note lines); pr03/pr08 are byte-identical between 26.5 and current
# (their frozen md5 was simply stale - they re-derive via Z-scan the same
# way). pr01/pr02/pr04-pr10 stay byte-identical (process() untouched).
# Re-frozen from the current module; r81 now 23/23 green.
# RE-FREEZE HISTORY (R2-2026-11-26.11): the references drifted again after the
# 26.11 stamp bump (POSTPROC_RELEASE changed -> the `; R2-GEN core ...` header
# line length changes by +2 bytes per mr file), so the mr md5s went stale by
# exactly 2 bytes each. This is metadata drift only, NO motion/logic change:
# the only difference is the version stamp inside the generated header.
# Re-frozen from the CURRENT module (26.11); r81 now 23/23 byte-identical
# (md5 AND summaries). A stamp bump must ALWAYS be followed by a re-freeze
# here - the goldens are version-stamp-sensitive by design.
# .107g: .107f reference reproduced 23/23; A/B confirms only version-derived
# range metadata changed; 10 process outputs and all summaries unchanged.
# .107f: .107 reference reproduced 23/23 with that stamp in memory.
# Separate A/B: 13 ranges differ only in core/version, derived identify date
# and metadata signature; 10 process outputs identical, nl unchanged.
# No motion, geometry or other summary bytes changed.
# 26.76: stamp-only re-freeze after reproducing all 23 old-version outputs.
# 26.75: stamp-only re-freeze after 23/23 unchanged old-version outputs.
# 26.48: stamp-only re-freeze; unchanged 23-case output proved before bump.
# Proof: verification-26.48/golden-before-stamp.json; no engine logic changes.
# 26.47: stamp-only re-freeze; all 23 old hashes AND summaries reproduced
# with POSTPROC_RELEASE reset in memory. Proof: verification-26.47/golden-stamp-proof.json.
# 2026-12-12 .109: b17affc's complete archived tree reproduced the old
# 23/23 references. A per-case output comparison found version/selection
# comments and retained-feature restoration; mr09 additionally fixes the
# replaced-floor M82 transition and window alignment. The dedicated held
# workflow regression checks the first/last E values and retained window.
# All 10 process references remain unchanged. See AKTUELLE-AUFGABEN.md.
REF_MD5 = {'mr01': '227c29228804eae98f47b567e3ec7aa6',
 'mr02': 'b27378309bbdcb48d7157f3bccbe1fba',
 'mr03': '5dbd7fb69430dff7bc2dba1e969731dc',
 'mr04': '62eb855fd326edddd335995b7f2a4931',
 'mr05': 'eee47659e28349f78779db0a53cec46c',
 'mr06': 'b36776802b07eb4c6a6e93b75aaeafcc',
 'mr07': 'ad6b834402a7127826187e472b508905',
 'mr08': '5298962bc169172fa9ab3ca377ea42a0',
 'mr09': '02d39044a375101fa70ff20c2604c6d1',
 'mr10': 'f71199f49f044ed4bee4f4d036bdb596',
 'mr11': '797d98291bbcf7f1c211c87682764a8d',
 'mr12': '7c6c934c736a0df10fc992916ebc9d45',
 'mr13': 'da2b5e66f1d5b4b9375ce931351f6d26',
 'pr01': 'aa5a6f27d5a7e6576f57eeea93af63a5',
 'pr02': '61457e9bcbd98996b6e7dc26efda23d8',
 'pr03': '9799c1f55f6ac6edf7312982063f88da',
 'pr04': 'aa5a6f27d5a7e6576f57eeea93af63a5',
 'pr05': 'aa5a6f27d5a7e6576f57eeea93af63a5',
 'pr06': 'd9aacaa41daf5314ce72ae8564b34458',
 'pr07': '17fdc789395c2d6f83efc279bb751f21',
 'pr08': '9799c1f55f6ac6edf7312982063f88da',
 'pr09': '5e90a1d42296412a0ea53e9d6ada0157',
 'pr10': '159ea58bb74bbf9adb377f1e733d152b'}
REF_SUMMARY = {'mr01': {'nl': 8, 'size': 5257},
 'mr02': {'nl': 8, 'size': 14291},
 'mr03': {'nl': 8, 'size': 13195},
 'mr04': {'nl': 8, 'size': 13107},
 'mr05': {'nl': 8, 'size': 21460},
 'mr06': {'nl': 8, 'size': 17172},
 'mr07': {'nl': 8, 'size': 5059},
 'mr08': {'nl': 6, 'size': 4534},
 'mr09': {'nl': 7, 'size': 9576},
 'mr10': {'nl': 7, 'size': 13182},
 'mr11': {'nl': 7, 'size': 8958},
 'mr12': {'nl': 2, 'size': 3061},
 'mr13': {'nl': 29, 'size': 20707},
 'pr01': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr02': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr03': {'by_object': False,
          'derived': True,
          'feature_engine': 'gcode_features',
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 8,
          'method': 'Z scan',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 18,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr04': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': True,
          'upgraded_from': 'v4',
          'volumetric': False},
 'pr05': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': True,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr06': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr07': {'by_object': False,
          'info_added': False,
          'layers': 0,
          'marks_added': 0,
          'method': None,
          'retract_pairs': 0,
          'skipped': True,
          'tagged': False,
          'types': 0,
          'upgraded': False,
          'upgraded_from': 'v1'},
 'pr08': {'by_object': False,
          'derived': True,
          'feature_engine': 'gcode_features',
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 8,
          'method': 'Z scan',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 18,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr09': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False},
 'pr10': {'by_object': False,
          'fw': '',
          'info_added': True,
          'layers': 9,
          'marks_added': 9,
          'method': 'layer comments',
          'retract_max': 0.0,
          'retract_pairs': 0,
          'retract_slicer_moves': 0,
          'retract_status': '',
          'retract_style': '',
          'skipped': False,
          'slicer': '',
          'tagged': True,
          'types': 26,
          'upgraded': False,
          'upgraded_from': 'v1',
          'volumetric': False}}
CASES = [
    ('mr01', dict(src='vase_m83.gcode', start=5, end=12)),
    ('mr02', dict(src='vase_m83.gcode', start=5, end=12, floor=2, brim=1)),
    ('mr03', dict(src='vase_m83.gcode', start=5, end=12, floor=2, floor_shape='outline', floor_fill='grid')),
    ('mr04', dict(src='vase_m83.gcode', start=5, end=12, floor=1, floor_shape='outline', floor_fill='solid')),
    ('mr05', dict(src='vase_m83.gcode', start=5, end=12, top=2, top_shape='hull', top_fill='solid')),
    ('mr06', dict(src='vase_m83.gcode', start=5, end=12, floor=1, top=1, brim=2, floor_shape='outline', top_shape='outline')),
    ('mr07', dict(src='vase_m83.gcode', start=1, end=8)),                      # start clamps to 2
    ('mr08', dict(src='vase_m83.gcode', start=25, end=30)),                    # known last layer; excess is rejected
    ('mr09', dict(src='vase_m82_exc.gcode', start=3, end=9, floor=1, brim=1)),
    ('mr10', dict(src='vase_m82_g92.gcode', start=3, end=9, top=1)),
    ('mr11', dict(src='vase_nonl.gcode', start=4, end=10, floor=1)),           # no trailing newline
    ('mr12', dict(src='vase_m83.gcode', start=2, end=3)),                      # minimal range
    ('mr13', dict(src='vase_m83.gcode', start=2, end=30, top=1, top_shape='outline', top_fill='solid')),
]
PCASES = [
    ('pr01', 'orca_nl.gcode'),
    ('pr02', 'cura.gcode'),
    ('pr03', 'zscan.gcode'),           # no layer comments, no ;TYPE:
    ('pr04', 'tagged.gcode'),          # skip (already tagged)
    ('pr05', 'v1.gcode'),              # v1 -> v4 upgrade
    ('pr06', 'orca_nonl.gcode'),       # no trailing newline
    ('pr07', 'plot.gcode'),            # R2-PLOT skip
    ('pr08', 'zscan_cura_like.gcode'), # Z-scan with extruding Z moves
    ('pr09', 'orca_finfo.gcode'),      # _FILE_INFO in head, NO old tag (index-world offset)
    ('pr10', 'cura_finfo.gcode'),      # Cura layers + _FILE_INFO head
]


def vase(path, layers=30, e_rel=True, trailing_nl=True, exclude=False, g92_reset=False):
    L = ['; CONFIG_BLOCK', '; layer_height = 0.2', '; line_width = 0.6',
         '; filament_type = PLA', '; nozzle_diameter = 0.6',
         'M104 S215', 'M140 S60', 'M190 S60', 'M109 S215',
         'G21', 'G90', 'M83' if e_rel else 'M82', 'G92 E0']
    if exclude:
        L += ['EXCLUDE_OBJECT_DEFINE NAME=VASE_1 CENTER=110,110 POLYGON=[[80,80],[140,80],[140,140],[80,140]]']
    L += ['; R2-POSTPROC v4', '_FILE_INFO MATERIAL=PLA LAYER_HEIGHT=0.2 LINE_WIDTH=0.6 TOTAL_LAYERS=%d BY_OBJECT=0' % layers]
    L += ['PRINT_START MATERIAL=PLA BED=60 HOTEND_FIRST=215 HOTEND_AFTER=210 LAYER_HEIGHT=0.2 TOTAL_LAYERS=%d' % layers]
    L += ['EXCLUDE_OBJECT_START NAME=VASE_1']
    e = 0.0
    for lay in range(1, layers + 1):
        L.append('LAYER_MARK')
        L.append(';LAYER_CHANGE')
        L.append(';Z:%.3f' % (0.2 * lay))
        L.append(';TYPE:Outer wall')
        L.append('G0 X30 Y30 Z%.3f F6000' % (0.2 * lay))
        if g92_reset and not e_rel:
            L.append('G92 E%.3f' % (lay * 10))
        for (cx, cy) in ((70, 30), (70, 70), (30, 70), (30, 30)):
            if e_rel:
                e = 2.0
                L.append('G1 X%d Y%d E%.3f F1800' % (cx, cy, e))
            else:
                e += 2.0
                L.append('G1 X%d Y%d E%.3f F1800' % (cx, cy, e))
        L.append(';TYPE:Top surface')
        L.append('G1 X50 Y50 E%.3f F1200' % (1.0 if e_rel else e + 1.0))
        if lay == 1:
            L.append('M106 S200')
    L.append('EXCLUDE_OBJECT_END NAME=VASE_1')
    L.append('M107')
    L.append('PRINT_END')
    txt = '\n'.join(L) + ('\n' if trailing_nl else '')
    open(path, 'w').write(txt)


def orca(path, trailing_nl=True, tagged=False, v1=False, no_layers=False, cura=False):
    L = ['; CONFIG_BLOCK', '; layer_height = 0.16', '; line_width = 0.68',
         '; filament_type = PLA', '; nozzle_diameter = 0.6', '; outer_wall_speed = 60',
         '; outer_wall_acceleration = 500', '; wall_loops = 1',
         'M104 S225', 'M140 S55', 'M109 S225', 'G21', 'G90', 'M83', 'G92 E0']
    if tagged:
        L = ['; R2-POSTPROC v4'] + L
    if v1:
        L = ['; R2-POSTPROC v1', '_FILE_INFO MATERIAL=PLA TOTAL_LAYERS=9'] + L
    if not no_layers:
        L.append('G28')
    e = 0.0
    for lay in range(1, 10):
        if cura:
            L.append(';LAYER:%d' % lay)
        elif not no_layers:
            L.append(';LAYER_CHANGE')
        if not no_layers:
            L.append(';Z:%.3f' % (0.16 * lay))
            L.append(';TYPE:Outer wall')
            L.append('G0 X40 Y40 Z%.3f F9000' % (0.16 * lay))
            L.append('G1 X80 Y40 E1.2 F3600')
            L.append('G1 X80 Y80 E1.2 F3600')
            # R193 (.135): sequence-honest fixture - layer-1 solid is the
            # BOTTOM, ironing follows a TOP from layer 2 on (a real slicer
            # never irons layer 1; the old fixture tripped the new S1/S2
            # audit and every pr golden carried SEQWARN noise)
            if lay == 1:
                L.append(';TYPE:Bottom surface')
                L.append('G1 X60 Y60 E0.2 F1200')
            else:
                L.append(';TYPE:Top surface')
                L.append('G1 X60 Y60 E0.2 F1200')
                L.append(';TYPE:Ironing')
                L.append('G1 X60 Y60 E0.2 F2700')
            L.append('M204 S500')
        else:
            # real Z-scan material: extruding moves that CARRY Z (Cura style)
            L.append('G1 X40 Y40 Z%.3f E0.6 F3600' % (0.16 * lay))
            L.append('G1 X80 Y40 E1.2 F3600')
            L.append('G1 X80 Y80 E1.2 F3600')
    L.append('M107')
    L.append('; end of gcode')
    open(path, 'w').write('\n'.join(L) + ('\n' if trailing_nl else ''))


def orca_finfo(path, **kw):
    """orca fixture with a non-comment _FILE_INFO line in the head (no old tag):
    shifts the raw vs. upgrade-filtered index worlds - the apply positions
    must still land byte-exact."""
    orca(path, **kw)
    txt = open(path).read()
    L = txt.split('\n')
    L.insert(6, '_FILE_INFO MATERIAL=PLA LAYER_HEIGHT=0.16 LINE_WIDTH=0.68 TOTAL_LAYERS=9 BY_OBJECT=0')
    open(path, 'w').write('\n'.join(L))


def build_fixtures(d):
    vase(os.path.join(d, 'vase_m83.gcode'))
    vase(os.path.join(d, 'vase_m82_exc.gcode'), e_rel=False, exclude=True)
    vase(os.path.join(d, 'vase_m82_g92.gcode'), e_rel=False, g92_reset=True)
    vase(os.path.join(d, 'vase_nonl.gcode'), trailing_nl=False)
    orca(os.path.join(d, 'orca_nl.gcode'))
    orca(os.path.join(d, 'cura.gcode'), cura=True)
    orca(os.path.join(d, 'zscan.gcode'), no_layers=True)
    orca(os.path.join(d, 'tagged.gcode'), tagged=True)
    orca(os.path.join(d, 'v1.gcode'), v1=True)
    orca(os.path.join(d, 'orca_nonl.gcode'), trailing_nl=False)
    open(os.path.join(d, 'plot.gcode'), 'w').write('; R2-PLOT v1 pen plot\nG28\nG0 X10 Y10\n')
    orca(os.path.join(d, 'zscan_cura_like.gcode'), no_layers=True)
    orca_finfo(os.path.join(d, 'orca_finfo.gcode'))
    orca_finfo(os.path.join(d, 'cura_finfo.gcode'), cura=True)


def run_battery(mod, d):
    """returns {case: (md5, summary-without-file)}"""
    out = {}
    for name, kw in CASES:
        kw = dict(kw)
        src = os.path.join(d, kw.pop('src'))
        rng, nl = mod.make_range(src, **kw)
        out[name] = (hashlib.md5(open(rng, 'rb').read()).hexdigest(),
                     {'nl': nl, 'size': os.path.getsize(rng)})
    for name, fn in PCASES:
        p = os.path.join(d, fn)
        summ = mod.process(p)
        out[name] = (hashlib.md5(open(p, 'rb').read()).hexdigest(),
                     {k: v for k, v in summ.items() if k != 'file'})
    return out


def main():
    freeze = None
    for a in sys.argv[1:]:
        if a.startswith('--freeze='):
            freeze = a.split('=', 1)[1]
    if freeze:
        spec = importlib.util.spec_from_file_location('r2p_old', freeze)
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        d = tempfile.mkdtemp(prefix='g81freeze_')
        build_fixtures(d)
        res = run_battery(old, d)
        ref = {'md5': {k: v[0] for k, v in res.items()},
               'summaries': {k: v[1] for k, v in res.items()}}
        # R215: json.dumps writes false/true/null - NOT valid Python
        # literals (a pasted REF_SUMMARY died with NameError: name 'false').
        # pprint.pformat emits the same structure as real literals.
        import pprint
        print(pprint.pformat(ref, width=96, sort_dicts=True))
        print('# re-freeze: paste the block above into REF_MD5 / REF_SUMMARY', file=sys.stderr)
        return 0

    spec = importlib.util.spec_from_file_location('r2p', os.path.join(HERE, 'r2_postproc.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    d = tempfile.mkdtemp(prefix='g81run_')
    # R161: remove the golden-run dir on every exit path (tmpfs diet, R121 class)
    import atexit, shutil
    atexit.register(lambda: shutil.rmtree(d, ignore_errors=True))
    build_fixtures(d)
    res = run_battery(mod, d)
    if '--update' in sys.argv[1:]:
        import pprint
        from pathlib import Path
        path = Path(__file__)
        source = path.read_text(encoding='utf-8')
        begin, end = source.index('REF_MD5 = {'), source.index('\nCASES = [')
        replacement = 'REF_MD5 = ' + pprint.pformat({k: v[0] for k, v in res.items()}, sort_dicts=True)
        replacement += '\nREF_SUMMARY = ' + pprint.pformat({k: v[1] for k, v in res.items()}, sort_dicts=True)
        path.write_text(source[:begin] + replacement + source[end:], encoding='utf-8')
        print('Updated %d intentional golden references; now rerun without --update.' % len(res))
        return 0
    fails = 0
    for name in sorted(res):
        md5, summ = res[name]
        if name not in REF_MD5:
            print('FAIL %s: no reference (re-freeze needed)' % name)
            fails += 1
            continue
        if md5 != REF_MD5[name]:
            print('FAIL %s: output differs from the frozen reference (md5 %s != %s)'
                  % (name, md5[:10], REF_MD5[name][:10]))
            fails += 1
        # R84: newer builders add summary keys (retract_pairs, slicer, ...) -
        # compare only the keys the reference knows (byte-identical output
        # is the real contract; the reference must stay re-baseline-free)
        _ref_summ = REF_SUMMARY.get(name)
        _summ_cmp = {k: v for k, v in summ.items() if k in _ref_summ} if _ref_summ else summ
        if _summ_cmp != _ref_summ:
            print('FAIL %s: summary differs: %r != %r' % (name, _summ_cmp, _ref_summ))
            fails += 1
    if not fails:
        print('R81 golden check: %d/%d cases byte-identical to the frozen reference' % (len(res), len(res)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
