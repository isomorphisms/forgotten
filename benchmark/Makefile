.PHONY: check compare verify-source
export OMP_THREAD_LIMIT := 1
export MAGICK_THREAD_LIMIT := 1
export LC_ALL := C.UTF-8
MAGICK ?= magick
FONT ?= /usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf
TESSDATA ?= /usr/share/tesseract-ocr/5/tessdata
RESTORE ?= ../build/restore

check:
	mkdir -p run
	printf '%s  reference.txt\n' 186f072d25c6054ae322de0b3dec6d3e263ee8b2f7ed70bf1e0a0dcc0a12dd39 | sha256sum -c -
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror score.c -o run/score
	$(MAGICK) -background white -fill black -font "$(FONT)" -pointsize 34 -interline-spacing 6 -size 1220x "caption:$$(cat reference.txt)" -bordercolor white -border 90 -depth 8 -colorspace Gray run/clean.pgm
	$(MAGICK) run/clean.pgm -background white -rotate 2.2 -blur 0x1.2 -level 0%,100%,1.2 -fill '#8b8b8b' -colorize 30% -stroke none -fill 'rgba(80,70,60,0.55)' -draw 'ellipse 800,350 60,11 0,360 ellipse 350,430 40,10 0,360' -colorspace Gray -depth 8 run/damaged.pgm
	tesseract run/clean.pgm run/clean --tessdata-dir "$(TESSDATA)" -l eng --psm 6
	tesseract run/damaged.pgm run/damaged --tessdata-dir "$(TESSDATA)" -l eng --psm 6
	sed 's/Sherlock/Sher1ock/' reference.txt > run/control.txt
	printf 'candidate\tcharacter_edits\tcharacters\tCER\tword_edits\twords\tWER\n' > run/scores.tsv
	run/score reference.txt reference.txt >> run/scores.tsv
	run/score reference.txt run/control.txt >> run/scores.tsv
	run/score reference.txt /dev/null >> run/scores.tsv
	run/score reference.txt run/clean.txt >> run/scores.tsv
	run/score reference.txt run/damaged.txt >> run/scores.tsv
	awk 'NR==2 {bad=($$2!=0 || $$5!=0)} NR==3 {bad=bad || $$2!=1 || $$5!=1} NR==4 {bad=bad || $$4!=1 || $$7!=1} NR==5 {bad=bad || $$4>0.05 || $$7>0.1} END {exit (NR!=6 || bad)}' run/scores.tsv
	$(MAGICK) -version > run/runtime.txt
	tesseract --version >> run/runtime.txt
	sha256sum reference.txt score.c Makefile "$$(command -v "$(MAGICK)")" "$$(command -v tesseract)" "$(FONT)" "$(TESSDATA)/eng.traineddata" run/score run/clean.* run/damaged.* run/control.txt > run/input-output.sha256
	cat run/scores.tsv

compare: check
	"$(RESTORE)" --keep-angle < run/damaged.pgm > run/level.pgm 2>run/level.tsv
	tesseract run/level.pgm run/level --tessdata-dir "$(TESSDATA)" -l eng --psm 6
	run/score reference.txt run/level.txt >> run/scores.tsv
	"$(RESTORE)" < run/damaged.pgm > run/restored.pgm 2>run/restored.tsv
	tesseract run/restored.pgm run/restored --tessdata-dir "$(TESSDATA)" -l eng --psm 6
	run/score reference.txt run/restored.txt >> run/scores.tsv
	sha256sum "$(RESTORE)" run/level.* run/restored.* run/scores.tsv >> run/input-output.sha256
	cat run/scores.tsv

verify-source:
	test "$$(git hash-object "$(SOURCE)")" = 34a97fe3a74a668b7fb28a954734e60e921bf6cc
	sed -n '13p' "$(SOURCE)" | sed 's/^[[:space:]]*<p>//;s@</p>.*@@;s@</\?em>@@g;s/⁠//g' | cmp - reference.txt
