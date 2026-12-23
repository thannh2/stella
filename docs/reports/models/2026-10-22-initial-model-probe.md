# Model probe — Stella

Started (UTC): 2026-10-22T16:30:11.293657+00:00

One request per case/model; 20-second HTTP timeout, no automatic retry. Requests are interleaved by case, 2 seconds apart.
A successful request means non-empty text, not guaranteed answer quality. Science answers require manual review.
This small sample cannot establish long-term reliability. No OS actions were executed.

| Model | Text replies | Errors | Arithmetic | Command JSON | Mean reply latency |
|---|---:|---:|---|---|---:|
| gemini-3.1-flash-lite | 0/3 | 3 | error | error | — |
| gemini-3.5-flash-lite | 0/3 | 3 | error | error | — |
| gemini-3.5-flash | 3/3 | 0 | pass | pass | 2.83s |
| gemini-3.8-flash | 0/3 | 3 | error | error | — |

## Individual results

### gemini-3.1-flash-lite / arithmetic
Status: api_error; duration: 2.25s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.

### gemini-3.5-flash-lite / arithmetic
Status: api_error; duration: 19.31s; HTTP: 504

Deadline expired before operation could complete.

### gemini-3.5-flash / arithmetic
Status: ok; duration: 2.03s; HTTP: n/a

4

### gemini-3.8-flash / arithmetic
Status: api_error; duration: 2.18s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.

### gemini-3.1-flash-lite / science
Status: api_error; duration: 3.29s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.

### gemini-3.5-flash-lite / science
Status: api_error; duration: 19.65s; HTTP: 504

Deadline expired before operation could complete.

### gemini-3.5-flash / science
Status: ok; duration: 4.17s; HTTP: n/a

Khối lượng là lượng chất chứa trong vật và không thay đổi theo vị trí, có đơn vị đo là kilôgam (kg). Trong khi đó, trọng lượng là độ lớn của lực hấp dẫn tác dụng lên vật nên có thể thay đổi tùy theo vị trí, có đơn vị đo là newton (N).

### gemini-3.8-flash / science
Status: api_error; duration: 7.81s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.

### gemini-3.1-flash-lite / command_json
Status: api_error; duration: 2.58s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.

### gemini-3.5-flash-lite / command_json
Status: api_error; duration: 19.13s; HTTP: 504

Deadline expired before operation could complete.

### gemini-3.5-flash / command_json
Status: ok; duration: 2.30s; HTTP: n/a

{"action":"set_system_volume","arguments":{"level":50}}

### gemini-3.8-flash / command_json
Status: api_error; duration: 1.17s; HTTP: 503

This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.
