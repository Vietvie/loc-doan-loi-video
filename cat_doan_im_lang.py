#!/usr/bin/env python3
"""Tim va cat cac doan im lang (khong ai noi) khoi video.

Cach dung:
    python3 cat_doan_im_lang.py                      # moi video trong video_goc/
    python3 cat_doan_im_lang.py video_goc/aura2.mp4  # chi 1 video
    python3 cat_doan_im_lang.py --chi-do             # chi do, khong cat (xem bao cao)
    python3 cat_doan_im_lang.py --nguong -45 --toi-thieu 5

Nguyen ly:
  * Am thanh duoc giai ma thanh mono 8 kHz, chia thanh tung khung ngan
    (bang 1 khung hinh video, vd. 0.05 s) va do do to (dBFS) tung khung.
  * Khung nao nho hon --nguong la "im lang". Cac khung im lang lien tiep
    dai tu --toi-thieu giay tro len thi bi cat, nhung chua lai --chua-lai giay
    o moi dau de loi noi khong bi cut cut.
  * O moi cho noi, tieng nho dan roi to dan trong 0.03 s de khong nghe tieng
    'tach'; hinh khong doi.
  * Video moi duoc ghi vao thu muc dau ra (khong bao gio ghi de video goc),
    kem file bao cao .txt liet ke cac doan da cat.
  * Moi diem cat duoc lam tron theo luoi khung hinh, va am thanh duoc chia
    thanh tung goi dung bang luoi do, nen hinh va tieng khong bi lech nhau
    du cat hang tram doan.
Chi can ffmpeg/ffprobe va Python 3 co san, khong can thu vien them.
"""
import argparse
import audioop
import math
import os
import subprocess
import sys
from fractions import Fraction

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".avi", ".m4v", ".flv", ".ts")
SR_DO = 8000  # tan so mau khi do do to
# Livestream hay bi hut mau am thanh (nhat la luc dung stream). Chen im lang vao
# cho hut de so mau khop moc thoi gian, neu khong tieng se lech hinh sau cho hut.
CANH_TIENG = "aresample=async=1:first_pts=0"
FADE = 0.03  # giay lam mem tieng o moi phia cho noi


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(path, stream, entry):
    out = run(["ffprobe", "-v", "error", "-select_streams", stream,
               "-show_entries", entry, "-of", "default=nw=1:nk=1", path],
              capture_output=True, text=True)
    return out.stdout.strip().splitlines()[0]


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(out.stdout.strip())


def grid_of(video):
    """Tra ve (fps, so_mau_am_thanh_moi_o, do_dai_o) sao cho 1 o luoi
    vua chua tron so khung hinh vua chua tron so mau am thanh."""
    fps = max(1, round(float(Fraction(probe(video, "v:0", "stream=r_frame_rate")))))
    sr = int(probe(video, "a:0", "stream=sample_rate"))
    m = fps // math.gcd(sr, fps)       # so khung hinh moi o luoi
    n = sr * m // fps                  # so mau am thanh moi o luoi
    return fps, sr, n, Fraction(m, fps)


def levels(video, step):
    """Do do to (dBFS) cua tung o dai `step` giay."""
    p = subprocess.Popen(["ffmpeg", "-v", "fatal", "-i", video, "-vn", "-af", CANH_TIENG,
                          "-ac", "1", "-ar", str(SR_DO), "-f", "s16le", "-"],
                         stdout=subprocess.PIPE)
    size = int(round(SR_DO * step)) * 2
    res = []
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        r = audioop.rms(buf, 2)
        res.append(20 * math.log10(r / 32768) if r else -120.0)
    p.wait()
    return res


def silences(db, step, thr, min_len, keep, total):
    """Tra ve list (bat_dau, ket_thuc) theo so o luoi can cat."""
    min_cells = math.ceil(min_len / step - 1e-9)
    keep_cells = math.ceil(keep / step - 1e-9)
    last = int(total / step)
    out, start = [], None
    for i, d in enumerate(db + [0.0]):
        if d < thr:
            if start is None:
                start = i
            continue
        if start is not None and i - start >= min_cells:
            s = 0 if start == 0 else start + keep_cells          # dau video: cat sat
            e = last if i >= len(db) else i - keep_cells         # cuoi video: cat sat
            if e > s:
                out.append((s, e))
        start = None
    return out


def fmt(t):
    h, r = divmod(float(t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def any_of(terms):
    """Noi cac dieu kien bang '+' theo cay can bang: bieu thuc phang qua dai
    lam ffmpeg bao loi 'Cannot allocate memory'."""
    if len(terms) == 1:
        return terms[0]
    m = len(terms) // 2
    return f"({any_of(terms[:m])}+{any_of(terms[m:])})"


def lam_mem(keep, step, sr, fade=FADE):
    """Bo loc lam mem tieng o moi cho noi (sau asetpts): tieng nho dan ve 0
    truoc cho noi va to dan len sau do, moi phia `fade` giay, de khong nghe
    tieng 'tach'. `keep` la cac doan giu lai (theo o luoi), theo thu tu."""
    joins, pos = [], 0
    for s, e in keep[:-1]:
        pos += e - s
        joins.append(float(pos * step))
    if not joins:
        return ""

    def tree(lo, hi):
        # Tim cho noi gan nhat bang chia doi: if() cua ffmpeg chi tinh nhanh
        # duoc chon, nen moi khung chi ton ~log2(so cho noi) phep tinh.
        if hi - lo == 1:
            return f"min(1,abs(t-{joins[lo]:.6f})/{fade})"
        m = (lo + hi) // 2
        mid = (joins[m - 1] + joins[m]) / 2
        return f"if(lt(t,{mid:.6f}),{tree(lo, m)},{tree(m, hi)})"

    # Chia tieng thanh khung ~1 ms de do to thay doi tron trong vong `fade`.
    return (f",asetnsamples=n={max(1, sr // 1000)}:p=0,"
            f"volume=eval=frame:volume='{tree(0, len(joins))}'")


def encode(video, keep_expr_v, keep_expr_a, fps, n_samples, out_path, encoder, mem=""):
    fc = (f"[0:v]fps={fps},select='{keep_expr_v}',setpts=N/FRAME_RATE/TB[v];"
          f"[0:a]{CANH_TIENG},asetnsamples=n={n_samples}:p=1,aselect='{keep_expr_a}',"
          f"asetpts=N/SR/TB{mem}[a]")
    fc_file = out_path + ".filter.txt"
    with open(fc_file, "w") as f:
        f.write(fc)
    venc = (["-c:v", "h264_videotoolbox", "-b:v", "6M"] if encoder == "nhanh"
            else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"])
    try:
        run(["ffmpeg", "-v", "error", "-stats", "-y", "-i", video,
             "-/filter_complex", fc_file, "-map", "[v]", "-map", "[a]",
             *venc, "-c:a", "aac", "-b:a", "192k",
             "-movflags", "+faststart", out_path])
    finally:
        os.remove(fc_file)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Cat doan im lang khoi video")
    ap.add_argument("videos", nargs="*", help="video can xu ly (mac dinh: ca video_goc/)")
    ap.add_argument("--dau-ra", default=os.path.join(here, "video_da_loc"))
    ap.add_argument("--nguong", type=float, default=-40.0,
                    help="am thanh nho hon N dB coi la im lang (-40)")
    ap.add_argument("--toi-thieu", type=float, default=3.0,
                    help="chi cat doan im lang dai tu N giay (3)")
    ap.add_argument("--chua-lai", type=float, default=0.4,
                    help="giu lai N giay im lang o moi dau doan cat (0.4)")
    ap.add_argument("--may-ma", choices=["chat-luong", "nhanh"], default="chat-luong",
                    help="chat-luong=libx264, nhanh=VideoToolbox cua Mac")
    ap.add_argument("--chi-do", action="store_true", help="chi do va bao cao, khong cat")
    a = ap.parse_args()
    if a.toi_thieu <= 2 * a.chua_lai:
        sys.exit("--toi-thieu phai lon hon 2 x --chua-lai")

    videos = a.videos or [os.path.join(here, "video_goc", f)
                          for f in sorted(os.listdir(os.path.join(here, "video_goc")))
                          if f.lower().endswith(VIDEO_EXT)]
    os.makedirs(a.dau_ra, exist_ok=True)

    for v in videos:
        name = os.path.splitext(os.path.basename(v))[0]
        out_path = os.path.join(a.dau_ra, name + "_bo_im_lang.mp4")
        if os.path.abspath(out_path) == os.path.abspath(v):
            sys.exit("Dau ra trung voi video goc, dung lai.")
        total = duration(v)
        fps, sr, n_samples, step = grid_of(v)
        print(f"== {v} ({fmt(total)}, {fps} hinh/giay, o luoi {float(step):.3f}s)",
              flush=True)
        db = levels(v, float(step))
        cuts = silences(db, float(step), a.nguong, a.toi_thieu, a.chua_lai, total)
        removed = sum((e - s) * step for s, e in cuts)
        lines = [f"Video: {v}", f"Do dai goc: {fmt(total)}",
                 f"Nguong: {a.nguong} dB | Im lang toi thieu: {a.toi_thieu}s | "
                 f"Chua lai moi dau: {a.chua_lai}s",
                 f"So doan cat: {len(cuts)}  |  Tong cat: {fmt(removed)}",
                 f"Do dai con lai: {fmt(total - float(removed))}", ""]
        lines += [f"{i + 1:4d}. {fmt(s * step)} -> {fmt(e * step)}  "
                  f"({float((e - s) * step):.2f}s)" for i, (s, e) in enumerate(cuts)]
        report = "\n".join(lines)
        print("\n".join(lines[:5]), flush=True)
        rep_path = os.path.join(a.dau_ra, name + "_im_lang_bao_cao.txt")
        with open(rep_path, "w") as f:
            f.write(report + "\n")
        print(f"   Bao cao chi tiet: {rep_path}")
        if a.chi_do:
            continue
        if not cuts:
            print("   Khong co doan im lang, bo qua.")
            continue
        n_cells = len(db) + 1
        keep, cur = [], 0
        for s, e in cuts:
            if s > cur:
                keep.append((cur, s))
            cur = e
        if cur < n_cells:
            keep.append((cur, n_cells + 10))
        v_per = int(step * fps)  # so khung hinh moi o luoi
        ev = any_of([f"between(n,{s * v_per},{e * v_per - 1})" for s, e in keep])
        ea = any_of([f"between(n,{s},{e - 1})" for s, e in keep])
        print(f"   Dang ghi {out_path} ...", flush=True)
        encode(v, ev, ea, fps, n_samples, out_path, a.may_ma, lam_mem(keep, step, sr))
        print(f"   Xong: {out_path} ({fmt(duration(out_path))})", flush=True)


if __name__ == "__main__":
    main()
