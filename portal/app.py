from flask import Flask, render_template

app = Flask(__name__)

STUDENT_INFO = {
    "name": "Ngô Lê Nam Quyền",
    "mssv": "23T1020436",
    "class_name": "PMMNM N2",
    "course": "Phần mềm Mã nguồn Mở",
}

PROJECTS = [
    {
        "code": "01",
        "title": "Chương 03 · Sổ điểm sinh viên",
        "url": "/chuong-03/",
        "folder": "apps/01_chuong03_sodiem/",
        "badge": "REST API & CSV",
        "color": "primary",
        "description": "Quản lý điểm sinh viên, tìm kiếm, chuyển hướng 301, xuất file CSV và API CRUD điểm.",
    },
    {
        "code": "02",
        "title": "Chương 03 · LibraryMS",
        "url": "/libraryms/",
        "folder": "apps/02_chuong03_libraryms/",
        "badge": "Thư viện In-Memory",
        "color": "info",
        "description": "Danh sách sách, lọc theo thể loại, xem chi tiết sách, API JSON và trang lỗi 404.",
    },
    {
        "code": "03",
        "title": "Chương 04 · Cà phê Sông Hương",
        "url": "/chuong-04/",
        "folder": "apps/03_chuong04_cafe/",
        "badge": "Jinja2 & Bootstrap",
        "color": "warning",
        "description": "Website quán cà phê với kế thừa template, macro tái sử dụng, filter tiền VNĐ và phân trang.",
    },
    {
        "code": "04",
        "title": "Chương 05 · Form & Xử lý dữ liệu",
        "url": "/chuong-05/",
        "folder": "apps/04_chuong05_forms/",
        "badge": "Form & Validation",
        "color": "success",
        "description": "3 bài tập xử lý form POST: Máy tính, Tính điểm học phần và Tính chỉ số BMI.",
    },
    {
        "code": "05",
        "title": "Chương 06 · Quản lý Sinh viên SQLite",
        "url": "/chuong-06/",
        "folder": "apps/05_chuong06_sqlite_qlsv/",
        "badge": "SQLAlchemy 2.0",
        "color": "secondary",
        "description": "Kết nối SQLite (qlsv.db), model Student, thêm dữ liệu mẫu và thử nghiệm các câu truy vấn.",
    },
    {
        "code": "06",
        "title": "Bài kiểm tra · Quản lý Sách & Danh mục",
        "url": "/bai-kiem-tra/",
        "folder": "apps/06_baikiemtra_sach/",
        "badge": "CRUD + Dashboard",
        "color": "danger",
        "description": "CRUD Danh mục Sách, CRUD Sách theo danh mục, Dashboard thống kê & API trên SQLite.",
    },
    {
        "code": "07",
        "title": "Nhà sách Sông Hương · Giỏ hàng (Phần A)",
        "url": "/gio-hang/",
        "folder": "apps/07_giohang_nhasach/",
        "badge": "Session + Flask-WTF",
        "color": "dark",
        "description": "Danh sách sách, chi tiết, giỏ hàng Session (PRG + CSRF), Checkout Flask-WTF và đặt hàng.",
    },
]


@app.route("/")
def index():
    return render_template("index.html", student=STUDENT_INFO, projects=PROJECTS)


if __name__ == "__main__":
    app.run(debug=True)
