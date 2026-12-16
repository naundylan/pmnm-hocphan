# Bài Tập Tổng Hợp Chương 5 – 6: Nhà Sách Trực Tuyến Sông Hương
## Phần A: Trang Bán Hàng & Giỏ Hàng

> **Học phần:** Phần mềm mã nguồn mở (PMNM-HOCPHAN)  
> **Giảng viên:** Nguyễn Dũng · Khoa CNTT, Trường ĐHKH Huế  
> **Thư mục:** `/nha_sach_song_huong`  

---

## 1. Giới thiệu chức năng Phần A

Dự án triển khai trọn vẹn chu trình mua hàng và giỏ hàng theo đúng yêu cầu từ Slide 3 – 7:

1. **Màn hình ① Danh sách sách (`/books` hoặc `/`)**:
   - Thanh menu luôn hiện tổng số lượng sách trong giỏ (**badge cam**).
   - Tìm kiếm theo tên sách hoặc tác giả; lọc theo danh mục.
   - Thẻ sách hiển thị ảnh bìa, tên sách (click sang màn hình ②), giá bán (VNĐ), số lượng tồn kho.
   - Nút **+ Thêm vào giỏ**: Thêm nhanh 1 cuốn, thông báo flash, quay lại đúng trang đang xem (mô hình PRG).
   - Sách hết hàng (tồn kho = 0): Nút bị khoá, hiển thị chữ "Hết hàng".
   - Sách đã có trong giỏ: Khi bấm thêm sẽ tự động cộng dồn số lượng.

2. **Màn hình ② Chọn sách & Chi tiết (`/books/<id>`)**:
   - Hiển thị đầy đủ: Ảnh bìa, tên, tác giả, NXB, năm, giá, danh mục, tồn kho, mô tả tóm tắt.
   - Ô nhập số lượng mặc định là 1, có nút `−` / `+` để tăng giảm số lượng.
   - Kiểm tra chặt chẽ ở server: Cho phép chọn từ 1 đến `tồn kho - số đã có trong giỏ` (kèm dòng chữ gợi ý: *tối đa X (đã có Y trong giỏ)*).
   - Thêm thành công: Flash `✓ Đã thêm N × [Tên sách] vào giỏ hàng.`, cập nhật badge giỏ hàng ngay lập tức.
   - Bắt lỗi khi sách không tồn tại (trả về mã lỗi 404).

3. **Màn hình ③ Giỏ hàng (`/cart`)**:
   - Bảng giỏ hàng: Ảnh, tên sách, đơn giá, số lượng, thành tiền từng dòng và tổng cộng.
   - Nút `+`: Tăng 1 cuốn; tự động bị khoá khi số lượng bằng số tồn kho trong CSDL.
   - Nút `−`: Giảm 1 cuốn; khi số lượng về 0 thì tự động bỏ sách khỏi giỏ.
   - Nút `✕ Xoá`: Bỏ hẳn một đầu sách ra khỏi giỏ.
   - Nút `Xoá giỏ hàng`: Bỏ tất cả sản phẩm (có hộp thoại Javascript xác nhận).
   - Mọi nút đều là form POST có bảo vệ **CSRF token**, xử lý xong chuyển hướng về `/cart` (PRG).
   - **Bảo mật & Giá cả:** Đơn giá luôn được truy vấn mới nhất từ CSDL SQLite, tuyệt đối **không lưu giá trong session**.
   - Giỏ rỗng: Hiển thị giao diện "Giỏ hàng trống" kèm liên kết quay về danh sách sách (ẩn nút Đặt hàng).

4. **Màn hình ④ Thông tin khách hàng & Đặt hàng (`/checkout`)**:
   - Giao diện 2 cột:
     - **Cột trái:** Form Flask-WTF bao gồm Họ tên *, SĐT * (10 chữ số, bắt đầu bằng 0), Địa chỉ *, Email (kiểm tra định dạng), Ghi chú, Phương thức thanh toán (Tiền mặt COD / Chuyển khoản).
     - **Cột phải:** Tóm tắt đơn hàng (danh sách sách × số lượng, tạm tính, phí giao hàng, tổng thanh toán).
   - Chính sách vận chuyển: Phí ship mặc định 20.000 đ; **Miễn phí vận chuyển** khi tạm tính từ 200.000 đ.
   - Giỏ rỗng mà truy cập `/checkout` sẽ tự động chuyển hướng về `/cart` kèm flash cảnh báo.
   - **Xác nhận đặt hàng:**
     - Kiểm tra lại tồn kho thời gian thực từng cuốn sách trong giỏ. Nếu sách nào không đủ số lượng tồn kho sẽ không tạo đơn, lập tức quay về giỏ hàng và báo rõ tên sách thiếu.
     - Nếu hợp lệ: Tạo `Order` trạng thái *Chờ xác nhận*, tạo các `OrderItem` (**lưu đơn giá tại thời điểm đặt**), trừ số lượng tồn kho trong bảng Book, xoá giỏ hàng trong session và chuyển sang màn hình ⑤.

5. **Màn hình ⑤ Đặt thành công (`/orders/<id>`)**:
   - Hiển thị thông báo đặt hàng thành công, mã đơn hàng `#ID`, ngày đặt, thông tin giao hàng và hóa đơn chi tiết.

---

## 2. Cấu trúc thư mục

```text
nha_sach_song_huong/
├── config.py                  # Cấu hình Secret key, SQLite URI, upload folder
├── models.py                  # Khai báo Category, Book, Order, OrderItem và Seed Data
├── forms.py                   # Form Flask-WTF (CheckoutForm) với các Validators
├── utils.py                   # Helper Session Cart, tính tiền, format VNĐ
├── app.py                     # Entry point chính xử lý routing Phần A & CSRF
├── requirements.txt           # Thư viện phụ thuộc
├── static/
│   ├── css/
│   │   └── style.css          # CSS tuỳ biến giao diện, badge cam, màu sắc
│   └── uploads/               # Thư mục lưu ảnh bìa sách
└── templates/
    ├── base.html              # Layout chính (Navbar với badge giỏ hàng cam)
    ├── _navbar.html           # Thanh menu điều hướng
    ├── _footer.html           # Chân trang thông tin học phần
    ├── _alerts.html           # Flash message hiển thị thông báo
    ├── _macro.html            # Các macro tái sử dụng
    ├── 404.html               # Trang báo lỗi 404
    └── shop/
        ├── books.html         # Màn hình ①: Danh sách sách & bộ lọc
        ├── book_detail.html   # Màn hình ②: Chọn sách & chi tiết
        ├── cart.html          # Màn hình ③: Giỏ hàng & thao tác PRG
        ├── checkout.html      # Màn hình ④: Đặt hàng / Form thông tin khách
        └── order_success.html # Màn hình ⑤: Đặt thành công
```

---

## 3. Hướng dẫn khởi chạy ứng dụng

```powershell
# 1. Kích hoạt môi trường ảo (tại thư mục gốc của repo)
.\.venv\Scripts\Activate.ps1

# 2. Di chuyển vào thư mục dự án
cd nha_sach_song_huong

# 3. Chạy ứng dụng Flask
python app.py
```

Truy cập trên trình duyệt: **`http://127.0.0.1:5000`** hoặc **`http://127.0.0.1:5000/books`**
*(CSDL SQLite `instance/bookstore.db` cùng 6 cuốn sách mẫu đúng chuẩn slide sẽ được tự động tạo và nạp dữ liệu khi khởi chạy lần đầu).*
