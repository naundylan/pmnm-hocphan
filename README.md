# Kho lưu trữ môn học: Phần mềm Mã nguồn Mở (`pmnm-hocphan`)

## 1. Thông tin sinh viên
- **Họ và tên:** Ngô Lê Nam Quyền
- **Mã sinh viên:** `23T1020436`
- **Lớp:** PMMNM N2

---

## 2. Chạy toàn bộ dự án (1 lệnh duy nhất)

```powershell
# Kích hoạt môi trường ảo (nếu chưa)
.\.venv\Scripts\Activate.ps1

# Khởi chạy Portal và toàn bộ 7 ứng dụng bài tập trên cùng 1 server
python main.py
```
Truy cập trình duyệt: **`http://127.0.0.1:5000/`**

*(Mỗi thư mục trong `apps/` vẫn có thể chạy độc lập bằng `python app.py` khi cần).*

---

## 3. Bản đồ thư mục & Tra cứu nhanh khi vấn đáp

| STT | Đường dẫn Web | Thư mục mã nguồn | Nội dung & Kiến thức chính |
| :---: | :--- | :--- | :--- |
| **Portal** | `/` | [`portal/`](portal/) | Trang chủ tổng hợp toàn bộ bài tập |
| **01** | `/chuong-03/` | [`apps/01_chuong03_sodiem/`](apps/01_chuong03_sodiem/) | Sổ điểm sinh viên, tìm kiếm, chuyển hướng 301, xuất CSV, REST API |
| **02** | `/libraryms/` | [`apps/02_chuong03_libraryms/`](apps/02_chuong03_libraryms/) | Quản lý thư viện sách (in-memory), lọc thể loại, chi tiết, API JSON |
| **03** | `/chuong-04/` | [`apps/03_chuong04_cafe/`](apps/03_chuong04_cafe/) | Cà phê Sông Hương: Jinja2 template, `_macro.html`, filter `vnd`, phân trang |
| **04** | `/chuong-05/` | [`apps/04_chuong05_forms/`](apps/04_chuong05_forms/) | Form POST & Validate: Máy tính, Tính điểm học phần, Chỉ số BMI |
| **05** | `/chuong-06/` | [`apps/05_chuong06_sqlite_qlsv/`](apps/05_chuong06_sqlite_qlsv/) | SQLAlchemy 2.0 + SQLite (`qlsv.db`), model `Student`, truy vấn ORM |
| **06** | `/bai-kiem-tra/` | [`apps/06_baikiemtra_sach/`](apps/06_baikiemtra_sach/) | Bài kiểm tra: CRUD Danh mục & Sách, Dashboard thống kê, SQLite, REST API |
| **07** | `/gio-hang/` | [`apps/07_giohang_nhasach/`](apps/07_giohang_nhasach/) | Nhà sách Sông Hương (Phần A): Giỏ hàng Session (PRG + CSRF), Checkout Flask-WTF, Đặt hàng |
| **Docs** | — | [`docs_baitap/`](docs_baitap/) | Các bài tập lý thuyết Markdown (Giấy phép mã nguồn mở, Git...) |
