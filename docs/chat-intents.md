# Intent của tin nhắn chat

Mỗi tin nhắn của người dùng được orchestrator (`OrchestratorAgent`) đọc cùng 10 tin nhắn gần nhất, rồi chọn một trong 7 flow của `CATALOG` (`src/orchestration/task_planner.py:21`). Flow được chọn quyết định intent của câu trả lời (`FLOW_INTENT`, `src/orchestration/task_planner.py:74`), và intent đó được lưu ở `messages.intent`; phần có cấu trúc của câu trả lời nằm ở `messages.metadata` (bảng ở `docs/api.md`, mục `GET /conversations/{conversation_id}`). Nhiều flow có thể chung một intent: flow quyết định chạy gì, intent quyết định frontend hiển thị gì. Mô tả của từng flow trong `CATALOG` là thứ duy nhất orchestrator dựa vào để chọn, nên muốn đổi cách phân loại thì sửa mô tả đó. Tên gọi flow, agent, purpose và biến model ở `docs/naming.md`.

## Câu hỏi nào ra intent nào

| Intent | Flow | Câu hỏi có nội dung như thế nào | Ví dụ | Chỉ có trong |
|---|---|---|---|---|
| `advice` | `normal_answer` | Chào hỏi, cảm ơn, tạm biệt, trò chuyện, hỏi app làm được gì; câu hỏi về plan của trip đang mở mà plan đã trả lời được. Không tìm web; có plan thì trả lời từ plan (`NormalAnswerAgent.about_plan`), không có thì `NormalAnswerAgent.general`. `metadata = null` | "xin chào", "Ngày 2 đi những đâu?", "Tổng chi phí bao nhiêu?" | Cả hai |
| `advice` | `advice` | Mọi câu hỏi du lịch còn lại: mẹo chung, thông tin về một địa điểm (ở khu nào, xem gì, đi lại, lễ hội, visa), lời khuyên cho chuyến đi đã có điểm đến, câu hỏi về một nơi trong plan mà plan không trả lời được. **Luôn tìm web** với câu query orchestrator viết trong `step.task` (không có kết quả thì tìm lại với thêm "travel guide"), rồi `AdviceAgent` trả lời. Câu trả lời trích nguồn bằng `[n]`; `metadata = {"searched": true, "sources": [{"n", "title", "url"}]}`, nguồn đánh số từ 1 theo thứ tự đã lưu, chỉ nguồn có url http(s) (`cited_sources`, `src/orchestration/flows/advice.py`). Search lỗi hoặc hết quota thì vẫn trả lời, `sources = []` | "Đi biển nên mang gì?", "Tôi muốn đi Hải Phòng 3 ngày, nên ở khu nào?", "Tháng 7 Đà Nẵng có lễ hội gì?" | Cả hai |
| `discover` | `discover` | Muốn ý tưởng đi đâu, hoặc muốn đi chơi mà chưa có điểm đến. Draft còn thiếu thì mở thẻ hỏi nhu cầu 6 bước, đủ rồi thì gợi ý điểm đến | "Tôi muốn đi du lịch biển", "gợi ý chỗ đi chơi cuối tuần" | Cả hai |
| `booking_search` | `hotel_search` | Tìm khách sạn ở một nơi đã nêu tên, hoặc giá mỗi đêm | "Khách sạn 4 sao ở Đà Nẵng giá bao nhiêu một đêm?" | Cả hai |
| `booking_search` | `flight_search` | Tìm vé máy bay, tàu, xe giữa hai nơi, hoặc giá vé | "vé máy bay Hà Nội đi Đà Nẵng" | Cả hai |
| `create_trip` | `create_trip` | Nhờ thẳng app lên plan cho một trip mới ngay bây giờ, hoặc trả lời "có", "ok", "yes" ngay sau khi assistant hỏi có muốn lên plan không | "Tạo plan trip Đà Lạt 3 ngày cho 2 người đi từ Hà Nội cho tôi" | Cả hai, trừ khi muốn sửa trip đang mở |
| `edit_plan` | `edit_plan` | Sửa plan của trip đang mở: thêm, dời, thay, bỏ, đổi ngày, số người, nơi đi, ngôn ngữ | "Đổi ngày 2 sang đi Cát Bà" | Chat của trip |

## Tin nhắn không qua orchestrator

| Khi nào | Chạy gì |
|---|---|
| Tin nhắn gõ tay bị guardrail chặn (`GUARDRAIL_CONFIG` trong `src/orchestration/guard.py`, prompt và denylist ở `src/guardrail/prompt/*.txt`: `denylist`, rồi `travel_only` chấm `off_topic`, `prompt_injection`, `harmful` từ 0.7) | Trả câu cố định `OFF_TOPIC` (`src/orchestration/guard.py`), lưu `advice` với `{"blocked": true, "guard": ..., "category": ...}`. Guard chạy trước orchestrator (`src/orchestration/orchestrator.py`, `_dispatch`); guard lỗi thì tin nhắn đi tiếp. Bấm thẻ không qua guard |
| `POST /chat` có `discover_message_id` | Đóng thẻ hỏi nhu cầu, gợi ý điểm đến từ draft hiện có. Lưu `discover` với `{"kind": "suggestions"}` |
| `POST /chat` có `booking_message_id` và `dates` | Đóng thẻ chờ ngày, tìm khách sạn hoặc vé với ngày đã chọn. Lưu `booking_search` với `status = results` |
| `PATCH /conversations/{id}/messages/{message_id}` trả lời một bước | Ghi câu trả lời vào thẻ và draft, không gọi AI |
| Bấm Create trên form | `POST /trips` với `message_id` đặt `metadata.status` của form từ `open` thành `created` kèm `trip_id` (`src/api/routes/trips.py`) |
| Bấm Cancel trên form | `PATCH` với `{"status": "canceled"}` đặt `metadata.status` thành `canceled` |

## Các quy tắc code đè lên lựa chọn của orchestrator

- Orchestrator hỏi lại vì chưa rõ câu hỏi (`needs_clarification`): lưu `advice` với `metadata = {"clarify": true}` (`src/orchestration/orchestrator.py:100-103`).
- Orchestrator chọn một flow không có trong `CATALOG` (kể cả `web_lookup` cũ), hoặc không chọn được flow nào sau một lần sửa: chạy `normal_answer`, không tìm web (`src/orchestration/task_planner.py:108`).
- Orchestrator chia câu hỏi thành nhiều bước: chỉ bước đầu tiên chạy, các bước sau bị bỏ (`src/orchestration/task_planner.py:105-106`).
- `discover` khi đã có thẻ hỏi nhu cầu đang mở (người dùng gõ thay vì bấm): đóng thẻ đó rồi gợi ý luôn, không mở thẻ mới (`src/orchestration/flows/discover.py:94-96`).
- `hotel_search` hoặc `flight_search` khi trip đang mở và draft đều không có ngày, ngày đó đã qua hoặc sai luật: lưu thẻ chờ ngày `need_dates` thay vì tìm (`src/orchestration/flows/booking.py:62-64`). Vé luôn có nơi đi: nơi người dùng nói trong tin nhắn, rồi trip đang mở, `request_draft`, thành phố hiện tại (`default_origin`), cuối cùng là Hà Nội. Nơi người dùng tự nói được lưu vào `request_draft`, thành phố hiện tại thì không.
- `edit_plan` khi không có trip đang mở có plan: trả câu cố định "Hãy mở chuyến đi bạn muốn thay đổi rồi nhắn lại cho mình nhé." (`src/orchestration/flows/edit_plan.py:56-57`).

## Ranh giới dễ nhầm

- `normal_answer` và `advice`: chào hỏi, trò chuyện và câu hỏi mà plan đang mở đã trả lời được là `normal_answer`. Mọi câu hỏi du lịch khác, kể cả mẹo chung không gắn địa điểm, là `advice` và luôn tìm web.
- `advice` và `create_trip`: nói muốn đi đâu đó kèm một câu hỏi (ở đâu, đi bằng gì, xem gì) là `advice`. Chỉ khi nhờ thẳng "lên plan", "tạo trip" mới ra `create_trip`.
- `advice` và `hotel_search`: hỏi khách sạn ở một nơi cụ thể (giá, số sao) là `hotel_search`, có thẻ. Hỏi chung nên ở khu nào là `advice`.
- `discover` và `advice`: chưa có điểm đến và cần ý tưởng là `discover`. Đã nêu điểm đến và hỏi về nó là `advice`.
- `advice` với `clarify` và thẻ hỏi nhu cầu: thẻ hỏi thông tin cơ bản của chuyến đi khi đang tìm điểm đến. `clarify` là orchestrator không hiểu câu hỏi.
