# Lọc đoạn lỗi trong video

Công cụ tự động tìm và cắt bỏ các đoạn màn hình lỗi đứng hình (ví dụ màn hình "tạm dừng" có ly cà phê khi livestream bị ngắt) ra khỏi video dài. Video gốc không bị thay đổi; video đã lọc được ghi ra thư mục riêng.

## Cách dễ nhất: bấm đúp `Xu ly video.command`

Trong Finder, bấm đúp file `Xu ly video.command`. Cửa sổ Terminal mở ra và hỏi lần lượt:

1. **Chọn video** trong `video_goc/`: Enter (hoặc `0`) để xử lý tất cả, `1` cho một video, `1 3 5` hoặc `1,3,5` cho nhiều video, `2-4` cho một dãy. Video nào đã có bản xử lý trong `video_da_loc/` thì hiện thêm chữ "(da co ban xu ly)".
2. **Chọn công việc** trong cùng menu như bên dưới (Enter = làm tất cả).

Trong lúc chạy, máy được giữ không ngủ. Chạy xong, thư mục `video_da_loc/` tự mở ra.

Lần đầu bấm đúp, nếu macOS chặn file thì bấm chuột phải vào file, chọn **Open**, rồi bấm **Open** lần nữa.

## Làm tất cả trong một lệnh

```bash
python3 xu_ly_video.py                       # hiện menu để chọn việc cần làm
python3 xu_ly_video.py --buoc tat-ca         # làm tất cả các bước
python3 xu_ly_video.py --buoc cafe           # chỉ cắt cốc cà phê
python3 xu_ly_video.py --buoc im-lang        # chỉ cắt đoạn im lặng
python3 xu_ly_video.py --buoc cafe,im-lang   # cắt cả hai, không chuẩn hóa
python3 xu_ly_video.py --buoc chuan-hoa      # chỉ chuẩn hóa
python3 xu_ly_video.py --buoc tat-ca video_goc/aura2.mp4   # chỉ một video
python3 xu_ly_video.py --buoc tat-ca --chi-do              # chỉ đo và ghi báo cáo
```

Chạy không có `--buoc` thì công cụ hiện menu:

```
Chon cong viec:
  1. Lam tat ca: cat cafe + cat im lang + chuan hoa
  2. Chi cat coc cafe
  3. Chi cat doan im lang
  4. Cat cafe + cat im lang (khong chuan hoa)
  5. Chi chuan hoa
Nhap so (Enter = 1):
```

Các bước được chọn chạy theo đúng thứ tự: cắt cà phê, cắt im lặng, rồi chuẩn hóa theo chuẩn StreamGo Live. Tất cả chỉ qua **một lần mã hóa**. Kết quả nằm trong `video_da_loc/`, kèm file báo cáo cùng tên:

| Bước đã chọn | File ra |
|---|---|
| có chuẩn hóa | `<tên gốc>_chuan.mp4` (tự kiểm tra và báo "Dat chuan") |
| chỉ cắt cà phê | `<tên gốc>_bo_cafe.mp4` |
| chỉ cắt im lặng | `<tên gốc>_bo_im_lang.mp4` |
| cắt cả hai, không chuẩn hóa | `<tên gốc>_bo_cafe_im_lang.mp4` |

Tùy chọn thêm: `--nguong-cafe N`, và `--nguong`, `--toi-thieu`, `--chua-lai` giống công cụ cắt im lặng bên dưới.

Các phần sau mô tả từng công cụ riêng lẻ.

## Cách hoạt động

1. Bạn đặt một hoặc vài **ảnh mẫu** của màn hình lỗi vào thư mục `error_frame/`.
2. Công cụ quét video (mặc định 5 khung hình/giây), thu nhỏ từng khung và so với các ảnh mẫu.
3. Các khung đủ giống ảnh mẫu được đánh dấu là lỗi. Những khung lỗi liền nhau được gộp thành một đoạn. Một video có bao nhiêu đoạn lỗi thì công cụ cắt hết bấy nhiêu.
4. Các phần còn lại được nối thành video mới, kèm một file báo cáo liệt kê từng đoạn đã cắt.

## Yêu cầu

- Python 3 (bản có sẵn trên macOS là đủ), không cần cài thêm thư viện Python.
- [ffmpeg](https://ffmpeg.org/) và ffprobe. Trên macOS: `brew install ffmpeg`.

## Cấu trúc thư mục

```
.
├── loc_doan_loi.py     # công cụ
├── video_goc/          # video gốc cần lọc (.mp4, .mov, .mkv, ...)
├── error_frame/        # ảnh mẫu của màn hình lỗi (.png, .jpg, ...)
└── video_da_loc/       # kết quả (tự tạo khi chạy)
```

## Chuẩn bị ảnh mẫu

Mở video, tìm một thời điểm đang hiện màn hình lỗi, rồi chụp lại khung hình đó. Ví dụ, màn hình lỗi đang hiện ở giây thứ 2150:

```bash
ffmpeg -ss 2150 -i video_goc/ten_video.mp4 -frames:v 1 error_frame/loi_1.png
```

Nếu có nhiều kiểu màn hình lỗi khác nhau, mỗi kiểu một ảnh.

## Sử dụng

Mở Terminal trong thư mục chứa công cụ.

Xử lý tất cả video trong `video_goc/`:

```bash
python3 loc_doan_loi.py
```

Chỉ xử lý một video:

```bash
python3 loc_doan_loi.py video_goc/ten_video.mp4
```

Chỉ dò và ghi báo cáo, chưa cắt (nên chạy thử bước này trước):

```bash
python3 loc_doan_loi.py --chi-do
```

Kết quả cho mỗi video nằm trong `video_da_loc/`:

- `ten_video_da_loc.mp4`: video đã cắt bỏ đoạn lỗi
- `ten_video_bao_cao.txt`: danh sách các đoạn đã cắt (giờ bắt đầu, kết thúc, độ dài)

Ví dụ báo cáo:

```
Do dai goc: 01:51:54.607
So doan loi: 1  |  Tong cat: 00:03:16.200
Do dai con lai: 01:48:38.407

  1. 00:34:29.600 -> 00:37:45.800  (196.2s)
```

## Tùy chọn

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--anh-mau DIR` | `error_frame` | thư mục chứa ảnh mẫu |
| `--dau-ra DIR` | `video_da_loc` | thư mục ghi kết quả |
| `--fps N` | `5` | số khung hình/giây khi quét; tăng lên để cắt chính xác hơn, giảm xuống để quét nhanh hơn |
| `--nguong N` | `20` | độ sai khác tối đa (0–255) để coi một khung là lỗi; tăng nếu bỏ sót, giảm nếu cắt nhầm |
| `--toi-thieu N` | `1` | bỏ qua đoạn lỗi ngắn hơn N giây |
| `--gop N` | `1` | gộp hai đoạn lỗi cách nhau không quá N giây |
| `--dem N` | `0.2` | cắt rộng thêm N giây ở mỗi đầu đoạn lỗi |
| `--may-ma` | `chat-luong` | `chat-luong` dùng libx264; `nhanh` dùng bộ mã hóa phần cứng VideoToolbox của Mac |
| `--chi-do` | | chỉ dò và báo cáo, không xuất video |

Ví dụ, cắt cả những đoạn lỗi rất ngắn:

```bash
python3 loc_doan_loi.py --toi-thieu 0.3
```

## Thời gian xử lý

Trên một máy Mac Apple Silicon, với video dọc 720x1280 dài gần 2 tiếng:

- Bước quét: khoảng 1–2 phút.
- Bước xuất video: khoảng 11 phút. Dùng `--may-ma nhanh` để nhanh hơn.

## Lưu ý

- Công cụ không bao giờ ghi đè video gốc.
- Video được mã hóa lại để vết cắt chính xác đến từng khung hình, nên file mới có thể to hoặc nhỏ hơn bản gốc.
- Nên chạy `--chi-do` và xem báo cáo trước khi xuất video, nhất là khi dùng ảnh mẫu mới.

# Cắt đoạn im lặng

`cat_doan_im_lang.py` cắt bỏ những đoạn không ai nói (âm thanh nhỏ hơn một ngưỡng trong một khoảng đủ dài). Mặc định chỉ cắt khi ngừng nói từ 3 giây trở lên, và chừa lại 0,4 giây im lặng ở hai đầu mỗi vết cắt, nên chỗ ngừng ngắn giữa các câu vẫn được giữ và nhịp nói nghe tự nhiên. Ở mỗi chỗ nối, tiếng nhỏ dần rồi to dần trong 0,03 giây để không nghe tiếng "tách". Hình với tiếng luôn khớp nhau dù cắt hàng trăm đoạn.

```bash
python3 cat_doan_im_lang.py --chi-do                    # chỉ đo, xem báo cáo trước
python3 cat_doan_im_lang.py video_goc/ten_video.mp4     # cắt một video
python3 cat_doan_im_lang.py --nguong -45 --toi-thieu 5  # cắt ít hơn
```

Kết quả nằm trong `video_da_loc/`: `ten_video_bo_im_lang.mp4` và `ten_video_im_lang_bao_cao.txt`.

| Tùy chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `--nguong N` | `-40` | âm thanh nhỏ hơn N dB coi là im lặng; số càng gần 0 thì cắt càng nhiều |
| `--toi-thieu N` | `3` | chỉ cắt đoạn im lặng dài từ N giây |
| `--chua-lai N` | `0.4` | giữ lại N giây im lặng ở mỗi đầu vết cắt |
| `--dau-ra DIR` | `video_da_loc` | thư mục ghi kết quả |
| `--may-ma` | `chat-luong` | như công cụ trên |
| `--chi-do` | | chỉ đo và báo cáo, không xuất video |

Có thể chạy công cụ này trên video đã lọc màn hình lỗi, ví dụ `python3 cat_doan_im_lang.py video_da_loc/ten_video_da_loc.mp4`.

# Chuẩn hóa video (chuẩn StreamGo Live)

`chuan_hoa.py` chỉ đổi định dạng, không cắt hay sửa nội dung:

- Hình: 720×1280, 30 fps, H.264 Main 4.0, yuv420p, 1500 kbps (bộ đệm 3000 kb), keyframe mỗi 48 khung, không B-frame. Hình giữ tỉ lệ, nằm giữa, phần trống lấp viền đen.
- Tiếng: AAC 128 kbps, 48 kHz, stereo.
- File: MP4, bật faststart, tên `<tên gốc>_chuan.mp4`.

```bash
python3 chuan_hoa.py video_da_loc/ten_video.mp4             # chuẩn hóa một file có sẵn
python3 chuan_hoa.py --kiem-tra video_da_loc/ten_video_chuan.mp4  # chỉ kiểm tra
```

Nếu ffmpeg báo lỗi hoặc bạn bấm dừng giữa chừng, file dở dang sẽ tự được xóa. Mọi bước cắt phải làm trước khi chuẩn hóa; `xu_ly_video.py` đã làm đúng thứ tự này.
