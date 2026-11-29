# Tên gọi trong chat và orchestration

Bộ tên đã chốt cho luồng chat: flow, intent, file, agent, purpose và biến model. Đã áp dụng vào code. Khi đặt tên mới trong `src/orchestration`, `src/agents` hay thêm purpose, theo đúng các nghĩa ở đây.

## 1. Thuật ngữ

Mỗi từ chỉ dùng với đúng một nghĩa.

| Từ | Nghĩa |
|---|---|
| **orchestrator** | Bước đọc tin nhắn rồi chọn flow: `OrchestratorAgent`, `orchestration/orchestrator.py`. Không gọi là "router" |
| **flow** | Thứ orchestrator chọn, là một tên trong `CATALOG`. Mỗi flow là một chuỗi bước cố định trong code |
| **intent** | Giá trị lưu ở `messages.intent`, cho frontend biết cách hiển thị câu trả lời. Nhiều flow có thể chung một intent |
| **agent** | Class trong `src/agents/`, kế thừa `BaseAgent`, cho các bước gọi LLM của một flow. Có hai cách trả lời, độc lập nhau: `ask_json` (JSON có schema, kiểm tra, sửa một lần) và `ask_stream` (text tự do, stream từng token, không schema, không sửa) |
| **purpose** | Tên một bước gọi LLM, dùng để chọn model và ghi vào `llm_calls.purpose` |

## 2. Flow và intent

| Flow | Dùng khi | Search web | Intent lưu |
|---|---|---|---|
| `normal_answer` | Chào hỏi, cảm ơn, tạm biệt, trò chuyện, hỏi app làm được gì; câu hỏi về plan của trip đang mở mà plan đã trả lời được ("ngày 2 đi đâu?", "tổng chi phí bao nhiêu?") | Không | `advice` |
| `advice` | Mọi câu hỏi du lịch còn lại: mẹo chung (mang gì, chống say xe), thông tin về một địa điểm (ở khu nào, xem gì, đi lại, lễ hội, visa), lời khuyên cho chuyến đi đã có điểm đến, câu hỏi về một nơi trong plan mà plan không trả lời được | **Luôn search.** `step.task` là câu query; câu trả lời trích nguồn `[n]`; `metadata.searched = true` | `advice` |
| `discover` | Muốn ý tưởng đi đâu, chưa có điểm đến | Có (query do code tạo từ draft) | `discover` |
| `hotel_search` | Tìm khách sạn ở một nơi đã nêu tên | Có | `booking_search` |
| `flight_search` | Tìm vé máy bay, tàu, xe giữa hai nơi | Có | `booking_search` |
| `create_trip` | Nhờ thẳng app lập plan cho trip mới | Không | `create_trip` |
| `edit_plan` | Sửa plan của trip đang mở | Không | `edit_plan` |

- `web_lookup` bị bỏ. Phần việc của nó nay thuộc `advice`.
- Orchestrator chọn flow không có trong `CATALOG`, hoặc không chọn được flow nào: chạy `normal_answer`. Trước đây trường hợp này chạy `advice`.
- Orchestrator hỏi lại (`needs_clarification`): giữ như cũ, lưu intent `advice` với `{"clarify": true}`.
- Search của `advice` lỗi hoặc hết quota Tavily: vẫn trả lời nhưng không có nguồn.
- Giá trị intent (`advice`, `discover`, `booking_search`, `create_trip`, `edit_plan`) và các `metadata.kind` (`questionnaire`, `suggestions`, `hotel`, `flight`) giữ nguyên.

## 3. File trong `src/orchestration/`

| Hiện tại | Tên mới | Nội dung |
|---|---|---|
| `orchestrator.py` | giữ nguyên | `stream_reply`, `_dispatch` gọi `flows.<flow>.run(...)` |
| `state_manager.py` | giữ nguyên | |
| `task_planner.py` | giữ nguyên | `CATALOG`; `AGENT_INTENT` → `FLOW_INTENT`; `Task.agent` → `Task.flow` |
| `routing_schema.py` | giữ nguyên | |
| `events.py` | giữ nguyên | |
| `guard_turn.py` | `guard.py` | Guard không phải là flow |
| `handlers.py` (`give_travel_advice`, `answer_about_plan`) | `flows/normal_answer.py` | |
| `handlers.py` (`answer_from_research`) | `flows/advice.py` | |
| `handlers.py` (`edit_plan`) | `flows/edit_plan.py` | |
| `handlers.py` (phần dùng chung: `build_prompt`, `sources_text`, `conversation_text`, `localized`, ...) | `prompt_text.py` | |
| `discovery_turn.py` | `flows/discover.py` | |
| `booking_turn.py` | `flows/booking.py` | `hotel_search` và `flight_search` |
| `create_trip_turn.py` | `flows/create_trip.py` | |

Mỗi file flow có một hàm vào là `run(...)`. Flow nhận lượt bấm lại trên thẻ có thêm `run_follow_up(...)`, thay cho `run_suggest_turn` và `run_booking_follow_up`.

## 4. Agent

| Hiện tại | Tên mới | Việc |
|---|---|---|
| `OrchestratorAgent` | giữ nguyên | Chọn flow |
| (không có, đang là `stream_answer` trong `handlers.py`) | `NormalAnswerAgent` (`src/agents/normal_answer_agent.py`) | Flow `normal_answer`, dùng `ask_stream`. Method `about_plan(...)` (prompt `plan_answer_prompt`) và `general(...)` (prompt `travel_advice_prompt`) |
| (không có, đang là `stream_answer` trong `handlers.py`) | `AdviceAgent` (`src/agents/advice_agent.py`) | Flow `advice`, dùng `ask_stream`. Method `from_sources(...)` (prompt `trip_research_answer_prompt`); search và lưu sources vẫn do flow làm trước khi gọi agent |
| `CreateTripAgent` | `TripDraftAgent` | Đọc chat để điền draft hoặc form trip, dùng ở `discover` và `create_trip`. Không tạo trip |
| `DiscoverSuggestAgent` | `DestinationSuggestAgent` | Gợi ý điểm đến từ draft và kết quả search |
| `HotelOptionsAgent`, `FlightOptionsAgent` | `BookingAgent` (`src/agents/booking_agent.py`) | Viết câu trả lời ngắn và các thẻ từ kết quả search, dùng ở `hotel_search` và `flight_search`. Có hai method: `hotels(...) -> HotelOptionsReply` và `flights(...) -> FlightOptionsReply` |

- `BaseAgent` có thêm `ask_stream(purpose, prompt, content, ctx) -> Iterator[str]`, gọi `ModelRouter.stream`: lỗi trước token đầu tiên thì thử model kế tiếp, lỗi sau đó thì báo lỗi. `ask_stream` không format schema và không gọi `call_json`. `stream_answer` trong `handlers.py` bị bỏ.
- `BookingAgent` có hai method thay vì một `run(kind, ...)`, vì hai schema đầu ra khác nhau (hotel có `place`; flight có `origin`, `destination`). Hai method giữ đúng kiểu trả về, nên chỗ gọi không phải kiểm tra lại kiểu.
- Tên prompt trong `core/prompts` đổi theo tên agent, ví dụ `create_trip_prompt` → `trip_draft_prompt`. `BookingAgent` vẫn dùng hai prompt riêng: `hotel_options_prompt` và `flight_options_prompt`.

## 5. Purpose

Mỗi purpose là đúng một bước gọi LLM.

| Hiện tại | Tên mới | Do ai gọi |
|---|---|---|
| `classify` | `orchestrate` | `OrchestratorAgent` |
| `guard` | giữ nguyên | guardrail |
| `discover` | `trip_draft` | `TripDraftAgent` |
| `suggest` | `suggest_destinations` | `DestinationSuggestAgent` |
| `answer` | `normal_answer` | `NormalAnswerAgent` |
| `answer` | `advice` | `AdviceAgent` |
| `answer` | `hotel_options` | `BookingAgent.hotels` |
| `answer` | `flight_options` | `BookingAgent.flights` |
| `generate` | `generate_plan` | Worker lập plan |
| `edit` | `edit_plan` | Sửa plan từ chat |
| `repair` | giữ nguyên | Sửa JSON lỗi |
| `embed` | giữ nguyên | Embedding guard |

`llm_calls.purpose` có `CHECK`, nên việc đổi tên cần một migration mới: sửa constraint và cập nhật các dòng cũ.

## 6. Biến model

Mỗi biến là **một** model id, không phải danh sách fallback.

| Biến | Purpose | Người dùng đổi được | Model lỗi thì |
|---|---|---|---|
| `GUARD_MODEL` | `guard` | Không | Tin nhắn đi tiếp |
| `ORCHESTRATOR_MODEL` | `orchestrate` | Không | Chạy `normal_answer` |
| `CHAT_MODEL` | `normal_answer`, `advice`, `trip_draft`, `suggest_destinations`, `hotel_options`, `flight_options`, `edit_plan`, `generate_plan` | Có. Đây là "Auto"; `conversations.chat_model` được thử trước | Model người dùng chọn bị lỗi thì lùi về `CHAT_MODEL`. `CHAT_MODEL` lỗi thì lượt chat báo lỗi; job lập plan thử lại theo `max_attempts` |

- Bỏ `PLANNER_MODELS`, `CHAT_MODELS` và `CLASSIFIER_MODELS`. Phải sửa `.env` theo.
- `EMBEDDING_MODELS` giữ nguyên.
- `repair` không có biến riêng: nó chạy lại đúng model vừa trả JSON lỗi (`call_json`), chỉ ghi log với purpose `repair`.
- Worker lập plan không gắn với conversation, nên luôn dùng `CHAT_MODEL`.
- `GET /models`: `default_model` là `CHAT_MODEL`.

## 7. Giữ nguyên

- `AgentSpec` và `RoutingStep.agent` trong `routing_schema.py`: `agent` là khóa JSON mà model orchestrator đọc và ghi trong prompt, nên không đổi thành `flow`.
- `PLANNER_TIMEOUT_S`: timeout dài cho `generate_plan`, `edit_plan` và `repair`.
- `ModelRouter`: router chọn model theo purpose, không phải bước chọn flow.

## 8. Docs liên quan

- `docs/chat-intents.md`: bảng flow, quy tắc phân biệt, các tham chiếu `file:line`.
- `docs/intent-flow.html`: các `node(...)` và `STEPS`.
- `docs/api.md`: `chat_model`, `default_model`, tên biến model.
- `docs/database-schema.drawio`: không cần sửa, vì chỉ đổi giá trị `CHECK`, không đổi cột.
- `README.md` và `.env.example`: tên biến model.
- `CLAUDE.md`: phần Architecture (`orchestration`) và Docs (`FLOW_INTENT`).
