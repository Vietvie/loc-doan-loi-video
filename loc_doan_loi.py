#!/usr/bin/env python3
"""Tim va cat cac doan man hinh loi (vd. man hinh ly ca phe) khoi video.

Cach dung:
    python3 loc_doan_loi.py                     # xu ly moi video trong video_goc/
    python3 loc_doan_loi.py video_goc/aura2.mp4 # chi 1 video
    python3 loc_doan_loi.py --chi-do            # chi do, khong cat (xem bao cao)

Nguyen ly:
  * Moi anh trong error_frame/ la 1 "anh mau" cua man hinh loi.
  * Video duoc giai ma o FPS thap, thu nho xuong 36x64 xam; moi khung hinh
    duoc so voi tung anh mau (sai khac trung binh tung diem anh, 0..255).
  * Khung nao du giong anh mau -> la loi. Cac khung loi lien tiep gop thanh doan.
  * Video moi duoc ghi vao thu muc dau ra (khong bao gio ghi de video goc),
    kem file bao cao .txt liet ke cac doan da cat.
Chi can ffmpeg/ffprobe, khong can thu vien Python nao them.
"""
import argparse
import os
import subprocess
import sys

W, H = 36, 64
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".avi", ".m4v", ".flv", ".ts")
IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(out.stdout.strip())


def thumb(path):
    out = run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1",
               "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
              capture_output=True)
    return out.stdout[:W * H]


def mad(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def scan(video, refs, fps):
    """Tra ve list (thoi_gian, khoang_cach_nho_nhat_toi_anh_mau)."""
    p = subprocess.Popen(["ffmpeg", "-v", "fatal", "-i", video, "-an",
                          "-vf", f"fps={fps},scale={W}:{H},format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n, res, size = 0, [], W * H
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        res.append((n / fps, min(mad(buf, r) for r in refs)))
        n += 1
        if n % (fps * 600) == 0:
            print(f"   ... da quet {n / fps / 60:.0f} phut", flush=True)
    p.wait()
    return res


def segments(scores, fps, thr, min_len, gap, pad, total):
    step = 1.0 / fps
    segs = []
    for t, d in scores:
        if d <= thr:
            if segs and t - segs[-1][1] <= gap + step:
                segs[-1][1] = t + step
            else:
                segs.append([t, t + step])
    out = []
    for s, e in segs:
        if e - s < min_len:
            continue
        out.append((max(0.0, s - pad), min(total, e + pad)))
    return out


def fmt(t):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"


def cut(video, segs, out_path, total, encoder):
    keep, cur = [], 0.0
    for s, e in segs:
        if s > cur:
            keep.append((cur, s))
        cur = max(cur, e)
    if cur < total:
        keep.append((cur, total))
    parts, labels = [], ""
    for i, (s, e) in enumerate(keep):
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];")
        labels += f"[v{i}][a{i}]"
    fc = "".join(parts) + f"{labels}concat=n={len(keep)}:v=1:a=1[v][a]"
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
    ap = argparse.ArgumentParser(description="Cat doan man hinh loi khoi video")
    ap.add_argument("videos", nargs="*", help="video can xu ly (mac dinh: ca video_goc/)")
    ap.add_argument("--anh-mau", default=os.path.join(here, "error_frame"))
    ap.add_argument("--dau-ra", default=os.path.join(here, "video_da_loc"))
    ap.add_argument("--fps", type=int, default=5, help="so khung/giay khi quet (5)")
    ap.add_argument("--nguong", type=float, default=20.0,
                    help="sai khac toi da de coi la loi, 0..255 (20)")
    ap.add_argument("--toi-thieu", type=float, default=1.0,
                    help="bo qua doan loi ngan hon N giay (1)")
    ap.add_argument("--gop", type=float, default=1.0,
                    help="gop 2 doan loi cach nhau <= N giay (1)")
    ap.add_argument("--dem", type=float, default=0.2,
                    help="cat rong them N giay moi dau doan (0.2)")
    ap.add_argument("--may-ma", choices=["chat-luong", "nhanh"], default="chat-luong",
                    help="chat-luong=libx264, nhanh=VideoToolbox cua Mac")
    ap.add_argument("--chi-do", action="store_true", help="chi do va bao cao, khong cat")
    a = ap.parse_args()

    refs = [thumb(os.path.join(a.anh_mau, f)) for f in sorted(os.listdir(a.anh_mau))
            if f.lower().endswith(IMG_EXT)]
    if not refs:
        sys.exit(f"Khong co anh mau nao trong {a.anh_mau}")
    videos = a.videos or [os.path.join(here, "video_goc", f)
                          for f in sorted(os.listdir(os.path.join(here, "video_goc")))
                          if f.lower().endswith(VIDEO_EXT)]
    os.makedirs(a.dau_ra, exist_ok=True)

    for v in videos:
        name = os.path.splitext(os.path.basename(v))[0]
        out_path = os.path.join(a.dau_ra, name + "_da_loc.mp4")
        if os.path.abspath(out_path) == os.path.abspath(v):
            sys.exit("Dau ra trung voi video goc, dung lai.")
        total = duration(v)
        print(f"== {v} ({fmt(total)})", flush=True)
        scores = scan(v, refs, a.fps)
        segs = segments(scores, a.fps, a.nguong, a.toi_thieu, a.gop, a.dem, total)
        removed = sum(e - s for s, e in segs)
        lines = [f"Video: {v}", f"Do dai goc: {fmt(total)}",
                 f"So doan loi: {len(segs)}  |  Tong cat: {fmt(removed)}",
                 f"Do dai con lai: {fmt(total - removed)}", ""]
        lines += [f"{i + 1:3d}. {fmt(s)} -> {fmt(e)}  ({e - s:.1f}s)"
                  for i, (s, e) in enumerate(segs)]
        report = "\n".join(lines)
        print(report, flush=True)
        with open(os.path.join(a.dau_ra, name + "_bao_cao.txt"), "w") as f:
            f.write(report + "\n")
        if a.chi_do:
            continue
        if not segs:
            print("   Khong co doan loi, bo qua.")
            continue
        print(f"   Dang ghi {out_path} ...", flush=True)
        cut(v, segs, out_path, total, a.may_ma)
        print(f"   Xong: {out_path} ({fmt(duration(out_path))})", flush=True)


if __name__ == "__main__":
    main()
