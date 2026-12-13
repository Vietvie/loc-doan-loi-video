#!/usr/bin/env python3
"""Lam tron bo quy trinh cho video trong 1 lan ma hoa:
   1. cat doan man hinh loi (ly ca phe)   -- nhu loc_doan_loi.py
   2. cat doan im lang                     -- nhu cat_doan_im_lang.py
   3. chuan hoa theo chuan StreamGo Live   -- nhu chuan_hoa.py
Co the chon chi lam mot so buoc bang --buoc, hoac chay khong co --buoc de
chon tu menu.

Cach dung:
    python3 xu_ly_video.py                          # hien menu chon buoc
    python3 xu_ly_video.py --buoc tat-ca            # ca 3 buoc -> <ten>_chuan.mp4
    python3 xu_ly_video.py --buoc cafe              # chi cat cafe -> <ten>_bo_cafe.mp4
    python3 xu_ly_video.py --buoc im-lang           # chi cat im lang -> <ten>_bo_im_lang.mp4
    python3 xu_ly_video.py --buoc cafe,im-lang      # cat ca hai, khong chuan hoa
    python3 xu_ly_video.py --buoc chuan-hoa         # chi chuan hoa
    python3 xu_ly_video.py --buoc tat-ca --chi-do   # chi do va bao cao, khong xuat
"""
import argparse
import math
import os
import sys
from fractions import Fraction

import cat_doan_im_lang as im
import chuan_hoa as ch
import loc_doan_loi as cf


BUOC = ("cafe", "im-lang", "chuan-hoa")
MENU = [("Lam tat ca: cat cafe + cat im lang + chuan hoa", {"cafe", "im-lang", "chuan-hoa"}),
        ("Chi cat coc cafe", {"cafe"}),
        ("Chi cat doan im lang", {"im-lang"}),
        ("Cat cafe + cat im lang (khong chuan hoa)", {"cafe", "im-lang"}),
        ("Chi chuan hoa", {"chuan-hoa"})]


def doc_buoc(text):
    if text is None:
        if not sys.stdin.isatty():
            return set(BUOC)
        print("Chon cong viec:")
        for i, (ten, _) in enumerate(MENU, 1):
            print(f"  {i}. {ten}")
        while True:
            c = input("Nhap so (Enter = 1): ").strip() or "1"
            if c.isdigit() and 1 <= int(c) <= len(MENU):
                return MENU[int(c) - 1][1]
            print("  Khong hop le, nhap lai.")
    chon = {x.strip() for x in text.split(",") if x.strip()}
    if "tat-ca" in chon:
        return set(BUOC)
    sai = chon - set(BUOC)
    if sai or not chon:
        sys.exit(f"--buoc khong hop le: {text}. Dung: cafe, im-lang, chuan-hoa, tat-ca "
                 "(co the ghep bang dau phay)")
    return chon


def ten_ra(video, dau_ra, buoc):
    if "chuan-hoa" in buoc:
        return ch.ten_chuan(video, dau_ra)
    name = os.path.splitext(os.path.basename(video))[0]
    duoi = {frozenset({"cafe"}): "_bo_cafe", frozenset({"im-lang"}): "_bo_im_lang",
            frozenset({"cafe", "im-lang"}): "_bo_cafe_im_lang"}[frozenset(buoc)]
    return os.path.join(dau_ra, name + duoi + ".mp4")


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
    ap.add_argument("--buoc", help="cac buoc can lam: cafe, im-lang, chuan-hoa, tat-ca; "
                    "ghep bang dau phay. Bo trong thi hien menu chon")
    ap.add_argument("--nguong-cafe", type=float, default=20.0,
                    help="nhu --nguong cua loc_doan_loi.py (20)")
    ap.add_argument("--nguong", type=float, default=-40.0,
                    help="am thanh nho hon N dB coi la im lang (-40)")
    ap.add_argument("--toi-thieu", type=float, default=3.0,
                    help="chi cat doan im lang dai tu N giay (3)")
    ap.add_argument("--chua-lai", type=float, default=0.4,
                    help="giu lai N giay im lang o moi dau doan cat (0.4)")
    ap.add_argument("--chi-do", action="store_true", help="chi do va bao cao, khong xuat")
    a = ap.parse_args()
    buoc = doc_buoc(a.buoc)
    print("Se lam: " + ", ".join(b for b in BUOC if b in buoc), flush=True)
    if a.toi_thieu <= 2 * a.chua_lai:
        sys.exit("--toi-thieu phai lon hon 2 x --chua-lai")

    refs = []
    if "cafe" in buoc:
        refs = [cf.thumb(os.path.join(a.anh_mau, f)) for f in sorted(os.listdir(a.anh_mau))
                if f.lower().endswith(cf.IMG_EXT)]
        if not refs:
            sys.exit(f"Khong co anh mau nao trong {a.anh_mau} (hoac bo buoc cafe)")
    videos = a.videos or [os.path.join(here, "video_goc", f)
                          for f in sorted(os.listdir(os.path.join(here, "video_goc")))
                          if f.lower().endswith(im.VIDEO_EXT)]
    outs = [ten_ra(v, a.dau_ra, buoc) for v in videos]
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
        if "im-lang" in buoc:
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
                 ("Chuan hoa: 720x1280, 30fps, H.264 Main 4.0, 1500k, AAC 128k 48kHz stereo"
                  if "chuan-hoa" in buoc else "Khong chuan hoa"), ""]
        lines += [f"Cafe {i + 1}: {im.fmt(s)} -> {im.fmt(e)}  ({e - s:.1f}s)"
                  for i, (s, e) in enumerate(cafe)]
        lines += ["", "Cac doan cat (gom ca cafe va im lang):"]
        lines += [f"{i + 1:4d}. {im.fmt(s * step)} -> {im.fmt(e * step)}  "
                  f"({float((e - s) * step):.2f}s)" for i, (s, e) in enumerate(cuts)]
        print("\n".join("   " + x for x in lines[1:7]), flush=True)
        rep = os.path.splitext(out_path)[0] + "_bao_cao.txt"
        if buoc == {"chuan-hoa"}:
            if a.chi_do:
                continue
            print(f"   Chuan hoa -> {out_path} ...", flush=True)
            ch.chuan_hoa(v, out_path)
            print(f"   Xong: {out_path} ({im.fmt(im.duration(out_path))})", flush=True)
            ok &= ch.in_kiem_tra(out_path, total)
            continue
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
        chuan = "chuan-hoa" in buoc
        vf = "," + ch.VF_CHUAN if chuan else ""
        af = "," + ch.AF_CHUAN if chuan else ""
        fc = (f"[0:v]fps={fps},select='{ev}',setpts=N/FRAME_RATE/TB{vf}[v];"
              f"[0:a]{im.CANH_TIENG},asetnsamples=n={n_samples}:p=1,aselect='{ea}',"
              f"asetpts=N/SR/TB{im.lam_mem(keep, step, sr)}{af}[a]")
        fc_file = out_path + ".filter.txt"
        with open(fc_file, "w") as f:
            f.write(fc)
        print(f"   Buoc 3: {'cat va chuan hoa' if chuan else 'cat'} -> {out_path} ...",
              flush=True)
        enc = None if chuan else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                                  "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
        try:
            ch.ma_hoa(["-i", v, "-/filter_complex", fc_file,
                       "-map", "[v]", "-map", "[a]"], out_path, enc)
        finally:
            os.remove(fc_file)
        print(f"   Xong: {out_path} ({im.fmt(im.duration(out_path))})", flush=True)
        if chuan:
            ok &= ch.in_kiem_tra(out_path, con_lai)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
