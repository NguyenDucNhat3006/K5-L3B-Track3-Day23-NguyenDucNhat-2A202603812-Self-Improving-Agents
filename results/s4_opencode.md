# S4 · Đề xuất bằng OpenCode

Thử nghiệm dùng OpenCode v2.4.3 và model mặc định của tài khoản đã kết nối. Đề bài ghi `claude -p`, nên việc tính điểm cho công cụ thay thế cần giảng viên xác nhận.

## Đầu vào và diff

OpenCode chạy trong thư mục riêng với một tệp đính kèm gồm ba cụm lỗi rút gọn từ trace dev, hai issue của mỗi cụm và cấu hình v0. Nhật ký CLI ghi một phản hồi văn bản và không có lượt gọi công cụ. Đề xuất gốc qua parser, chỉ đổi `system_prompt.md`.

Ứng viên nhắm đến `moving_average:edge_window`. Hai issue `dev-moving-average-67f4d2b7bd` và `dev-moving-average-e03ee8f35c` yêu cầu từ chối cửa sổ không dương hoặc dài hơn đầu vào, kể cả đầu vào rỗng.

```diff
--- a/system_prompt.md
+++ b/system_prompt.md
@@ -7,3 +7,4 @@
 Use Decimal and ROUND_HALF_UP for money. Normalize names with NFC and casefold.
 Keep explicit None distinct from a missing key when combining settings.
 Check that the repair addresses the cause in the report and preserves its other stated expectations.
+For rolling means, reject a nonpositive window and any window longer than the input, including empty input.
```

## Kết quả

Ứng viên qua guard và được khóa trong bản sao từ CP2. Harness chạy 40 cặp ở chế độ `mock` với ngưỡng core. OpenCode dự đoán +5 điểm phần trăm đạt và +16% token.

| Chỉ số | Ứng viên OpenCode | Ứng viên core |
|---|---:|---:|
| v0 đạt | 20/40 | 20/40 |
| v1 đạt | 22/40 | 23/40 |
| Cải thiện / hồi quy | 5 / 3 | 5 / 2 |
| Hồi quy protected | 0 | 1 |
| Lỗi nghiêm trọng | 0 | 0 |
| Δpass (điểm phần trăm) | +5.00 | +7.50 |
| Δtoken | +5.71% | +8.89% |
| McNemar exact p | 0.7266 | 0.4531 |
| CI bootstrap 90% (điểm phần trăm) | [-7.50, 17.50] | [-2.50, 17.50] |
| Gate | REJECT | REJECT |

Gate OpenCode trả mã 1. CP4 qua 9/9 kiểm tra.

- Tăng ròng 2 thấp hơn ngưỡng 4.
- Số bài hồi quy 3 vượt ngưỡng 2.

Hai đề xuất nhắm vào hai cụm lỗi khác nhau. Một lượt đo cho mỗi đề xuất chỉ cho phép so sánh hai ứng viên trong harness mock.

SHA-256 cấu hình ứng viên `45bbcbb04ba5d963e90d4fa87db2dd364130f2df0491f8f3032f5d416481f162`

SHA-256 khóa thí nghiệm `cbe4c2c2e7ad372e4bb7e81a6796bbca16df8c17093b9f7c4a9d8f343e69e4d2`
