# Nguyễn Đức Nhật - 2A202603812
# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock`, model `qwen/qwen3-coder-30b-a3b-instruct`. Đo trong WSL với Python 3.11.18. |
| Lý do chọn ngưỡng trước val | Giữ bộ ngưỡng mẫu. Trên 40 cặp, yêu cầu tăng ròng ít nhất 4 bài (+10 điểm phần trăm), tối đa 2 hồi quy, 0 hồi quy protected và 0 lỗi nghiêm trọng. Giới hạn tăng token 20% để kiểm soát chi phí. Báo cáo p và CI, dùng mức tăng thực tế làm tiêu chí quyết định. Yêu cầu smoke 3/3 trước khi đổi ACTIVE. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Ứng viên riêng do lệnh `propose` tạo từ `idea.json`. Diff chỉ bổ sung hai câu vào `system_prompt.md`. Lỗi mã hóa khi nhập liệu làm mất dấu trong trường `hypothesis` của ý tưởng và metadata. Giả thuyết đọc được ở `failure_clusters.json`. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 4139d553461866297f041359eaff1a3f923aa4cacb76bfddbbe01b05f5edc31d |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 10 pp |
| Dự đoán Δtoken | 5 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 18 / 5 / 2 / 15 |
| Hồi quy protected | 1 |
| Δpass | 7,50 pp |
| McNemar exact p | 0,4531 |
| Khoảng tin cậy 90 % | -2,50 đến 17,50 pp |
| Δtoken | 8,89 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Cả hai câu dựa trên `dev-chunk-50ce085b3a` và `dev-chunk-5a0b7d48d0`. Trace cho thấy test công khai đạt nhưng evaluator ghi `edge_empty`. Câu đầu làm rõ yêu cầu từ chối đầu vào rỗng và kích thước không dương trong hai issue. Câu sau giữ lô cuối chưa đầy theo issue. Source ban đầu chỉ duyệt tới `len(items)-size+1`, nên có thể bỏ phần dư. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | REJECT (mã 1). Tăng ròng 3 bài thấp hơn ngưỡng 4 và có 1 hồi quy protected trong khi ngưỡng là 0. Hai hồi quy tổng chạm ngưỡng cho phép, 0 lỗi nghiêm trọng và mức tăng token dưới 20%. Hai lần chạy gate cho cùng JSON. ACTIVE ở v0. |
| Δpass và Δtoken: dự đoán so với đo thật | Dự đoán +10 điểm phần trăm, đo +7,50 (20/40 → 23/40), thấp hơn dự đoán 2,50 điểm phần trăm. Token tăng 8,89% so với dự đoán 5%, cao hơn 3,89 điểm phần trăm. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | **Trượt → đạt (5)** `val-merge-config-ab1d9cd77f` (merge_config), `val-normalize-name-9e8f1ddaab` (normalize_name), `val-paginate-2f5a39369a` (paginate), `val-parse-ts-8ddd7cdd5c` (parse_ts), `val-round-money-a9c0827bec` (round_money). **Đạt → trượt (2)** `val-merge-config-47b56aaf6e` (merge_config, protected, edge_none), `val-round-money-8efec29567` (round_money, edge_rounding). Không có bài chunk nào đổi kết quả, nên số tăng ròng chung chưa chứng minh giả thuyết về chunk. Nhóm round_money đổi theo cả hai chiều. |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Có 40 cặp và chỉ 7 cặp bất đồng. CI bootstrap 90% từ −2,5 đến +17,5 điểm phần trăm chứa 0, McNemar exact p = 0,453125. Việc chọn bản tốt nhất sau nhiều lượt trên cùng val sẽ làm ước lượng lạc quan. Kết quả mock còn phụ thuộc vào cách bộ mô phỏng phản ứng với prompt. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | **CHƯA ĐO**. Chưa có số liệu để so mức cải thiện và hồi quy trên tập độc lập sau freeze. |
| Bước tiếp theo và cách kiểm chứng | Trong một thí nghiệm mới, kiểm tra trên dev xem mỗi chỉ dẫn có làm tăng tỷ lệ đạt ở nhóm chunk hay không. Khóa ứng viên và tiêu chí trước khi đo theo cặp trên tập độc lập. Theo dõi riêng số bài chunk cải thiện, hồi quy protected và chi phí token. |

## Phần mở rộng

Các phép đo S1, S2 và S6 chạy ở chế độ `mock` trong bản sao workspace. S5 dùng cùng fixture cho Docker và subprocess.

| Mục | Kết quả | Bằng chứng |
|---|---|---|
| S1 · Memory có hạn dùng | TTL 7 ngày, lọc theo `family` và thời điểm đo. Drift tăng từ 1/6 lên 2/6 khi hết hạn. `drift-paginate-031bd33a6d` hết lỗi `edge_bounds`. | `results/s1_memory.json` |
| S2 · Chọn ứng viên tốt nhất | Val của 5 ứng viên gồm `batch` 24/40, `order` 24/40, `rolling` 29/40, `boundaries` 30/40, `settings` 22/40. Chọn `boundaries` theo điểm val cao nhất, hòa thì lấy ID đứng trước. Bản chọn đạt 15/20 trên `val_b`, bằng tỷ lệ 75% trên val. Trong mô phỏng 5.000 lượt với tỷ lệ thật 60%, trung bình điểm cao nhất là 69,01%. | `results/s2_search.json` |
| S3 · DSPy và GEPA | Tối ưu qua OpenRouter với 15 lượt metric trên dev. Guard đạt. Gate mock REJECT, v0 20/40 và ứng viên 9/40. | `results/s3_gepa.json`, `results/s3_usage.jsonl` |
| S4 · OpenCode | Thử công cụ thay thế. Guard đạt, v1 đạt 22/40, gate REJECT vì tăng ròng 2 bài và có 3 hồi quy. Điểm S4 cần giảng viên xác nhận. | `results/s4_opencode.md` |
| S5 · Sandbox Docker | Docker và subprocess đều pass. `passed`, `timed_out` và `error` khớp nhau. | `results/s5_sandbox.json` |
| S6 · Độ ổn định và drift | Ứng viên v1 đạt 23/40 ở cả ba lượt. Pass@3 và pass³ cùng 57,5%. Chuỗi mô phỏng 94% → 91% → 84% → 79% kích hoạt cảnh báo ở tuần 3 và 4 với ngưỡng 85%. | `results/s6_reliability.json` |

S1 dùng hai mốc giờ UTC mô phỏng. Chỉ tác vụ cùng họ `paginate` nhận bản ghi memory khi thời điểm đo còn trước `created_at + ttl`. Lời nhắc cũ yêu cầu báo lỗi với đầu vào rỗng hoặc offset vượt cuối danh sách, trong khi hợp đồng drift yêu cầu trả danh sách rỗng.

Để tái lập S2, mỗi ứng viên chép cấu hình v0 và nối đúng một dòng `lesson` từ JSON vào cuối prompt. Đo năm bản bằng `tools/eval_split.py --split val`, rồi đo bản được chọn bằng `--split val_b`. Kết quả bằng nhau ở hai tập trong lần đo này. Mô phỏng cho thấy điểm của ứng viên thắng có thể thiên lệch do chọn theo val. `val_b` ở đây thuộc phép đo S2, còn kết quả held-out của ứng viên core vẫn **CHƯA ĐO**.

Ba lượt S6 dùng cùng cấu hình v1, mode và seed, với ID lượt riêng. Mock cho kết quả tất định. Chuỗi theo tuần chỉ minh họa điều kiện kích hoạt cảnh báo.

S3 dùng hai nhóm dev tách nhau trong GEPA. Metric chấm bản vá bằng policy, test công khai và evaluator. Phản hồi chữ nêu loại lỗi sau khi đã rút gọn. Ứng viên được khóa áp dụng cùng ngưỡng core và chạy 40 cặp bằng harness mock trong bản sao. GEPA chấp nhận biến thể vì nhóm dev nhỏ tăng từ 1/2 lên 2/2. GEPA giữ cấu hình gốc vì hai bản cùng đạt 3/4 trên nhóm dev dùng để chọn. Phép thử gate dùng biến thể này đã chọn trước val và chuyển chỉ dẫn định dạng đầu ra từ trường DSPy sang khối Python của harness. Các lý do gate ghi nhận gồm Tăng ròng -11 thấp hơn ngưỡng 4, Số bài hồi quy 16 vượt ngưỡng 2, Số bài protected hồi quy 4 vượt ngưỡng 0, Mức tăng token (%) 37.069981781159576 vượt ngưỡng 20. Lượt đầu giữ cấu hình gốc sau 24 lần chấm dev. Tổng hai lượt dùng 39 lượt metric. Ledger DSPy có 49 lượt gọi, tách khỏi ledger core.
