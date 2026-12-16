from datetime import datetime
from typing import List, Optional
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)


class Category(db.Model):
    """Bảng Danh mục Sách (Category)"""
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Quan hệ 1-N với Book (Cascade delete: Xóa danh mục sẽ xóa toàn bộ sách con)
    books: Mapped[List["Book"]] = relationship(
        "Book",
        back_populates="category",
        cascade="all, delete-orphan",
        order_by="Book.id.desc()",
    )

    def to_dict(self, include_books_count: bool = True) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "description": self.description or "",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else "",
        }
        if include_books_count:
            data["books_count"] = len(self.books)
        return data

    def __repr__(self) -> str:
        return f"<Category {self.id}: {self.name}>"


class Book(db.Model):
    """Bảng Sách (Book) thuộc Danh mục"""
    __tablename__ = "books"

    __table_args__ = (
        CheckConstraint("price >= 0", name="check_positive_price"),
        CheckConstraint("quantity >= 0", name="check_positive_quantity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    price: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    published_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)

    # Quan hệ N-1 với Category
    category: Mapped["Category"] = relationship("Category", back_populates="books")

    @property
    def available(self) -> bool:
        """Kiểm tra tình trạng còn sách hay tạm hết"""
        return (self.quantity or 0) > 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "price": self.price,
            "quantity": self.quantity,
            "available": self.available,
            "published_year": self.published_year,
            "description": self.description or "",
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else "",
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else "",
        }

    def __repr__(self) -> str:
        return f"<Book {self.id}: {self.title} by {self.author}>"


def seed_sample_data():
    """Hàm nạp dữ liệu mẫu ban đầu nếu cơ sở dữ liệu trống"""
    category_count = db.session.scalar(db.select(func.count(Category.id)))
    if category_count and category_count > 0:
        return  # Đã có dữ liệu, không nạp lại

    sample_categories = [
        Category(
            name="Khoa học - Công nghệ",
            description="Sách về lập trình, trí tuệ nhân tạo, khoa học máy tính và công nghệ thông tin",
        ),
        Category(
            name="Kinh tế - Khởi nghiệp",
            description="Tài chính, quản trị kinh doanh, marketing và tư duy đầu tư",
        ),
        Category(
            name="Văn học - Nghệ thuật",
            description="Tiểu thuyết, truyện ngắn, thơ ca và các tác phẩm văn học kinh điển",
        ),
        Category(
            name="Khoa học Xã hội & Lịch sử",
            description="Lịch sử nhân loại, triết học, văn hóa và địa lý thế giới",
        ),
        Category(
            name="Kỹ năng sống & Phát triển bản thân",
            description="Tâm lý học, kỹ năng giao tiếp, quản lý thời gian và rèn luyện tư duy",
        ),
    ]

    db.session.add_all(sample_categories)
    db.session.commit()

    c_cntt, c_kt, c_vh, c_ls, c_kn = sample_categories

    sample_books = [
        # Khoa học - Công nghệ
        Book(
            title="Lập trình Python từ Cơ bản đến Nâng cao",
            author="Nguyễn Văn A",
            price=150000,
            quantity=15,
            published_year=2024,
            description="Giáo trình hướng dẫn Python toàn diện với các dự án thực tế về Web và Data.",
            category=c_cntt,
        ),
        Book(
            title="Cấu trúc Dữ liệu và Giải thuật Hiện đại",
            author="Trần Thị B",
            price=135000,
            quantity=8,
            published_year=2023,
            description="Phân tích độ phức tạp thuật toán, cây, đồ thị và quy hoạch động.",
            category=c_cntt,
        ),
        Book(
            title="Thiết kế Kiến trúc Phần mềm Thực chiến",
            author="Lê Hoàng Cường",
            price=220000,
            quantity=5,
            published_year=2024,
            description="Clean Architecture, Microservices, RESTful API và Design Patterns.",
            category=c_cntt,
        ),
        Book(
            title="Học sâu và Xử lý Ngôn ngữ Tự nhiên",
            author="Phạm Minh Dũng",
            price=290000,
            quantity=4,
            published_year=2025,
            description="Ứng dụng Transformer, LLM và thị giác máy tính với PyTorch.",
            category=c_cntt,
        ),
        # Kinh tế - Khởi nghiệp
        Book(
            title="Khởi nghiệp Tinh gọn (The Lean Startup)",
            author="Eric Ries",
            price=165000,
            quantity=12,
            published_year=2022,
            description="Phương pháp xây dựng sản phẩm và doanh nghiệp bền vững trong môi trường biến động.",
            category=c_kt,
        ),
        Book(
            title="Kinh tế học Vi mô Ứng dụng",
            author="N. Gregory Mankiw",
            price=180000,
            quantity=9,
            published_year=2021,
            description="Nguyên lý kinh tế học vi mô chuẩn quốc tế dành cho sinh viên và nhà nghiên cứu.",
            category=c_kt,
        ),
        Book(
            title="Tư duy Nhanh và Chậm",
            author="Daniel Kahneman",
            price=195000,
            quantity=14,
            published_year=2020,
            description="Phân tích hai hệ thống tư duy định hình quyết định tài chính và đời sống.",
            category=c_kt,
        ),
        # Văn học - Nghệ thuật
        Book(
            title="Dế Mèn Phiêu Lưu Ký",
            author="Tô Hoài",
            price=60000,
            quantity=25,
            published_year=2019,
            description="Tác phẩm văn học thiếu nhi kinh điển của nền văn học Việt Nam.",
            category=c_vh,
        ),
        Book(
            title="Số Đỏ",
            author="Vũ Trọng Phụng",
            price=75000,
            quantity=18,
            published_year=2021,
            description="Kiệt tác văn học hiện thực phê phán với nhân vật biểu tượng Xuân Tóc Đỏ.",
            category=c_vh,
        ),
        Book(
            title="Nhà Giả Kim (The Alchemist)",
            author="Paulo Coelho",
            price=89000,
            quantity=30,
            published_year=2022,
            description="Câu chuyện tìm kiếm vận mệnh và ước mơ của chàng chăn cừu Santiago.",
            category=c_vh,
        ),
        # Lịch sử
        Book(
            title="Sapiens: Lược Sử Loài Người",
            author="Yuval Noah Harari",
            price=210000,
            quantity=11,
            published_year=2021,
            description="Hành trình tiến hóa của loài người từ thời kỳ đồ đá đến kỷ nguyên AI.",
            category=c_ls,
        ),
        Book(
            title="Đại Việt Sử Ký Toàn Thư",
            author="Ngô Sĩ Liên",
            price=320000,
            quantity=3,
            published_year=2020,
            description="Bộ quốc sử đồ sộ phản ánh tiến trình dựng nước và giữ nước của dân tộc.",
            category=c_ls,
        ),
        # Kỹ năng sống
        Book(
            title="Đắc Nhân Tâm",
            author="Dale Carnegie",
            price=98000,
            quantity=20,
            published_year=2021,
            description="Nghệ thuật thu phục lòng người và xây dựng các mối quan hệ tích cực.",
            category=c_kn,
        ),
        Book(
            title="Thao túng Tâm lý và Nhận thức",
            author="Shannon Thomas",
            price=115000,
            quantity=0,  # Test trường hợp số lượng = 0 (Tạm hết sách)
            published_year=2022,
            description="Cẩm nang nhận biết và phục hồi sau những mối quan hệ độc hại.",
            category=c_kn,
        ),
    ]

    db.session.add_all(sample_books)
    db.session.commit()
