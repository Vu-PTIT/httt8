# Cơ sở dữ liệu PostgreSQL

Backend định nghĩa bảy bảng bằng SQLAlchemy Core trong [models.py](../backend/db/models.py) và cấu hình kết nối trong [session.py](../backend/db/session.py). Docker Compose khai báo PostgreSQL 16, cổng `5432` trên localhost và volume `erp_data`. Biến môi trường `DATABASE_URL` cho phép chọn kết nối khác.

```mermaid
erDiagram
    sale_order ||--o{ sale_line : "gồm"
    product ||--o{ sale_line : "được đặt"
    sale_order ||--o| delivery : "được xuất bằng"
    delivery ||--o{ delivery_line : "gồm"
    product ||--o{ delivery_line : "được xuất"
    delivery ||--o| invoice : "được lập hóa đơn"
    invoice ||--o| payment : "được xác nhận thu"
```

Sơ đồ thể hiện ràng buộc tham chiếu ở cấp bảng. Qua API, đơn hợp lệ có ít nhất một dòng và lần xuất thành công tạo một dòng xuất cho mỗi dòng đơn.

## Từ điển bảng

**PK** là khóa chính, **FK** là khóa ngoại, **UQ** là ràng buộc duy nhất. Tất cả cột dưới đây đều bắt buộc ở mức lược đồ.

| Bảng | Cột và kiểu PostgreSQL | Khóa và ý nghĩa |
|---|---|---|
| `product` | `code` VARCHAR, `name` VARCHAR, `price` INTEGER, `stock` INTEGER | PK `code`. Lưu danh mục, đơn giá hiện tại và số lượng tồn. |
| `sale_order` | `id` INTEGER tự sinh, `customer` VARCHAR | PK `id`. Lưu tên khách hàng trên đơn. |
| `sale_line` | `order_id` INTEGER, `code` VARCHAR, `qty` INTEGER, `price` INTEGER | PK ghép `(order_id, code)`. FK đến `sale_order.id` và `product.code`. Giá là giá tại lúc đặt. |
| `delivery` | `id` INTEGER tự sinh, `order_id` INTEGER | PK `id`. FK và UQ trên `order_id`, nên mỗi đơn có tối đa một phiếu xuất. |
| `delivery_line` | `delivery_id` INTEGER, `code` VARCHAR, `qty` INTEGER | PK ghép `(delivery_id, code)`. FK đến `delivery.id` và `product.code`. `qty` là số lượng thực xuất. |
| `invoice` | `id` INTEGER tự sinh, `delivery_id` INTEGER, `amount` BIGINT | PK `id`. FK và UQ trên `delivery_id`. `amount` là số tiền phải thu. |
| `payment` | `reference` VARCHAR, `invoice_id` INTEGER, `amount` BIGINT | PK `reference`. FK và UQ trên `invoice_id`. `amount` là số tiền thực thu theo xác nhận giả lập. |

## Toàn vẹn và truy vết dữ liệu

- Khóa ngoại cho phép lần theo `sale_order.id → delivery.order_id → invoice.delivery_id → payment.invoice_id`. Trạng thái xuất kho, lập hóa đơn và thanh toán được suy ra từ sự tồn tại của các chứng từ tương ứng.
- Tổng tiền đơn được tính lúc đọc chi tiết từ `sale_line.qty × sale_line.price`. Tiền hóa đơn được tính lúc phát hành từ lượng thực xuất và giá đã chốt. Các giá trị tiền dùng số nguyên theo đơn vị đồng.
- Xuất kho khóa bản ghi đơn với `FOR UPDATE`, cập nhật tồn có điều kiện `stock >= qty` và ghi phiếu trong một giao dịch. Các dòng được xử lý theo mã sản phẩm. Lỗi giữa chừng hoàn tác cả giao dịch.
- Xác nhận thu khóa bản ghi hóa đơn với `FOR UPDATE`. So sánh tiền thu với khoản phải thu diễn ra tại backend. Khóa chính và ràng buộc duy nhất chặn việc ghi trùng mã giao dịch hoặc thu lần hai cho cùng hóa đơn.
- Kiểm tra số lượng dương và số tiền hợp lệ thuộc về API. Quy tắc kiểm tra tồn khi xuất nằm trong câu lệnh cập nhật của backend.

## Khởi tạo và dữ liệu mẫu

Khi API khởi động, `meta.create_all(engine)` tạo các bảng còn thiếu. Khi bảng `product` trống, backend nạp hai dòng sau.

| Mã | Tên | Đơn giá (đồng) | Tồn đầu |
|---|---|---:|---:|
| SP01 | Sổ tay bìa vải | 150.000 | 10 |
| SP02 | Bút máy ngòi mảnh | 85.000 | 6 |

`backend/verify.py` tạo schema PostgreSQL riêng cho mỗi lượt chạy, khởi động API với schema đó và dọn schema sau khi kết thúc. [Cấu hình Compose](../compose.yaml) · [Mã kiểm thử](../backend/verify.py) · [Luồng xử lý](LUONG_XU_LY.md)
