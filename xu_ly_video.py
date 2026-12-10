#!/usr/bin/env python3
"""Lam tron bo quy trinh cho video trong 1 lan ma hoa:
   1. cat doan man hinh loi (ly ca phe)   -- nhu loc_doan_loi.py
   2. cat doan im lang                     -- nhu cat_doan_im_lang.py
   3. chuan hoa theo chuan StreamGo Live   -- nhu chuan_hoa.py
Ket qua: video_da_loc/<ten goc>_chuan.mp4 va <ten goc>_chuan_bao_cao.txt.

Cach dung:
    python3 xu_ly_video.py                       # moi video trong video_goc/
    python3 xu_ly_video.py video_goc/aura2.mp4
    python3 xu_ly_video.py --chi-do              # chi do va bao cao, khong xuat video
    python3 xu_ly_video.py --khong-cat-im-lang   # chi cat cafe + chuan hoa
"""
import argparse
import math
import os
import sys
from fractions import Fraction

import cat_doan_im_lang as im
import chuan_hoa as ch
import loc_doan_loi as cf


def gop(cuts):
    """Gop cac doan (bat_dau, ket_thuc) chong len nhau."""
    out = []
    for s, e in sorted(cuts):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Cat cafe + cat im lang + chuan hoa")
    ap.add_argument("videos", nargs="*", help="video can xu ly (mac dinh: ca video_goc/)")
    ap.add_argument("--dau-ra", default=os.path.join(here, "video_da_loc"))
    ap.add_argument("--anh-mau", default=os.path.join(here, "error_frame"))
    ap.add_argument("--khong-cat-cafe", action="store_true")
    ap.add_argument("--khong-cat-im-lang", action="store_true")
    ap.add_argument("--nguong-cafe", type=float, default=20.0,
                    help="nhu --nguong cua loc_doan_loi.py (20)")
    ap.add_argument("--nguong", type=float, default=-40.0,
                    help="am thanh nho hon N dB coi la im lang (-40)")
    ap.add_argument("--toi-thieu", type=float, default=1.0,
                    help="chi cat doan im lang dai tu N giay (1)")
    ap.add_argument("--chua-lai", type=float, default=0.25,
                    help="giu lai N giay im lang o moi dau doan cat (0.25)")
    ap.add_argument("--chi-do", action="store_true", help="chi do va bao cao, khong xuat")
    a = ap.parse_args()
    if a.toi_thieu <= 2 * a.chua_lai:
        sys.exit("--toi-thieu phai lon hon 2 x --chua-lai")

    refs = []
    if not a.khong_cat_cafe:
        refs = [cf.thumb(os.path.join(a.anh_mau, f)) for f in sorted(os.listdir(a.anh_mau))
                if f.lower().endswith(cf.IMG_EXT)]
        if not refs:
            sys.exit(f"Khong co anh mau nao trong {a.anh_mau} (hoac dung --khong-cat-cafe)")
    videos = a.videos or [os.path.join(here, "video_goc", f)
                          for f in sorted(os.listdir(os.path.join(here, "video_goc")))
                          if f.lower().endswith(im.VIDEO_EXT)]
    outs = [ch.ten_chuan(v, a.dau_ra) for v in videos]
    if len(set(outs)) != len(outs):
        sys.exit("Co 2 video trung ten, se ghi de nhau. Hay doi ten truoc.")
    os.makedirs(a.dau_ra, exist_ok=True)

    ok = True
    for v, out_path in zip(videos, outs):
        if os.path.abspath(out_path) == os.path.abspath(v):
            sys.exit("Dau ra trung voi video goc, dung lai.")
        total = im.duration(v)
        fps, sr, n_samples, step = im.grid_of(v)
        n_cells = math.ceil(total / step)
        print(f"== {v} ({im.fmt(total)})", flush=True)

        cafe = []
        if refs:
            print("   Buoc 1: tim man hinh cafe ...", flush=True)
            scores = cf.scan(v, refs, 5)
            cafe = cf.segments(scores, 5, a.nguong_cafe, 1.0, 1.0, 0.2, total)
        cafe_cells = [(int(Fraction(s) // step), min(n_cells, math.ceil(Fraction(e) / step)))
                      for s, e in cafe]
        lang = []
        if not a.khong_cat_im_lang:
            print("   Buoc 2: tim doan im lang ...", flush=True)
            db = im.levels(v, float(step))
            lang = im.silences(db, float(step), a.nguong, a.toi_thieu, a.chua_lai, total)
        cuts = gop(cafe_cells + lang)
        removed = float(sum((e - s) * step for s, e in cuts))
        con_lai = total - removed

        lines = [f"Video: {v}", f"Do dai goc: {im.fmt(total)}",
                 f"Doan cafe: {len(cafe)} ({im.fmt(sum(e - s for s, e in cafe))})",
                 f"Doan im lang: {len(lang)} ({im.fmt(float(sum((e - s) * step for s, e in lang)))})"
                 f"  | nguong {a.nguong} dB, toi thieu {a.toi_thieu}s, chua lai {a.chua_lai}s",
                 f"Tong cat (sau khi gop): {im.fmt(removed)}",
                 f"Do dai con lai: {im.fmt(con_lai)}",
                 "Chuan hoa: 720x1280, 30fps, H.264 Main 4.0, 1500k, AAC 128k 48kHz stereo", ""]
        lines += [f"Cafe {i + 1}: {im.fmt(s)} -> {im.fmt(e)}  ({e - s:.1f}s)"
                  for i, (s, e) in enumerate(cafe)]
        lines += ["", "Cac doan cat (gom ca cafe va im lang):"]
        lines += [f"{i + 1:4d}. {im.fmt(s * step)} -> {im.fmt(e * step)}  "
                  f"({float((e - s) * step):.2f}s)" for i, (s, e) in enumerate(cuts)]
        print("\n".join("   " + x for x in lines[1:7]), flush=True)
        rep = os.path.splitext(out_path)[0] + "_bao_cao.txt"
        with open(rep, "w") as f:
            f.write("\n".join(lines) + "\n")
        print(f"   Bao cao: {rep}", flush=True)
        if a.chi_do:
            continue

        keep, cur = [], 0
        for s, e in cuts:
            if s > cur:
                keep.append((cur, s))
            cur = max(cur, e)
        if cur < n_cells:
            keep.append((cur, n_cells + 10))
        v_per = int(step * fps)
        ev = im.any_of([f"between(n,{s * v_per},{e * v_per - 1})" for s, e in keep])
        ea = im.any_of([f"between(n,{s},{e - 1})" for s, e in keep])
        fc = (f"[0:v]fps={fps},select='{ev}',setpts=N/FRAME_RATE/TB,{ch.VF_CHUAN}[v];"
              f"[0:a]asetnsamples=n={n_samples}:p=1,aselect='{ea}',"
              f"asetpts=N/SR/TB,{ch.AF_CHUAN}[a]")
        fc_file = out_path + ".filter.txt"
        with open(fc_file, "w") as f:
            f.write(fc)
        print(f"   Buoc 3: cat va chuan hoa -> {out_path} ...", flush=True)
        try:
            ch.ma_hoa(["-i", v, "-/filter_complex", fc_file,
                       "-map", "[v]", "-map", "[a]"], out_path)
        finally:
            os.remove(fc_file)
        print(f"   Xong: {out_path} ({im.fmt(im.duration(out_path))})", flush=True)
        ok &= ch.in_kiem_tra(out_path, con_lai)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
