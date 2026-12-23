"""Run: .venv\\Scripts\\python.exe -B chat_terminal.py --provider groq"""
import argparse
import os
import sys
import sqlite3
from contextlib import ExitStack
from collections import deque
from pathlib import Path
from types import SimpleNamespace

from config import load_settings
from core_brain.local_commands import handle_local_command
from core_brain.confirmation import ConfirmationManager, is_confirmation_only
from core_brain.task_manager import TaskManager
from core_brain.memory_store import MemoryStore, handle_memory_command
from tools_setup.check_gemini import safe_error_detail


def select_provider(option=None):
    provider = (option if option is not None else os.getenv("CHAT_PROVIDER", "gemini")).strip().casefold()
    if provider not in {"gemini", "groq"}:
        raise ValueError("CHAT_PROVIDER must be gemini or groq")
    return provider


def run_session(chat, api_key, input_fn=None, output=print, provider="gemini", memory=None, extractor=None, youtube=None, restrict_displays=False, voice=None, speaker=None, spotify=None, voice_confirm=False):
    from google.genai.errors import APIError
    import httpx

    label = {"gemini": "Gemini", "groq": "Groq"}[provider]
    input_fn = input_fn or input
    raw_output = output
    speech_enabled = speaker is not None
    def output(message):
        nonlocal speech_enabled
        raw_output(message)
        prefixes = ("Stella: ", "Stella (local): ")
        prefix = next((p for p in prefixes if isinstance(message, str) and message.startswith(p)), None)
        if speech_enabled and prefix:
            try:
                speaker.speak(message[len(prefix):])
            except KeyboardInterrupt:
                raw_output("Đã ngắt giọng đọc; tiếp tục nhập yêu cầu.")
            except Exception as exc:
                speech_enabled = False
                raw_output("Giọng đọc đã tắt do lỗi " + type(exc).__name__ + "; phần chữ vẫn hoạt động.")
    if speaker is not None:
        output("Giọng trả lời Windows: " + speaker.voice + ". /tts off|on|test, /voices. Ctrl+C ngắt lúc đang đọc.")
    if voice is not None:
        output("Giọng nói: /voice để thu; /microphones để xem thiết bị. Chép lời qua Groq, duyệt bằng bàn phím trước khi xử lý.")
    if youtube is not None:
        youtube.input_fn, youtube.output = input_fn, output
        output("YouTube/màn hình: bật. /displays, /display <số>, /youtube. Dùng app YouTube đã cài; chưa phát nhạc.")
    if spotify is not None:
        spotify.input_fn, spotify.output = input_fn, output
        output("Spotify/màn hình: bật. /spotify để mở app trên màn phụ; chưa chọn hoặc phát bài hát.")
    if voice_confirm:
        if voice is None or speaker is None:
            raise ValueError("Voice confirmation requires microphone and speaker adapters")
        from core_audio.voice_confirmation import VoiceConfirmation
        adapter = VoiceConfirmation(voice, speaker.speak, input_fn, output)
        def confirm_request(confirmations, request, prompt):
            if not speech_enabled:
                output("Giọng đọc đang tắt; lần này xác nhận bằng bàn phím.")
                return confirmations.submit(request.id, input_fn(prompt))
            return adapter.confirm(confirmations, request, prompt)
        for tool in (youtube, spotify):
            if tool is not None:
                tool.confirm_request = confirm_request
        output("Xác nhận giọng nói cho YouTube/Spotify: nhập /voice tại câu hỏi đang chờ, nói đồng ý kèm mã hoặc hủy; hạn 30 giây.")
    if memory is not None:
        output("Bộ nhớ SQLite: bật. /memory help để xem lệnh. Mục liên quan được gửi tới API khi hỏi.")
    if extractor is not None:
        if memory is None:
            raise ValueError("Memory extraction requires a store")
        output("Trích xuất LLM: bật. Thêm tối đa 1 yêu cầu API mỗi lượt; mọi thay đổi lâu dài cần bạn duyệt.")
    manager = getattr(chat, "task_manager", None)
    manager = manager if isinstance(manager, TaskManager) else TaskManager()
    manager.restrict_displays = restrict_displays
    if restrict_displays:
        output("Phạm vi mặc định: màn phụ. /main <yêu cầu> cho phép màn chính trong đúng lượt này. App chưa hỗ trợ màn phụ sẽ bị chặn.")
    def stop_task():
        manager.stop()
        if isinstance(getattr(chat, "task_manager", None), TaskManager):
            chat.cancel_task()
    def clear_context():
        stop_task()
        for name in ("history", "turns"):
            history = getattr(chat, name, None)
            if isinstance(history, (list, deque)):
                history.clear()
    output("Nh\u1eadp c\u00e2u h\u1ecfi; /quit để thoát. Giữ tối đa 10 lượt hỏi đáp gần nhất trong RAM.")
    output(f"Lịch sử được gửi tới {label} làm ngữ cảnh; không lưu hội thoại xuống ổ đĩa.")
    output("/task: xem tr\u1ea1ng th\u00e1i; /stop: d\u1eebng t\u00e1c v\u1ee5 kh\u00f4ng g\u1ecdi AI.")
    output("Lệnh CMD phải chạy ở dấu nhắc D:\\Project\\stella>, sau khi thoát bằng /quit.")
    while True:
        try:
            text = input_fn("Bạn: ").strip()
        except (EOFError, KeyboardInterrupt):
            output("\nĐã kết thúc phiên.")
            stop_task()
            return 0
        if text.casefold() == "/quit":
            output("Đã kết thúc phiên.")
            stop_task()
            return 0
        if not text:
            continue
        manager.main_requested = False
        if text.casefold() == "/voices" or text.casefold().startswith("/tts"):
            if speaker is None:
                output("Giọng trả lời chưa bật/không khả dụng. Khởi động với --speak và kiểm tra giọng Windows.")
                continue
            command = text.casefold()
            if command == "/voices":
                output("\n".join(v["name"] + " | " + v["language"] for v in speaker.voices))
            elif command in {"/tts on", "/tts off"}:
                speech_enabled = command.endswith(" on")
                output("Giọng đọc: " + ("bật" if speech_enabled else "tắt"))
            elif command == "/tts test" and speech_enabled:
                output("Stella: Xin chào, mình là Stella. Mình đang dùng giọng đọc tiếng Việt của Windows.")
            else:
                output("Dùng /tts on, /tts off, /tts test (khi bật), hoặc /voices.")
            continue
        if text.casefold() in {"/voice", "/microphones"}:
            if voice is None:
                output("Khởi động với --provider groq --voice để bật microphone chủ động.")
                continue
            stop_task()
            try:
                if text.casefold() == "/microphones":
                    output("\n".join(f"{i}: {name}" for i, name in voice.recorder.microphones()) or "Không có microphone.")
                    continue
                text = voice.read(input_fn, output)
                if text is None:
                    continue
            except (EOFError, KeyboardInterrupt):
                output("Đã hủy thu/duyệt giọng nói; chưa xử lý yêu cầu.")
                continue
            except Exception as exc:
                if isinstance(exc, httpx.HTTPStatusError):
                    output(f"Lỗi chép lời Groq HTTP {exc.response.status_code}; không tự thử lại.")
                elif isinstance(exc, ValueError):
                    output(str(exc))
                else:
                    output("Chưa hoàn thành đầu vào giọng nói: " + type(exc).__name__ + ". Kiểm tra microphone/thư viện/kết nối.")
                continue
        if is_confirmation_only(text):
            stop_task()
            output("Stella: Hiện không có câu hỏi xác nhận đang chờ. Hãy nói rõ yêu cầu; chưa thực hiện tác vụ.")
            continue
        if text.split(maxsplit=1)[0].casefold() == "/main":
            parts = text.split(maxsplit=1)
            if len(parts) != 2:
                output("Dùng /main <yêu cầu>; quyền chỉ áp dụng một lượt.")
                continue
            text = parts[1].strip()
            if text.startswith("/") and text.split()[0].casefold() not in {"/youtube", "/spotify"}:
                output("/main chỉ nhận một yêu cầu tác vụ hoặc /youtube, không dùng để đổi cấu hình.")
                continue
            manager.main_requested = True
        if text.split(maxsplit=1)[0].casefold() == "/spotify":
            if spotify is None:
                output("Khởi động với --secondary-apps để bật Spotify/màn hình.")
                continue
            parts = text.split(maxsplit=1)
            try:
                stop_task()
                output("Stella: " + spotify.open(text, parts[1] if len(parts) == 2 else None))
            except (EOFError, KeyboardInterrupt):
                stop_task()
                return 0
            continue
        if text.split(maxsplit=1)[0].casefold() in {"/displays", "/display", "/youtube"}:
            if youtube is None:
                output("Khởi động lại với --youtube-tools để dùng màn hình/YouTube.")
                continue
            try:
                stop_task()
                reply = youtube.command(text)
                if text.split()[0].casefold() == "/display":
                    clear_context()
                output("Stella: " + reply)
            except (EOFError, KeyboardInterrupt):
                stop_task()
                return 0
            except (ValueError, OSError, sqlite3.Error) as exc:
                output("Chưa hoàn thành: " + str(exc))
            continue
        if text.split(maxsplit=1)[0].casefold() == "/memory":
            if memory is None:
                output("Bộ nhớ chưa bật. Khởi động lại với --memory hoặc dùng tools_setup/memory_cli.py.")
                continue
            try:
                reply, mutated = handle_memory_command(memory, text)
                reset_context = mutated or (len(text.split()) > 1 and text.split()[1].casefold() in {"set", "forget"})
                if reset_context:
                    clear_context()
                output(reply)
                if reset_context:
                    output("Đã xóa ngữ cảnh hội thoại RAM và dừng tác vụ cũ để tránh dùng lại thông tin cũ.")
            except (ValueError, sqlite3.Error) as exc:
                output(str(exc) if isinstance(exc, ValueError) else "Lỗi bộ nhớ; chưa xác nhận đã lưu.")
            continue
        if text.casefold() == "/stop":
            stop_task()
            output("\u0110\u00e3 d\u1eebng t\u00e1c v\u1ee5 v\u00e0 thu h\u1ed3i quy\u1ec1n; kh\u00f4ng ho\u00e0n t\u00e1c thao t\u00e1c \u0111\u00e3 x\u1ea3y ra.")
            continue
        if text.casefold() == "/task":
            task = manager.current
            output("Ch\u01b0a c\u00f3 t\u00e1c v\u1ee5." if task is None else
                   f"Task {task.id[:8]} | {task.kind} | {task.state} | "
                   f"AI {task.model_calls}/{int('model' in task.allowed_actions)} | "
                   f"T\u00ecm {task.searches}/{int('find_apps' in task.allowed_actions)} | M\u1edf {task.launches}/1")
            continue
        local_reply = handle_local_command(text, task_manager=manager)
        if local_reply is not None:
            stop_task()
            output("Stella (local): " + local_reply)
            continue
        try:
            if extractor is not None:
                from core_brain.memory_extraction import review_proposal
                try:
                    proposal = extractor.extract(text)
                except (ValueError, KeyError, TypeError, IndexError):
                    output("Model chưa tạo được đề xuất bộ nhớ hợp lệ; chưa lưu hoặc thực hiện tác vụ. Hãy nói lại.")
                    continue
                if proposal.action in {"upsert", "forget", "clarify"}:
                    stop_task()
                handled, changed = review_proposal(memory, proposal, text, input_fn, output, ConfirmationManager())
                if changed:
                    clear_context()
                if handled:
                    continue
            context = memory.context(text) if memory is not None else ""
            answer = chat.send(text, memory_context=context) if context else chat.send(text)
        except (EOFError, KeyboardInterrupt):
            output("\nĐã dừng yêu cầu và kết thúc phiên.")
            stop_task()
            return 0
        except APIError as exc:
            output(f"Lỗi {label} (HTTP {exc.code}): " + safe_error_detail(exc, api_key))
            if exc.code == 429:
                output("Đã chạm hạn mức. Không tự thử lại hoặc chuyển nhà cung cấp.")
            output("Lượt lỗi không được thêm vào lịch sử. Gõ /quit để thoát.")
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            try:
                message = exc.response.json().get("error", {}).get("message", "")
            except (ValueError, AttributeError):
                message = "API không trả thông báo JSON đọc được."
            detail = safe_error_detail(SimpleNamespace(message=message), api_key)
            output(f"Lỗi {label} (HTTP {code}): " + detail)
            if code == 429:
                output("Đã chạm hạn mức. Không tự thử lại hoặc chuyển nhà cung cấp.")
            output("Lượt lỗi không được thêm vào lịch sử. Gõ /quit để thoát.")
        except httpx.TransportError:
            output("Lỗi kết nối hoặc hết thời gian chờ. Lượt lỗi không được thêm vào lịch sử.")
        except ValueError:
            output("Không nhận được văn bản trả lời. Lượt lỗi không được thêm vào lịch sử.")
        except Exception as exc:
            output("Không hoàn thành yêu cầu. Loại lỗi: " + type(exc).__name__)
        else:
            output("Stella: " + answer)


def confirm_app(app, input_fn=None, output=print, confirmations=None):
    """Terminal adapter; a future voice adapter can use the same begin/submit API."""
    input_fn = input_fn or input
    confirmations = confirmations if confirmations is not None else ConfirmationManager()
    request = confirmations.begin("open_app", app.id, app.name)
    name = " ".join(request.target_name.split())
    try:
        answer = input_fn(
            f"Stella mu\u1ed1n m\u1edf [{name}] | {request.target_id}. "
            f"\u0110\u1ed3ng \u00fd? [y/N] (\u0111\u1ed3ng \u00fd / m\u1edf \u0111i / h\u1ee7y, {confirmations.timeout_seconds:g} gi\u00e2y): "
        )
        result = confirmations.submit(request.id, answer)
        if result.status == "expired":
            output("X\u00e1c nh\u1eadn \u0111\u00e3 h\u1ebft h\u1ea1n; ch\u01b0a m\u1edf app. H\u00e3y n\u00f3i l\u1ea1i y\u00eau c\u1ea7u.")
        elif result.status == "unclear":
            output("Ch\u01b0a hi\u1ec3u c\u00e2u x\u00e1c nh\u1eadn; \u0111\u00e3 h\u1ee7y l\u1ea7n n\u00e0y. H\u00e3y n\u00f3i l\u1ea1i y\u00eau c\u1ea7u.")
        return result.approved
    except EOFError:
        return False
    finally:
        confirmations.cancel(request.id)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Stella: hội thoại bằng chữ với Gemini hoặc Groq.")
    parser.add_argument("--provider", choices=("gemini", "groq"), help="Override CHAT_PROVIDER in .env for this session.")
    parser.add_argument("--app-tools", action="store_true", help="Enable Groq app tools with per-app confirmation.")
    parser.add_argument("--memory", action="store_true", help="Enable explicit local SQLite memory; relevant facts are sent to the selected API.")
    parser.add_argument("--extract-memory", action="store_true", help="Groq only: implies --memory; adds one extraction request per turn and asks before writing.")
    parser.add_argument("--youtube-tools", "--secondary-apps", dest="youtube_tools", action="store_true", help="Groq: installed YouTube/Spotify on selected display; implies --app-tools and --memory.")
    parser.add_argument("--voice", action="store_true", help="Groq: opt-in microphone recording with /voice; audio sent for transcription, keyboard review required.")
    parser.add_argument("--voice-confirm", action="store_true", help="Groq: spoken per-request challenge for YouTube/Spotify; requires --secondary-apps --voice --speak.")
    parser.add_argument("--speak", action="store_true", help="Read assistant replies with an installed Windows voice; no cloud TTS. Ctrl+C interrupts reading.")
    parser.add_argument("--tts-voice", help="Exact Windows voice name; default selects an installed vi-VN voice.")
    parser.add_argument("--mic-device", type=int, help="Input device index from /microphones; default is the Windows input device.")
    parser.add_argument("--voice-seconds", type=int, default=10, choices=range(2, 21), help="Maximum recording duration, 2–20 seconds.")
    args = parser.parse_args()
    if args.voice_confirm and not (args.youtube_tools and args.voice and args.speak):
        parser.error("--voice-confirm requires --secondary-apps --voice --speak")
    if args.extract_memory:
        args.memory = True
    if args.youtube_tools:
        args.memory, args.app_tools = True, True
    with ExitStack() as stack:
        try:
            memory = stack.enter_context(MemoryStore(Path(__file__).resolve().parent / "data" / "runtime" / "memory.sqlite3")) if args.memory else None
        except (OSError, ValueError, sqlite3.Error):
            print("Không mở được bộ nhớ; phiên chưa khởi động. Không tạo dữ liệu thay thế.")
            return 1
        return start_chat(args, parser, memory)


def start_chat(args, parser, memory=None):
    try:
        from dotenv import load_dotenv
        import httpx
    except ImportError:
        print("Hãy dùng Python trong .venv đã cài python-dotenv và httpx.")
        return 1
    try:
        settings = load_settings()
        provider = select_provider(args.provider)
        if args.voice and provider != "groq":
            parser.error("--voice hiện chỉ hỗ trợ --provider groq.")
        if args.mic_device is not None and args.mic_device < 0:
            parser.error("--mic-device phải không âm.")
        if args.extract_memory and provider != "groq":
            parser.error("--extract-memory hiện chỉ hỗ trợ --provider groq.")
        if args.app_tools and provider != "groq":
            parser.error("--app-tools hiện chỉ hỗ trợ --provider groq.")
    except ValueError as exc:
        print("Lỗi cấu hình:", exc)
        return 1
    speaker = None
    if args.speak:
        try:
            from core_audio.windows_speech import WindowsSpeaker
            speaker = WindowsSpeaker(args.tts_voice)
        except Exception as exc:
            print("Chưa bật được giọng Windows (" + type(exc).__name__ + "); tiếp tục bằng chữ.")
    try:
        if provider == "groq":
            from core_brain.groq_text_chat import GroqTextChat, DEFAULT_MODEL
            key = os.getenv("GROQ_API_KEY", "").strip()
            model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
            if not key or key in {"gsk", "gsk_"}:
                print("Chưa có GROQ_API_KEY đầy đủ trong .env.")
                return 1
            print("Stella · Nhà cung cấp: Groq · Model:", model)
            with httpx.Client(headers={"Authorization": "Bearer " + key},
                              timeout=30, follow_redirects=False) as client:
                if args.app_tools:
                    from core_brain.groq_agent_chat import GroqAgentChat
                    print("Công cụ ứng dụng: bật. Chỉ mở sau khi bạn xác nhận tên app.")
                    confirmations = ConfirmationManager()
                    manager = TaskManager()
                    youtube = None
                    spotify = None
                    if args.youtube_tools:
                        from core_brain.installed_youtube import InstalledYouTubeTool, InstalledSpotifyTool
                        youtube = InstalledYouTubeTool(memory, manager)
                        spotify = InstalledSpotifyTool(memory, manager)
                    chat = GroqAgentChat(client, model, task_manager=manager,
                                         confirm=lambda app: confirm_app(app, confirmations=confirmations),
                                         youtube=youtube.open if youtube is not None else None,
                                         secondary_apps={"spotify": spotify.open} if spotify is not None else None)
                else:
                    chat = GroqTextChat(client, model)
                extractor = None
                if args.extract_memory:
                    from core_brain.memory_extraction import GroqMemoryExtractor
                    extractor = GroqMemoryExtractor(client, model)
                voice = None
                if args.voice:
                    from core_audio.terminal_voice import VoiceInput, GroqTranscriber, WindowsRecorder
                    voice = VoiceInput(GroqTranscriber(client), WindowsRecorder(args.mic_device, args.voice_seconds))
                return run_session(chat, key, provider=provider, memory=memory, extractor=extractor,
                                   youtube=youtube if args.app_tools else None, restrict_displays=True, voice=voice, speaker=speaker,
                                   spotify=spotify if args.app_tools else None, voice_confirm=args.voice_confirm)
        from google import genai
        from google.genai import types
        from core_brain.text_chat import TextChat
        if not settings.api_key.strip():
            print("Chưa có GEMINI_API_KEY trong .env.")
            return 1
        print("Stella · Nhà cung cấp: Gemini · Model:", settings.model)
        with genai.Client(
            api_key=settings.api_key.strip(),
            http_options=types.HttpOptions(
                timeout=30000,
                retry_options=types.HttpRetryOptions(
                    attempts=3, initial_delay=2, max_delay=4, http_status_codes=[503]
                ),
            ),
        ) as client:
            return run_session(TextChat(client, settings.model), settings.api_key, provider=provider, memory=memory, restrict_displays=True, speaker=speaker)
    except ImportError:
        print("Thiếu thư viện. Hãy dùng Python trong .venv đã thiết lập cho Stella.")
        return 1
    except KeyboardInterrupt:
        print("\nĐã kết thúc phiên.")
        return 0
    except Exception as exc:
        print("Không mở được phiên. Loại lỗi:", type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
