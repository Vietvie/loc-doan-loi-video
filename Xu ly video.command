#!/bin/bash
# Bam dup file nay trong Finder de xu ly video.
# 1. Chon video trong video_goc/ (mot, vai, hoac tat ca)
# 2. Chon cong viec (cat cafe, cat im lang, chuan hoa...)
# Ket qua nam trong video_da_loc/.

cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

dung_lai() {
    echo
    read -r -p "Nhan Enter de dong cua so..." _
    exit "${1:-0}"
}

for lenh in python3 ffmpeg ffprobe; do
    if ! command -v "$lenh" >/dev/null 2>&1; then
        echo "Khong tim thay '$lenh'. Cai ffmpeg bang: brew install ffmpeg"
        dung_lai 1
    fi
done

shopt -s nullglob nocaseglob
videos=()
for f in video_goc/*.{mp4,mov,mkv,avi,m4v,flv,ts}; do
    videos+=("$f")
done
shopt -u nocaseglob

if [ ${#videos[@]} -eq 0 ]; then
    echo "Thu muc video_goc/ chua co video nao. Hay chep video vao do roi chay lai."
    dung_lai 1
fi

echo "=============================================="
echo "  XU LY VIDEO"
echo "=============================================="
echo "Video trong video_goc/:"
for i in "${!videos[@]}"; do
    f="${videos[$i]}"
    ten="$(basename "$f")"
    ten="${ten%.*}"
    co_roi=""
    for r in video_da_loc/"$ten"_chuan.mp4 video_da_loc/"$ten"_bo_*.mp4; do
        if [ -e "$r" ]; then
            co_roi="  (da co ban xu ly)"
            break
        fi
    done
    printf "  %2d. %-40s %6s%s\n" $((i + 1)) "$(basename "$f")" \
        "$(du -h "$f" | cut -f1)" "$co_roi"
done
echo
echo "Chon video can xu ly:"
echo "  Enter hoac 0  = tat ca"
echo "  1             = chi video so 1"
echo "  1 3 5 / 1,3,5 = nhieu video"
echo "  2-4           = tu video 2 den 4"

while true; do
    read -r -p "Nhap lua chon: " chon || exit 1
    chon="${chon//,/ }"
    chon_list=()
    hop_le=1
    if [ -z "${chon// /}" ] || [ "${chon// /}" = "0" ]; then
        chon_list=("${videos[@]}")
    else
        for tu in $chon; do
            if [[ "$tu" =~ ^([0-9]+)-([0-9]+)$ ]]; then
                a=${BASH_REMATCH[1]}; b=${BASH_REMATCH[2]}
            elif [[ "$tu" =~ ^[0-9]+$ ]]; then
                a=$tu; b=$tu
            else
                hop_le=0; break
            fi
            if [ "$a" -lt 1 ] || [ "$b" -gt ${#videos[@]} ] || [ "$a" -gt "$b" ]; then
                hop_le=0; break
            fi
            for ((k = a; k <= b; k++)); do
                v="${videos[$((k - 1))]}"
                trung=0
                for x in "${chon_list[@]}"; do [ "$x" = "$v" ] && trung=1; done
                [ $trung -eq 0 ] && chon_list+=("$v")
            done
        done
    fi
    if [ $hop_le -eq 1 ] && [ ${#chon_list[@]} -gt 0 ]; then
        break
    fi
    echo "  Khong hop le, nhap lai (so tu 1 den ${#videos[@]})."
done

echo
echo "Se xu ly ${#chon_list[@]} video:"
for v in "${chon_list[@]}"; do echo "  - $(basename "$v")"; done
echo

# caffeinate: giu may khong ngu trong luc ma hoa.
caffeinate -i python3 xu_ly_video.py "${chon_list[@]}"
ma=$?

echo
if [ $ma -eq 0 ]; then
    echo "XONG. Ket qua nam trong video_da_loc/"
    open video_da_loc
else
    echo "Co loi hoac co video chua dat chuan (ma loi $ma). Xem thong bao phia tren."
fi
dung_lai $ma
