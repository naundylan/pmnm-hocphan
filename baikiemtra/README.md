# Bài Kiểm Tra: Hệ Thống Quản Lý Danh Mục & Sách (LibraryMS)

> **Môn học:** Phần mềm nguồn mở (PMNM-HOCPHAN)  
> **Sinh viên thực hiện:** Ngô Lê Nam Quyền - MSSV: 23T1020436  
> **Thư mục:** `/baikiemtra`  

---

## 1. Yêu cầu đề bài

1. **CRUD Danh mục Sách (Categories)**: Thêm, xem danh sách, cập nhật, xóa danh mục.
2. **CRUD Sách theo danh mục (Books by Category)**: Thêm mới sách gán vào danh mục, xem danh sách có lọc theo danh mục, tìm kiếm, cập nhật và xóa.
3. **Dashboard quản lý danh mục và sách**: Thống kê số lượng danh mục, tổng đầu sách, tổng số bản sách trong kho, tổng giá trị kho sách, tình trạng còn/hết sách, bảng phân bố danh mục và sách mới cập nhật.
4. **CSDL SQLite**: Lưu trữ quan hệ 1-N (One-to-Many) chuẩn mực với ràng buộc Cascade delete và kiểm tra dữ liệu toàn vẹn.

---

## 2. Hướng dẫn chạy ứng dụng

```powershell
# Kích hoạt virtualenv (nếu chưa kích hoạt)
.\.venv\Scripts\Activate.ps1

# Chuyển vào thư mục và chạy
cd baikiemtra
python app.py
```
Truy cập: `http://127.0.0.1:5000`
