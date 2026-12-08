#!/bin/bash
# Rebuild every test package and run the FINAL fixed validators. Prints one line per case.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
F=$(cd "$HERE/../skills" && pwd); export F
T="$HERE/work"; mkdir -p "$T"; cp "$HERE"/*.py "$T"/
V1=$F/plan-book-visuals/scripts/validate_run_package.py; TPL="$F/plan-book-visuals/assets/Book Plan.xlsx"
V2=$F/produce-puzzle-artwork/scripts/validate-package.py
V3=$F/prepare-game-ready-psb/scripts/validate-guidelines.py
cd $T
res(){ printf "%-4s %-44s expect=%-4s got=%-4s %s\n" "$1" "$2" "$3" "$4" "$([ "$3" = "$4" ] && echo OK || echo MISMATCH)"; }
# ---------- Skill 1 ----------
mk(){ python3 -I s1_build.py "$TPL" $T/f1_$1 $2 >/dev/null; [ -n "${3:-}" ] && python3 -I s1_approve.py "$T/f1_$1/Book Plan.xlsx" $3 $4 ${5:-}; true; }
mk A happy; mk B happy BP-v01 Submitted; mk C happy BP-v01 Approved; mk D prop BP-v01 Submitted
mk E bg_2x3 BP-v01 Submitted; mk F dup_view BP-v01 Submitted; mk G happy BP-v02 Submitted; mk H happy BP-v01 Submitted x
mk I happy BP-v01 Submitted; python3 -I s1_ratio.py "$T/f1_I/Book Plan.xlsx"
rm -rf f1_J; cp -r f1_E f1_J; python3 -I - <<'PY'
from pathlib import Path
from PIL import Image
for p in Path('./f1_J/Visual References/Backgrounds').rglob('*.png'):
    im=Image.open(p); w,h=im.size; nw=w-(w%3); nh=nw*4//3
    if nh>h: nh=h-(h%4); nw=nh*3//4
    l=(w-nw)//2; t=(h-nh)//2; im.crop((l,t,l+nw,t+nh)).save(p)
import csv
g=Path('./f1_J/Visual References/generation-log.csv'); rows=list(csv.DictReader(g.open()))
for r in rows:
    q=Path('./f1_J')/r['file']; w,h=Image.open(q).size; r['final_width'],r['final_height'],r['method']=w,h,'crop'
with g.open('w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
PY
c1(){ python3 -I $V1 $T/f1_$1 ${3:-} >/dev/null 2>&1 && g=pass || g=fail; res S1 "$2" $4 $g; }
c1 A "no approvals logged" "" fail
c1 B "approved package" "" pass
c1 B "approved, Gate 2 only submitted, --handoff" --handoff fail
c1 C "Gate 2 approved, --handoff" --handoff pass
c1 D "recurring prop row (valid)" "" pass
c1 E "2:3 backgrounds" "" fail
c1 F "duplicate background view" "" fail
c1 G "Book Plan version mismatch" "" fail
c1 H "expression count != IDs" "" fail
c1 I "ratio typed in Excel (time)" "" fail
c1 J "2:3 fixed by 3:4 crop (valid)" "" pass
# wrong Recommended Background
rm -rf f1_K; cp -r f1_B f1_K; python3 -I -c "
import openpyxl;p='./f1_K/Book Plan.xlsx';wb=openpyxl.load_workbook(p);wb['Handoff Map']['E6']=wb['Handoff Map']['O6'].value;wb.save(p)"
c1 K "Recommended Background != recommended view" "" fail
# v2.1: generation log and pilot scope
mk L nolog BP-v01 Submitted; mk M badsize BP-v01 Submitted; mk N candidate BP-v01 Approved; mk O pilot BP-v01 Submitted; mk P pilot_noapproval BP-v01 Submitted; mk Q charcandidate BP-v01 Approved; mk R charunlogged BP-v01 Submitted
c1 L "no generation-log.csv" "" fail
c1 M "logged size != file size" "" fail
c1 N "gate2_candidate, before Gate 2" "" pass
c1 N "gate2_candidate left at --handoff" --handoff fail
c1 Q "character sheet candidate, before Gate 2" "" pass
c1 Q "character sheet candidate left at --handoff" --handoff fail
c1 R "character sheet not in generation log" "" fail
c1 O "pilot scope approved, PZ-02 skipped" "" pass
c1 P "out-of-scope row without Pilot approval" "" fail
# ---------- Skill 2 ----------
r2(){ python3 -I s2_build.py $T/f2_$1 $2 >/dev/null 2>&1; python3 -I s2_post.py $T/f2_$1 $3 $4 ${5:-}; }
r2 A happy 1_top yes; r2 B happy 1_bottom yes; r2 C happy none yes; r2 D small_canvas 1_top yes; r2 E empty_layer 1_top yes
r2 S stage0_drift 1_top yes; r2 T stage0_shadow 1_top yes; r2 U baked_yes 1_top yes; r2 F shifted 1_top yes; r2 G blank_layer 1_top yes; r2 H missing_png 1_top yes; r2 I happy 1_top no; r2 J happy 1_top yes halo; r2 M nosource 1_top yes
rm -rf f2_K; cp -r f2_A f2_K; python3 -I -c "
from psd_tools import PSDImage;p='./f2_K/FINAL_ARTWORK_APPROVED.psd';d=PSDImage.open(p);d[0].name='Background';d[-1].visible=True;d.save(p)"
c2(){ python3 -I $V2 $T/f2_$1 --stage $3 >/tmp/c2.json 2>&1; e=$?; [ $e = 0 ] && g=pass || { [ $e = 1 ] && g=fail || g=CRASH; }; res S2 "$2" $4 $g; }
c2 A "good package, objects stage" objects pass
c2 A "good package, psd stage" psd pass
c2 A "good package, handoff" handoff pass
c2 B "stacking conflict (round_stack 1_bottom)" objects fail
c2 C "round_stack missing -> DEFAULT 1_bottom" psd fail
c2 D "1024x1536 canvas" psd fail
c2 E "empty gameplay layer" psd fail
c2 F "object moved 150 px" psd fail
c2 G "blank gameplay_layer cell" psd fail
c2 H "missing PNG" psd fail
c2 I "no approval log, handoff" handoff fail
c2 J "2px edge halo (valid)" psd pass
c2 K "broken PSD (renamed Layer 0, master shown)" psd fail
c2 M "no source_size/upscaler (v2.1)" psd fail
c2 M "no source_size, objects stage still ok" objects pass
c2 A "good package, stage0 stage (v2.1 retest)" stage0 pass
c2 S "Stage 0 adds a door outside removed areas" stage0 fail
c2 S "Stage 0 drift also fails psd stage" psd fail
c2 T "removed shadow declared in STAGE_0_MASK.png" stage0 pass
c2 U "transforms_baked written as Yes (valid)" objects pass
for v in N O P; do rm -rf f2_$v; cp -r f2_A f2_$v; done
python3 -I - <<'PY'
import csv
from pathlib import Path
for v,hg,note in (('N','texture_fill',''),('O','completed','legs and back corners drawn, donor joined to master pixels'),('P','completed','')):
    p=Path(f'./f2_{v}/object_manifest.csv'); rows=list(csv.DictReader(p.open()))
    rows[0]['hidden_geometry']=hg; rows[0]['notes']=note
    with p.open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
PY
c2 N "hidden parts texture-filled (not drawn)" objects fail
c2 O "hidden parts completed, with note (valid)" objects pass
c2 P "hidden parts completed, no note" objects fail
# default round_stack is used with a visible note when the scene fits it
rm -rf f2_L; cp -r f2_A f2_L; python3 -I -c "
import json;p='./f2_L/run.json';c=json.load(open(p));c.pop('round_stack');json.dump(c,open(p,'w'))"
python3 -I $V2 $T/f2_L --stage psd > /tmp/l.json; grep -o 'using DEFAULT[^"]*' /tmp/l.json | head -1
# ---------- Skill 3 ----------
S2=$T/f2_A
for c in "1 f3_good 1_top" "1 f3_bottom 1_bottom" "4 f3_corners4 1_top"; do set -- $c; S3_CORNERS=$1 python3 -I s3_build.py $S2 $T/$2 $3 >/dev/null 2>&1; done
S3_CORNERS=1 S3_BROKEN=1 python3 -I s3_build.py $S2 $T/f3_broken 1_top >/dev/null 2>&1
cp f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd /tmp/renamed.psb
c3(){ f=$1; m=$2; shift 2; label=$1; exp=$2; shift 2; python3 -I $V3 $f $S2 $m "$@" >/tmp/c3.json 2>/dev/null; e=$?; [ $e = 0 ] && g=pass || g=fail; res S3 "$label" $exp $g; }
c3 f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_good/id-mapping.csv "good guideline PSD" pass --stage full
c3 f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_good/id-mapping.csv "good PSD, sample stage" pass --stage sample
c3 f3_bottom/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_bottom/id-mapping.csv "round groups in wrong order" fail --stage full
c3 f3_corners4/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_corners4/id-mapping.csv "colliding hints, sample stage" fail --stage sample
c3 f3_broken/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_broken/id-mapping.csv "GL_6 missing, GL_3 wrong layer" fail --stage full
c3 f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_good/id-mapping.csv "wrong colour (#FF0000 asked)" fail --stage full --color FF0000
c3 f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_good/id-mapping.csv "gl_position above_obj asked" fail --stage full --gl-position above_obj
c3 /tmp/renamed.psb f3_good/id-mapping.csv "PSD renamed to .psb" fail --stage psb
c3 f3_good/FINAL_GAME_PRODUCTION.psb f3_good/id-mapping.csv "header-flipped PSB" fail --stage psb
# ---------- v2.1 hotfix 2: no psd-tools (ChatGPT), bundled psdlite, pilot approvals ----------
for s in produce-puzzle-artwork prepare-game-ready-psb; do python3 -I $F/$s/scripts/psdlite.py --selftest >/tmp/st.txt 2>&1 && g=pass || g=fail; res LITE "psdlite selftest ($s)" pass $g; done
n2(){ python3 -I $T/nopt.py $V2 $T/f2_$1 --stage $3 >/tmp/c2.json 2>&1; e=$?; [ $e = 0 ] && g=pass || g=fail; grep -q Traceback /tmp/c2.json && g=CRASH; res S2 "$2" $4 $g; }
n2 A "no psd-tools: good PSD read by psdlite" psd pass
n2 K "no psd-tools: broken PSD caught by psdlite" psd fail
rm -rf f2_Q; cp -r f2_A f2_Q; python3 -I - <<'PY'
import csv
from pathlib import Path
p=Path('./f2_Q/approval-log.csv'); rows=list(csv.DictReader(p.open()))
for r in rows: r['status']='Approved-pilot'
with p.open('w',newline='') as f: w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
PY
c2 Q "pilot-only approvals, handoff" handoff fail
n3(){ f=$1; m=$2; shift 2; label=$1; exp=$2; shift 2; python3 -I $T/nopt.py $V3 $f $S2 $m "$@" >/tmp/c3.json 2>&1; e=$?; [ $e = 0 ] && g=pass || g=fail; grep -q Traceback /tmp/c3.json && g=CRASH; res S3 "$label" $exp $g; }
n3 f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_good/id-mapping.csv "no psd-tools: good guideline PSD" pass --stage full
n3 f3_broken/PSD_WITH_GUIDELINES_REVIEW_v01.psd f3_broken/id-mapping.csv "no psd-tools: GL_6 missing caught" fail --stage full
python3 -I - <<'PY'
import sys; import os; sys.path.insert(0,os.environ['F']+'/prepare-game-ready-psb/scripts')
import psdlite
d=psdlite.read('./f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd')
d.layers=[l for l in d.layers if l.name in ('BG','OBJ','GL')]
psdlite.write('/tmp/lite.psb', d.size, d.layers)
PY
c3 /tmp/lite.psb f3_good/id-mapping.csv "genuine PSB written by psdlite" pass --stage psb
n3 /tmp/lite.psb f3_good/id-mapping.csv "psdlite PSB, no psd-tools" pass --stage psb
# ---------- v2.2: shared helper scripts ----------
bash "$HERE/run_v22.sh"
