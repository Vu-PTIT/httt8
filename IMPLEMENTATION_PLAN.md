# Kế hoạch triển khai chủ đề 08 — ERP bán hàng thu nhỏ

## Mục tiêu và phạm vi

Từ một đơn bán hàng, người xem truy được phiếu xuất, hóa đơn và xác nhận thu tiền. Bản demo dùng dữ liệu giả, một kho, giá nguyên đồng Việt Nam, giao đủ một lần và thanh toán toàn bộ một lần. Đơn giá được lưu tại thời điểm đặt hàng. Chọn Python cho backend theo giả định “ty” là “py”.

## Kiến trúc ba tầng

```text
Trình duyệt · React + TypeScript (.tsx), Vite
       ↕ HTTP / JSON
Máy chủ · Python + FastAPI, ba phân hệ Bán hàng / Kho / Hóa đơn
       ↕ SQL qua SQLAlchemy
PostgreSQL · sản phẩm, đơn và dòng hàng, phiếu xuất, hóa đơn, xác nhận thu tiền
```

Tích hợp logic nằm ở quy tắc chuyển chứng từ. Kho đọc dòng hàng từ đơn đã xác nhận. Hóa đơn lấy lượng đã giao từ phiếu xuất và giá từ dòng đơn gốc. Tích hợp vật lý dùng API giữa trình duyệt và máy chủ, khóa ngoại và giao dịch cơ sở dữ liệu giữa các phân hệ. Backend quyết định trạng thái, frontend hiển thị kết quả trả về.

## Thứ tự thực hiện

| Mốc | Việc cần làm | Điều kiện hoàn thành |
|---|---|---|
| 1. Dữ liệu và môi trường | Khởi tạo backend, frontend và PostgreSQL. Viết schema và lệnh nạp dữ liệu mẫu vào CSDL demo. Tạo sản phẩm SP01 tồn 10, giá 150.000 đồng. | Chạy từ môi trường mới và đọc được sản phẩm qua API. |
| 2. Bán hàng | Tạo đơn từ mã sản phẩm và số lượng nguyên dương. Backend lấy giá, lưu dòng đơn và cấp mã. | Đặt 3 SP01 tạo được đơn 450.000 đồng. Tồn thực tế vẫn là 10. |
| 3. Kho | Tạo phiếu xuất từ đơn. Kiểm tra và trừ tồn của tất cả dòng trong cùng giao dịch với thao tác ghi phiếu. Ràng buộc mỗi đơn có tối đa một phiếu xuất. | Xuất thành công còn 7. Yêu cầu lặp hoặc hai người cùng xuất không làm trừ tồn hai lần. Nếu thiếu hàng ở một dòng, hoàn tác toàn bộ. |
| 4. Hóa đơn và thu tiền | Lập hóa đơn từ phiếu xuất. Tạo bản ghi xác nhận thu tiền giả lập với mã giao dịch duy nhất, mã hóa đơn và số tiền. Kiểm tra các trường trước khi ghi nhận đã thu đủ trong cùng giao dịch. | Hóa đơn ban đầu chưa thanh toán. Chỉ xác nhận đúng hóa đơn và đủ 450.000 đồng mới chuyển sang đã thanh toán. |
| 5. Giao diện TSX | Tạo màn hình lập đơn và một trang chi tiết có các thao tác xuất kho, lập hóa đơn, xác nhận thu tiền. Hiển thị mã chứng từ, số lượng, tồn và lỗi từ API. | Người dùng hoàn tất quy trình trong trình duyệt. Tải lại trang vẫn thấy đầy đủ chứng từ. |
| 6. Kiểm thử và hồ sơ nộp | Chạy các ca dưới đây. Lưu kết quả thực tế, ảnh màn hình và request/response. Viết README chạy lại cùng báo cáo lý thuyết, kiến trúc, quy tắc và nhận xét. | Thành viên khác dựng lại bằng README và truy được toàn bộ chứng từ từ mã đơn. |

## Hợp đồng API để hai phía triển khai

| Thao tác | Endpoint | Dữ liệu |
|---|---|---|
| Chọn hàng | GET /products | Trả mã, tên, giá và tồn thực tế |
| Tạo đơn | POST /orders | Nhận khách hàng giả lập và các dòng sản phẩm, số lượng |
| Theo dõi đơn | GET /orders/{id} | Trả dòng hàng, tổng tiền, chứng từ liên quan và trạng thái thu tiền |
| Xuất kho | POST /orders/{id}/delivery | Lấy dòng hàng từ đơn, trả mã phiếu xuất |
| Lập hóa đơn | POST /orders/{id}/invoice | Lấy số lượng thực xuất, trả mã hóa đơn và số phải thu |
| Xác nhận thu tiền | POST /invoices/{id}/payments | Nhận mã tham chiếu và số tiền đã xác nhận từ chứng từ giả lập |

## Các ca nghiệm thu

- **Luồng đủ bốn bước** — với tồn 10, đặt và giao 3, quan sát tồn 7. Hóa đơn 450.000 đồng chuyển từ chưa thanh toán sang đã thanh toán sau khi nhận xác nhận.
- **Vượt tồn** — sau ca trên, tạo đơn mới đặt 8. Khi xuất kho, API báo thiếu hàng, tồn vẫn là 7 và đơn mới chưa có phiếu xuất.
- **Sai thứ tự** — yêu cầu lập hóa đơn cho đơn chưa giao. API trả lỗi nghiệp vụ và số hóa đơn của đơn vẫn bằng 0.
- **Sai số tiền** — gửi xác nhận 400.000 đồng cho hóa đơn 450.000 đồng chưa thanh toán. Hóa đơn vẫn còn phải thu đủ 450.000 đồng.
- **Gửi lặp** — thử lại yêu cầu xuất kho và xác nhận thu tiền đã thành công. Kiểm tra số phiếu xuất, số giao dịch thu tiền và tồn kho trước/sau.

Các giá trị trên là kết quả kỳ vọng để đối chiếu khi triển khai. Mỗi ca kiểm thử cần ghi trạng thái đầu, thao tác, kết quả thực tế và mã chứng từ.
