#!/usr/bin/env python3
"""Chuan hoa video theo chuan StreamGo Live va kiem tra ket qua.

Cach dung:
    python3 chuan_hoa.py video_da_loc/aura2_da_loc.mp4   # -> video_da_loc/aura2_da_loc_chuan.mp4
    python3 chuan_hoa.py --kiem-tra video_da_loc/aura2_chuan.mp4

Thong so (xem NguyenTac_ChuanHoaVideo.md):
  Hinh: 720x1280, 30 fps, H.264 Main 4.0, yuv420p, 1500 kbps (bo dem 3000k),
        keyframe moi 48 khung, khong B-frame. Giu ti le, vien den, can giua.
  Tieng: AAC 128 kbps, 48 kHz, stereo.   File: MP4, faststart, ten <goc>_chuan.mp4
Chuan hoa chi doi dinh dang, khong cat hay sua noi dung. Moi buoc cat
(cafe, im lang) phai lam truoc; xu_ly_video.py lam ca chuoi trong 1 lan ma hoa.
"""
import argparse
import json
import os
import subprocess
import sys

# Bo loc hinh va am thanh gan vao CUOI chuoi loc (sau cac buoc cat).
VF_CHUAN = ("scale=720:1280:force_original_aspect_ratio=decrease,"
            "pad=720:1280:(ow-iw)/2:(oh-ih)/2:black,fps=30,format=yuv420p")
AF_CHUAN = "aresample=48000:async=1:first_pts=0"
ENC_CHUAN = ["-c:v", "libx264", "-profile:v", "main", "-level", "4.0",
             "-preset", "medium", "-g", "48", "-keyint_min", "48",
             "-sc_threshold", "0", "-bf", "0",
             "-b:v", "1500k", "-maxrate", "1500k", "-bufsize", "3000k",
             "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
             "-movflags", "+faststart"]

MONG_DOI = {"video": {"codec_name": "h264", "profile": "Main", "level": "40",
                      "width": "720", "height": "1280", "pix_fmt": "yuv420p",
                      "r_frame_rate": "30/1"},
            "audio": {"codec_name": "aac", "sample_rate": "48000", "channels": "2"}}


def do_dai(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def ten_chuan(path, dau_ra):
    name = os.path.splitext(os.path.basename(path))[0]
    return os.path.join(dau_ra, name + "_chuan.mp4")


def ma_hoa(cmd_dau, out_path, enc=None):
    """Chay ffmpeg; neu loi hoac bi huy thi xoa file do dang (muc 4.7)."""
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", *cmd_dau,
                        *(ENC_CHUAN if enc is None else enc), out_path], check=True)
    except BaseException:
        if os.path.exists(out_path):
            os.remove(out_path)
        raise


def chuan_hoa(video, out_path):
    ma_hoa(["-i", video, "-map", "0:v:0", "-map", "0:a:0?",
            "-vf", VF_CHUAN, "-af", AF_CHUAN], out_path)


def kiem_tra(path, do_dai_mong_doi=None):
    """Tra ve list loi (rong = dat chuan), theo muc 6 cua nguyen tac."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,profile,level,width,height,pix_fmt,"
         "r_frame_rate,sample_rate,channels,bit_rate:format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    info = json.loads(out.stdout)
    streams = {}
    for st in info.get("streams", []):
        streams.setdefault(st.get("codec_type"), {k: str(v) for k, v in st.items()})
    dur = float(info.get("format", {}).get("duration", "nan"))
    loi = []
    if not path.lower().endswith("_chuan.mp4"):
        loi.append("ten file phai ket thuc bang _chuan.mp4")
    for typ, want in MONG_DOI.items():
        got = streams.get(typ)
        if not got:
            loi.append(f"thieu luong {typ}")
            continue
        for k, v in want.items():
            if got.get(k) != v:
                loi.append(f"{typ} {k}={got.get(k)} (can {v})")
    br = streams.get("video", {}).get("bit_rate", "N/A")
    if br.isdigit() and int(br) > 1600000:
        loi.append(f"video bit_rate={br} (can <= 1500000)")
    if do_dai_mong_doi is not None and dur is not None and abs(dur - do_dai_mong_doi) > 0.5:
        loi.append(f"do dai {dur:.2f}s khac mong doi {do_dai_mong_doi:.2f}s")
    return loi


def in_kiem_tra(path, do_dai_mong_doi=None):
    loi = kiem_tra(path, do_dai_mong_doi)
    if loi:
        print("   KHONG DAT CHUAN: " + "; ".join(loi), flush=True)
    else:
        print("   Dat chuan: 720x1280, 30fps, H.264 Main 4.0, yuv420p, "
              "AAC 48kHz stereo", flush=True)
    return not loi


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Chuan hoa video theo chuan StreamGo Live")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--dau-ra", default=os.path.join(here, "video_da_loc"))
    ap.add_argument("--kiem-tra", action="store_true",
                    help="chi kiem tra cac file da chuan hoa, khong ma hoa")
    a = ap.parse_args()
    ok = True
    for v in a.videos:
        print(f"== {v}", flush=True)
        if a.kiem_tra:
            ok &= in_kiem_tra(v)
            continue
        out_path = ten_chuan(v, a.dau_ra)
        if os.path.abspath(out_path) == os.path.abspath(v):
            sys.exit("Dau ra trung voi video goc, dung lai.")
        os.makedirs(a.dau_ra, exist_ok=True)
        chuan_hoa(v, out_path)
        print(f"   Xong: {out_path}", flush=True)
        ok &= in_kiem_tra(out_path, do_dai(v))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
