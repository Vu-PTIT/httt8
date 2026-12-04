# Tính năng của Sổ hàng

Sổ hàng là ERP thu nhỏ cho cửa hàng văn phòng phẩm. Người dùng thao tác trên một màn hình để lập đơn bán, xuất kho, lập hóa đơn và xác nhận đã thu tiền theo chứng từ giả lập.

| Tính năng | Người dùng làm gì | Hệ thống hiển thị hoặc ghi nhận |
|---|---|---|
| Xem danh mục và tồn kho | Mở màn hình lập đơn | Mã sản phẩm, tên, đơn giá và tồn thực tế của từng mặt hàng. |
| Lập đơn bán | Nhập tên khách hàng và số lượng cho một hoặc nhiều mặt hàng | Giao diện tính trước tổng tiền. Backend lấy giá từ danh mục, lưu giá vào từng dòng và cấp ID đơn. |
| Tra cứu đơn | Chọn đơn trong danh sách, sắp xếp theo ID giảm dần | Tên khách, các dòng hàng, giá đã chốt, tồn hiện tại và bộ chứng từ liên kết. Khi tải lại trang có mã đơn trong URL, giao diện mở lại đơn đó. |
| Xuất kho | Chọn **Xuất kho** trên đơn đang chờ | Tạo phiếu xuất cho toàn bộ đơn và trừ tồn. Nếu thiếu ở bất kỳ dòng nào, giao diện hiện lỗi và toàn bộ lần xuất được hoàn tác. |
| Lập hóa đơn | Chọn **Lập hóa đơn** sau khi xuất kho | Hiện mã hóa đơn và số phải thu, tính từ lượng đã xuất và giá trên đơn gốc. |
| Xác nhận thu tiền | Nhập mã giao dịch và số tiền đã thu trên hóa đơn | Khi ghi nhận đúng số tiền phải thu, giao diện hiện **Đã thanh toán** và mã giao dịch. |

Giao diện định dạng mã đơn, phiếu xuất và hóa đơn lần lượt như `SO-001`, `PX-001`, `HD-001`. Mỗi thao tác ghi thành công sẽ tải lại chi tiết đơn, danh sách đơn và tồn kho. Trong lúc chờ phản hồi, giao diện khóa các nút thao tác.

## Phạm vi nghiệp vụ

Demo dùng một kho, xuất đủ một lần cho mỗi đơn và thu đủ một lần cho mỗi hóa đơn. Tên khách được nhập trực tiếp trên đơn. Số tiền được lưu theo đơn vị đồng Việt Nam. Mã và số tiền của giao dịch thu được nhập tay từ chứng từ giả lập.

[Luồng xử lý](LUONG_XU_LY.md) · [Cơ sở dữ liệu](CO_SO_DU_LIEU.md) · [Hướng dẫn chạy](../README.md)
