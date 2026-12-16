from datetime import datetime
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from sqlalchemy import func
from wtforms import (
    IntegerField,
    RadioField,
    SelectField,
    StringField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    NumberRange,
    Optional,
    Regexp,
    ValidationError,
)
from models import Book, Category, db

CURRENT_YEAR = datetime.now().year


class CheckoutForm(FlaskForm):
    """Form thông tin khách hàng và thanh toán (Màn hình ④)"""
    customer_name = StringField(
        "Họ tên *",
        validators=[
            DataRequired(message="Vui lòng nhập họ và tên của bạn."),
            Length(max=120, message="Họ tên tối đa 120 ký tự."),
        ],
    )
    phone = StringField(
        "Số điện thoại *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="Số điện thoại gồm 10 chữ số, bắt đầu bằng 0."),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            Optional(),
            Email(message="Địa chỉ email không đúng định dạng."),
            Length(max=120),
        ],
    )
    shipping_address = TextAreaField(
        "Địa chỉ giao hàng *",
        validators=[
            DataRequired(message="Vui lòng nhập địa chỉ nhận hàng chi tiết."),
            Length(max=255, message="Địa chỉ tối đa 255 ký tự."),
        ],
    )
    note = TextAreaField(
        "Ghi chú",
        validators=[Optional(), Length(max=255)],
    )
    payment_method = RadioField(
        "Thanh toán *",
        choices=[
            ("cod", "Tiền mặt khi nhận hàng"),
            ("banking", "Chuyển khoản"),
        ],
        default="cod",
        validators=[DataRequired()],
    )


class BookForm(FlaskForm):
    """Form Thêm / Sửa sách dùng chung (Màn hình ⑧)"""
    def __init__(self, original_id=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_id = original_id
        # Nạp danh sách thể loại động từ CSDL
        self.category_id.choices = [
            (c.id, c.name)
            for c in db.session.execute(db.select(Category).order_by(Category.name.asc())).scalars().all()
        ]

    title = StringField(
        "Tên sách *",
        validators=[
            DataRequired(message="Tên sách không được để trống."),
            Length(max=250, message="Tên sách tối đa 250 ký tự."),
        ],
    )
    author = StringField(
        "Tác giả *",
        validators=[
            DataRequired(message="Tên tác giả không được để trống."),
            Length(max=150, message="Tên tác giả tối đa 150 ký tự."),
        ],
    )
    category_id = SelectField(
        "Danh mục *",
        coerce=int,
        validators=[DataRequired(message="Vui lòng chọn danh mục.")],
    )
    published_year = IntegerField(
        "Năm xuất bản",
        validators=[
            Optional(),
            NumberRange(min=1900, max=CURRENT_YEAR, message=f"Năm từ 1900 đến năm hiện tại ({CURRENT_YEAR})."),
        ],
    )
    price = IntegerField(
        "Giá (đồng) *",
        validators=[
            DataRequired(message="Vui lòng nhập giá sách."),
            NumberRange(min=1000, message="Giá phải lớn hơn hoặc bằng 1.000 đ."),
        ],
    )
    stock = IntegerField(
        "Tồn kho *",
        validators=[
            DataRequired(message="Vui lòng nhập số lượng tồn kho."),
            NumberRange(min=0, message="Tồn kho không âm."),
        ],
    )
    description = TextAreaField("Mô tả", validators=[Optional()])
    cover_image = FileField(
        "Ảnh bìa",
        validators=[
            Optional(),
            FileAllowed(["jpg", "jpeg", "png", "webp"], "Chỉ hỗ trợ file ảnh JPG, PNG, WEBP."),
        ],
    )

    def validate_title(self, field):
        """Tên sách không trùng (không phân biệt hoa thường, bỏ qua chính sách đang sửa)"""
        title_val = field.data.strip()
        stmt = db.select(Book).where(func.lower(Book.title) == title_val.lower())
        if self.original_id:
            stmt = stmt.where(Book.id != self.original_id)
        if db.session.scalar(stmt):
            raise ValidationError("Tên sách này đã tồn tại trong hệ thống (không phân biệt hoa thường).")


class CategoryForm(FlaskForm):
    """Form Thêm / Sửa danh mục sách (Màn hình ⑨)"""
    def __init__(self, original_id=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_id = original_id

    name = StringField(
        "Tên *",
        validators=[
            DataRequired(message="Tên danh mục không được để trống."),
            Length(max=120, message="Tên danh mục tối đa 120 ký tự."),
        ],
    )
    description = TextAreaField("Mô tả", validators=[Optional()])

    def validate_name(self, field):
        """Tên không trùng, không phân biệt hoa thường"""
        name_val = field.data.strip()
        stmt = db.select(Category).where(func.lower(Category.name) == name_val.lower())
        if self.original_id:
            stmt = stmt.where(Category.id != self.original_id)
        if db.session.scalar(stmt):
            raise ValidationError("Danh mục đã tồn tại.")
