#!/bin/bash
# v2.2 shared scripts: checkpoint helper, donor repair, handoff check, image log, file writer, Book Plan writer.
# Called by run_tests.sh after the v2.1 cases (it reuses their packages in tests/work). Prints one line per case.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(cd "$HERE/.." && pwd); F=$R/skills; T=$HERE/work; X=$T/v22
S1=$F/plan-book-visuals/scripts; S2=$F/produce-puzzle-artwork/scripts; S3=$F/prepare-game-ready-psb/scripts
rm -rf $X; mkdir -p $X; cd $X
res(){ printf "%-4s %-44s expect=%-4s got=%-4s %s\n" "$1" "$2" "$3" "$4" "$([ "$3" = "$4" ] && echo OK || echo MISMATCH)"; }
ex(){ "$@" >/tmp/v22.out 2>&1; echo $?; }      # exit code only
pf(){ [ "$1" = 0 ] && echo pass || echo fail; }
# ---------- shared copies ----------
res SYNC "shared script copies identical" pass $(pf $(ex python3 $R/shared/sync.py --check))
# ---------- 1. checkpoint helper ----------
cp -r $T/f2_A gA; cp -r $T/f2_S gS; cp -r $T/f1_B g1B; cp -r $T/f1_A g1A
res GATE "master, checklist not marked (exit 3)" 3 $(ex python3 $S2/gate.py check gA --gate master --version v01)
e=$(ex python3 $S2/gate.py check gA --gate master --version v01 --mark 1=pass --mark 2=pass --mark 3=pass --mark 4=fail:leg-hidden --mark 5=pass)
res GATE "occlusion BLOCKING line failed" fail $(pf $e)
res GATE "Approved-pilot of that blocked master" fail $(pf $(ex python3 $S2/gate.py log gA --gate master --version v01 --status Approved-pilot --reviewer T --evidence ok))
python3 $S2/gate.py check gA --gate master --version v02 --mark 1=pass --mark 2=pass --mark 3=pass --mark 4=pass --mark 5=pass >/dev/null
res GATE "approval without the reviewer's words" fail $(pf $(ex python3 $S2/gate.py log gA --gate master --version v02 --status Approved --reviewer T))
res GATE "master all lines pass, approval logged" pass $(pf $(ex python3 $S2/gate.py log gA --gate master --version v02 --status Approved --reviewer T --evidence "approve master v02"))
res GATE "approval of a version never reviewed" fail $(pf $(ex python3 $S2/gate.py log gA --gate master --version v09 --status Approved --reviewer T --evidence ok))
g=$(tail -1 gA/approval-log.csv | cut -d, -f1,3,4); res GATE "log row written in the exact format" pass $([ "$g" = "master,v02,Approved" ] && echo pass || echo fail)
res GATE "stage 0 drift: validator fails, blocked" fail $(pf $(ex python3 $S2/gate.py check gS --gate "stage 0" --version v01 --mark 1=pass --mark 2=pass --mark 3=pass --mark 4=pass))
res GATE "Approved-pilot of failing-validator stage 0" fail $(pf $(ex python3 $S2/gate.py log gS --gate "stage 0" --version v01 --status Approved-pilot --reviewer T --evidence "test quality"))
python3 $S2/gate.py check gA --gate objects --version v01 --mark 1=pass --mark 2=pass --mark 3=pass >/dev/null
mv gA/Layer_01 gA_L1; res GATE "files changed after the review sheet" fail $(pf $(ex python3 $S2/gate.py log gA --gate objects --version v01 --status Approved --reviewer T --evidence ok)); mv gA_L1 gA/Layer_01
M5="--mark 1=pass --mark 2=pass --mark 3=pass --mark 4=pass --mark 5=pass"
python3 $S1/gate.py check g1B --gate "visual references" --version VP-v01 $M5 >/dev/null
python3 $S1/gate.py log g1B --gate "visual references" --version VP-v01 --status Approved --reviewer T --evidence "approve VP-v01" >/dev/null
res GATE "Skill 1 Gate 2 logged in xlsx, --handoff" pass $(pf $(ex python3 $S1/validate_run_package.py g1B --handoff))
res GATE "Skill 1 Gate 2 with no earlier approvals" fail $(pf $(ex python3 $S1/gate.py check g1A --gate "visual references" --version VP-v01 $M5))
M4="--mark 1=pass --mark 2=pass --mark 3=pass --mark 4=pass"
res GATE "Skill 3 intake runs Skill 2 validator (ok)" pass $(pf $(ex python3 $S3/gate.py check s3a --skill2 $T/f2_A --gate intake --version v01 $M4))
res GATE "Skill 3 intake on Stage 0 drift package" fail $(pf $(ex python3 $S3/gate.py check s3b --skill2 $T/f2_S --gate intake --version v01 $M4))
res GATE "Skill 3 sample guidelines checkpoint" pass $(pf $(ex python3 $S3/gate.py check s3a --gate "sample guidelines" --version v01 --file $T/f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd --skill2 $T/f2_A --mapping $T/f3_good/id-mapping.csv --mark 1=pass))
python3 $S3/gate.py check s3a --gate "game import" --version v01 --mark 1=pass --mark 2=pass >/dev/null
res GATE "game import approved without evidence" fail $(pf $(ex python3 $S3/gate.py log s3a --gate "game import" --version v01 --status Approved --reviewer T --evidence ok))
# ---------- 5. handoff check ----------
cp -r $T/f2_A hA; cp -r $T/f2_Q hQ; python3 $S2/handoff.py seal hA >/dev/null; python3 $S2/handoff.py seal hQ >/dev/null
res HAND "sealed package arrives unchanged" pass $(pf $(ex python3 $S3/handoff.py verify hA --production))
mv hA/Layer_01/OBJ-03_log.png hA_x.png; res HAND "missing PNG in the handoff" fail $(pf $(ex python3 $S3/handoff.py verify hA)); mv hA_x.png hA/Layer_01/OBJ-03_log.png
cp hA/object_manifest.csv hA_m.csv; echo >> hA/object_manifest.csv; res HAND "manifest edited after sealing" fail $(pf $(ex python3 $S3/handoff.py verify hA)); cp hA_m.csv hA/object_manifest.csv
res HAND "pilot package, production intake" fail $(pf $(ex python3 $S3/handoff.py verify hQ --production))
res HAND "pilot package, pilot intake" pass $(pf $(ex python3 $S3/handoff.py verify hQ))
mkdir hN; res HAND "no handoff manifest" fail $(pf $(ex python3 $S3/handoff.py verify hN))
# ---------- 3. image intake and log ----------
mkdir -p iS1 iS2 raw; cp $T/f2_A/run.json iS2/; python3 $HERE/v22_fixtures.py ratio raw/n.png 1086 1448; python3 $HERE/v22_fixtures.py ratio raw/w.png 1024 1536; echo junk > raw/bad.png
res IMG "2:3 picture without a fit method" fail $(pf $(ex python3 $S1/image_log.py add iS1 --asset A --file raw/w.png --out "Visual References/Backgrounds/A.png"))
python3 $S1/image_log.py add iS1 --asset A --file raw/w.png --out "Visual References/Backgrounds/A.png" --fit crop >/dev/null
s=$(python3 -c "from PIL import Image;w,h=Image.open('iS1/Visual References/Backgrounds/A.png').size;print('pass' if w*4==h*3 else 'fail')"); res IMG "--fit crop gives an exact 3:4 file" pass $s
c=$(python3 -c "import csv;print(len(list(csv.DictReader(open('iS1/Visual References/image-calls.csv')))))"); res IMG "same file added twice counts one call" pass $([ "$c" = 1 ] && echo pass || echo fail)
res IMG "not an image (exit 2)" 2 $(ex python3 $S1/image_log.py add iS1 --asset B --file raw/bad.png --out x.png)
python3 $S1/image_log.py failed iS1 --asset C >/dev/null; python3 $S1/image_log.py failed iS1 --asset C >/tmp/v22.out; grep -q "2 failed image calls in a row" /tmp/v22.out && g=pass || g=fail; res IMG "2 failed calls in a row flagged" pass $g
for i in 3 4 5; do python3 $S1/image_log.py failed iS1 --asset C >/dev/null; done
res IMG "6th image call for one asset" fail $(pf $(ex python3 $S1/image_log.py add iS1 --asset C --file raw/n.png --out "Visual References/Backgrounds/C.png"))
python3 $S2/image_log.py add iS2 --asset master --file raw/n.png --out MASTER_ARTWORK_APPROVED.png --size 3000x4000 >/dev/null
s=$(python3 -c "import json;from PIL import Image;c=json.load(open('iS2/run.json'));print('pass' if c['source_size']=='1086x1448' and c['upscaler'] and Image.open('iS2/MASTER_ARTWORK_APPROVED.png').size==(3000,4000) else 'fail')"); res IMG "master upscaled, run.json source_size set" pass $s
cp -r $T/f1_E iE; rm "iE/Visual References/generation-log.csv"; mkdir iE_raw
(cd iE && find "Visual References" -name '*.png' | while read f; do b=$(basename "$f" .png); mv "$f" ../iE_raw/$b.png; case $f in *Backgrounds*) python3 $S1/image_log.py add . --asset $b --file ../iE_raw/$b.png --out "$f" --fit crop >/dev/null;; *) python3 $S1/image_log.py add . --asset $b --file ../iE_raw/$b.png --out "$f" --ratio any >/dev/null;; esac; done)
res IMG "2:3 backgrounds taken in through the log" pass $(pf $(ex python3 $S1/validate_run_package.py iE))
# ---------- 4. file writer and checker ----------
cp -r $T/f2_A aA; python3 $HERE/v22_fixtures.py layers aA aA/work/objects; rm -rf aA/Layer_0* aA/object_manifest.csv aA/layer_inventory.csv aA/FINAL_ARTWORK_APPROVED.psd aA/reconstruction.png
Z=OBJ-01,OBJ-02,OBJ-03,OBJ-04,OBJ-05,OBJ-06
res ASM "objects: tables built from the cut-outs" pass $(pf $(ex python3 $S2/assemble.py objects aA --from work/objects --z-order $Z))
e=$(ex python3 $S2/assemble.py psd aA); grep -q "all readers agree" /tmp/v22.out || e=1; res ASM "psd: written, reopened, validator passes" pass $(pf $e)
cp -r aA aB; rm aB/work/objects/OBJ-04_axe.png; res ASM "objects: one cut-out missing" fail $(pf $(ex python3 $S2/assemble.py objects aB --from work/objects --z-order $Z))
cp -r aA aC; python3 -c "
from PIL import Image;import json;im=Image.open('aC/work/objects/OBJ-05_chair.png');bb=im.getbbox();c=im.crop(bb);c.save('aC/work/objects/OBJ-05_chair.png');json.dump({'x':bb[0]+400,'y':bb[1]},open('aC/work/objects/OBJ-05_chair.json','w'))"
res ASM "objects: off canvas without an exception" fail $(pf $(ex python3 $S2/assemble.py objects aC --from work/objects --z-order $Z))
python3 $HERE/v22_fixtures.py gl $T/f3_good/PSD_WITH_GUIDELINES_REVIEW_v01.psd glA $S3
res ASM "game: guideline PSD from the pieces" pass $(pf $(ex python3 $S3/assemble.py game gm --skill2 $T/f2_A --guidelines glA))
e=$(ex python3 $S3/assemble.py game gm --skill2 $T/f2_A --guidelines glA --out FINAL_GAME_PRODUCTION.psb); v=$(head -c 6 gm/FINAL_GAME_PRODUCTION.psb | tail -c 2 | od -An -tx1 | tr -d ' ')
res ASM "game: real PSB (version 2), psb validator" pass $([ $e = 0 ] && [ "$v" = 0002 ] && echo pass || echo fail)
cp gm/PSD_WITH_GUIDELINES_REVIEW_v01.psd renamed.psb; res ASM "verify: PSD renamed to .psb" fail $(pf $(ex python3 $S3/assemble.py verify renamed.psb))
# ---------- 2. repair from donor ----------
python3 $HERE/v22_fixtures.py donor dn
e=$(ex python3 $S2/donor_patch.py stage0 --master dn/master.png --donor dn/donor_good.png --mask dn/mask.png --out dn/s0.png)
q=$(python3 -c "
import json,numpy as np;from PIL import Image
r=json.load(open('dn/s0.png.json'));o=np.asarray(Image.open('dn/s0.png'),float);t=np.asarray(Image.open('dn/stage0_true.png'),float);m=np.asarray(Image.open('dn/mask.png'))>127
print('pass' if r['pixels_changed_outside_allowed']==0 and np.abs(o-t)[m].mean()<12 else 'fail')")
res DONR "Stage 0 from a moved, rescaled, re-lit edit" pass $([ $e = 0 ] && echo $q || echo fail)
mkdir -p dr/Layer_01; cp dn/master.png dr/MASTER_ARTWORK_APPROVED.png; cp dn/s0.png dr/STAGE_0_APPROVED.png; cp dn/mask.png dr/STAGE_0_MASK.png
q=$(python3 -c "
from PIL import Image,ImageChops,ImageFilter
m=Image.open('dr/MASTER_ARTWORK_APPROVED.png').convert('RGB');s=Image.open('dr/STAGE_0_APPROVED.png').convert('RGB');k=Image.open('dr/STAGE_0_MASK.png').convert('L')
W,H=m.size;f=max(4,W//375);k=k.filter(ImageFilter.BoxBlur(f)).point(lambda v:255 if v>0 else 0)
d=ImageChops.subtract(ImageChops.difference(m,s).convert('L').point(lambda v:255 if v>24 else 0),k);print('pass' if d.histogram()[255]==0 else 'fail')")
res DONR "result passes the Stage 0 outside-mask rule" pass $q
res DONR "unrelated (mirrored) donor refused" fail $(pf $(ex python3 $S2/donor_patch.py stage0 --master dn/master.png --donor dn/donor_bad.png --mask dn/mask.png --out dn/bad.png))
e=$(ex python3 $S2/donor_patch.py object --master dn/master.png --donor dn/donor_obj.png --visible dn/obj_visible.png --add dn/obj_add.png --out dn/obj.png)
q=$(python3 -c "
import numpy as np;from PIL import Image
o=np.asarray(Image.open('dn/obj.png'));m=np.asarray(Image.open('dn/master.png'));v=np.asarray(Image.open('dn/obj_visible.png'))>127;a=np.asarray(Image.open('dn/obj_add.png'))>127
print('pass' if (o[...,:3][v]==m[v]).all() and (o[...,3][v|a]==255).all() and (o[...,3][~(v|a)]==0).all() else 'fail')")
res DONR "object: visible pixels kept, hidden part added" pass $([ $e = 0 ] && echo $q || echo fail)
# ---------- 6. Book Plan writer ----------
cp -r $T/f1_C bC; python3 $HERE/v22_fixtures.py plan bC plan.json; rm "bC/Book Plan.xlsx"; rm -rf bC/gates
python3 $S1/book_plan.py write bC --data plan.json >/dev/null
python3 $S1/gate.py check bC --gate "art direction" --version AD-v01 --mark 1=pass --mark 2=pass --mark 3=pass >/dev/null; python3 $S1/gate.py log bC --gate "art direction" --version AD-v01 --status Approved --reviewer T --evidence ok >/dev/null
python3 $S1/gate.py check bC --gate "book plan" --version BP-v01 $M5 >/dev/null; python3 $S1/gate.py log bC --gate "book plan" --version BP-v01 --status Approved --reviewer T --evidence ok >/dev/null
python3 $S1/book_plan.py fill bC >/dev/null
res BOOK "workbook written from data, then filled" pass $(pf $(ex python3 $S1/validate_run_package.py bC))
python3 -c "
import json;p=json.load(open('plan.json'));p['puzzles'][0]['Puzzel Title']='x';json.dump(p,open('b1.json','w'),default=str)
p=json.load(open('plan.json'));p['characters'][0]['Expression Count']=5;json.dump(p,open('b2.json','w'),default=str)
p=json.load(open('plan.json'))
for s in p['settings']: s['Recommended View']='Yes'
json.dump(p,open('b3.json','w'),default=str)"
mkdir bX; res BOOK "misspelt column name" fail $(pf $(ex python3 $S1/book_plan.py write bX --data b1.json))
res BOOK "typed count disagrees with the ID list" fail $(pf $(ex python3 $S1/book_plan.py write bX --data b2.json))
res BOOK "four views marked recommended" fail $(pf $(ex python3 $S1/book_plan.py write bX --data b3.json))
cp -r $T/f1_I bI; python3 $S1/book_plan.py fill bI >/dev/null
res BOOK "ratio typed in Excel (time) repaired" pass $(pf $(ex python3 $S1/validate_run_package.py bI))
