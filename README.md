# thep-social

Đăng Instagram tự động cho The P Capital (@thepcapital). Quyết định D-054, 30/11/2026.

- `queue/ig_queue.json` — hàng đợi bài IG (giờ UTC). Thêm bài bằng `ig_queue.py` trên laptop Pacey (Pacey_OS/_AUTOMATION), không sửa tay.
- `media/` — ảnh/video của bài sắp đăng, phục vụ công khai qua GitHub Pages để Instagram tải về. Đăng xong có thể xoá.
- `publish_ig.py` — chạy trên GitHub Actions mỗi 15 phút (`.github/workflows/ig.yml`); lỗi thì GitHub email về chủ tài khoản.
- `token-check.yml` — kiểm token mỗi thứ Hai 08:00 Calgary.
- Secret `IG_TOKEN` = page token The P Capital (app Meta "The P Content"). Biến `IG_USER_ID` = 17841472006166037.

Repo công khai: chỉ chứa nội dung sẽ đăng công khai. Không đưa dữ liệu khách hay tài liệu nội bộ vào đây.
