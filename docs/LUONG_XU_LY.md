# Luồng xử lý từ đơn bán đến thu tiền

Trình duyệt chạy React và gửi HTTP/JSON đến `/api`. Trong môi trường phát triển, Vite chuyển tiếp yêu cầu đến FastAPI ở cổng `18008`. FastAPI thực thi quy tắc nghiệp vụ rồi đọc hoặc ghi PostgreSQL qua SQLAlchemy và psycopg.

```mermaid
flowchart LR
    A["Lập đơn bán"] -->|"Mã hàng, số lượng đặt"| B["Xuất kho"]
    B -->|"Số lượng thực xuất"| C["Lập hóa đơn"]
    A -->|"Đơn giá đã chốt"| C
    C -->|"ID hóa đơn, số phải thu"| D["Xác nhận thu tiền"]
    D --> E["Đã thanh toán"]
```

## Ranh giới các phân hệ trong mã nguồn

```mermaid
flowchart TB
    UI["frontend/src · React + Vite"] -->|"HTTP / JSON (/api)"| APP
    subgraph BACKEND["backend · Tầng logic và truy cập dữ liệu"]
        APP["main.py · FastAPI & đăng ký router"]
        APP --> SALES["api/sales.py · Bán hàng"]
        APP --> STOCK["api/inventory.py · Kho"]
        APP --> BILL["api/invoicing.py · Hóa đơn / Thu tiền"]
        SALES --> SCH["schemas/ · Kiểm tra & chuẩn hóa dữ liệu"]
        STOCK --> SCH
        BILL --> SCH
        SALES --> DB["db/session.py & db/models.py · Kết nối và lược đồ"]
        STOCK --> DB
        BILL --> DB
    end
    DB -->|"SQL"| PG["Tầng dữ liệu · PostgreSQL"]
```

| Thành phần | Trách nhiệm |
|---|---|
| [Bán hàng](../backend/api/sales.py) | Tạo đơn, chốt giá và tổng hợp chi tiết đơn cùng các chứng từ liên kết. |
| [Kho](../backend/api/inventory.py) | Đọc danh mục và tồn, tạo phiếu xuất và cập nhật tồn trong một giao dịch. |
| [Hóa đơn và thu tiền](../backend/api/invoicing.py) | Tính hóa đơn từ lượng thực xuất, đối chiếu tiền và ghi xác nhận thu. |
| [Lược đồ dữ liệu API](../backend/schemas/__init__.py) | Định nghĩa Pydantic schemas đầu vào/đầu ra tách biệt theo từng phân hệ. |
| [Tầng dữ liệu](../backend/db/__init__.py) | Khởi tạo kết nối (`session.py`), nạp dữ liệu mẫu và khai báo 7 bảng (`models.py`). |
| [Khởi tạo ứng dụng](../backend/main.py) | Gắn ba router, khởi tạo bảng lúc khởi động và xử lý lỗi ràng buộc dùng chung. |

Ba router chạy trong cùng ứng dụng FastAPI. Các phân hệ trao đổi dữ liệu qua chứng từ lưu trong PostgreSQL. Kho đọc dòng đơn của Bán hàng, Hóa đơn đọc phiếu xuất của Kho, và màn hình chi tiết đơn tổng hợp các chứng từ qua khóa ngoại.

## Luồng chính

1. **Lập đơn.** Trình duyệt lấy danh mục và danh sách đơn bằng hai yêu cầu GET. Khi người dùng lưu đơn, frontend gửi tên khách hàng cùng danh sách mã hàng và số lượng. Backend lấy giá từ `product`, tạo `sale_order` và ghi `sale_line` trong cùng giao dịch. Hệ thống kiểm tra số lượng khả dụng ở bước xuất kho.
2. **Xuất kho.** Backend khóa bản ghi đơn, tạo phiếu xuất và duyệt các dòng theo mã sản phẩm. Với mỗi dòng, câu lệnh cập nhật chỉ trừ tồn khi tồn đủ, sau đó backend ghi số lượng vào `delivery_line`. Nếu một dòng thất bại, PostgreSQL hoàn tác phiếu và mọi thay đổi tồn của lần xuất đó.
3. **Lập hóa đơn.** Backend tìm phiếu xuất gắn với đơn, ghép dòng thực xuất với dòng bán theo mã hàng trong phạm vi đơn đó, rồi cộng `số lượng thực xuất × đơn giá đã chốt`. Số tiền được lưu trong `invoice.amount`.
4. **Xác nhận thu tiền.** Backend khóa hóa đơn theo ID trong URL và đối chiếu số tiền nhập với `invoice.amount`. Khi hợp lệ, backend lưu `payment`. Lần đọc chi tiết tiếp theo trả mã giao dịch trong trường `payment`, và giao diện hiện **Đã thanh toán**.

## Các điểm gọi API

| Phương thức và đường dẫn | Dữ liệu chính |
|---|---|
| `GET /api/products` | Danh sách sản phẩm, đơn giá và tồn thực tế. |
| `GET /api/orders` | ID đơn và tên khách hàng, theo ID mới nhất trước. |
| `POST /api/orders` | Nhận `customer`, `items` gồm `code` và `qty`. Trả `id` đơn. |
| `GET /api/orders/{oid}` | Trả các dòng hàng, `total`, ID phiếu xuất, đối tượng hóa đơn và mã giao dịch thu tiền. |
| `POST /api/orders/{oid}/delivery` | Tạo phiếu từ dòng hàng của đơn và trả ID phiếu. |
| `POST /api/orders/{oid}/invoice` | Tạo hóa đơn từ phiếu xuất và trả ID hóa đơn. |
| `POST /api/invoices/{iid}/payments` | Nhận `reference` và `amount`. Trả mã tham chiếu đã ghi. |

Mỗi POST thành công trả HTTP `201`. HTTP `404` dùng khi thiếu chứng từ hoặc sản phẩm được tham chiếu. HTTP `422` dùng cho dữ liệu đầu vào sai, gồm cả trường hợp lặp mã sản phẩm trong đơn. HTTP `409` dùng cho thiếu tồn, lập hóa đơn quá sớm, sai số tiền hoặc xung đột ràng buộc dữ liệu khi ghi chứng từ.

## Ca demo và minh chứng

Trên dữ liệu mẫu, đặt 3 SP01 với đơn giá 150.000 đồng. Sau xuất kho, tồn giảm từ 10 còn 7. Hóa đơn thu 450.000 đồng. Xác nhận 400.000 đồng bị từ chối và xác nhận lại 450.000 đồng với mã hợp lệ hoàn tất quy trình. Đơn tiếp theo yêu cầu xuất 8 SP01 bị từ chối vì kho còn 7. Kiểm thử API đã lưu thêm kết quả xuất đồng thời cùng đơn và hoàn tác đơn nhiều dòng khi thiếu hàng. [Kết quả API](../evidence/api.txt) · [Ảnh đơn đã thanh toán](../evidence/don-da-thanh-toan.png) · [Ảnh lỗi vượt tồn](../evidence/loi-vuot-ton.png)

[Tính năng](TINH_NANG.md) · [Cơ sở dữ liệu](CO_SO_DU_LIEU.md)
