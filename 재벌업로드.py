import pickle
import re
from pathlib import Path
from typing import Optional

from flask import Flask, flash, redirect, render_template_string, request, url_for
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
CLIENT_SECRET_FILE = BASE_DIR / "300client_id.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
CHANNELS = [
    "재벌코인",
    "도지코인",
    "EW경제속보",
    "코인돌쇠",
    "알짜배기",
    "경제야시장",
]

app = Flask(__name__)
app.secret_key = "upload-web-secret"


HTML_TEMPLATE = """
<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>유튜브 자동 업로드</title>
  <style>
    :root {
      --bg: #f3ede2;
      --panel: rgba(255, 251, 246, 0.92);
      --line: #d9ccb9;
      --text: #2d241a;
      --muted: #6f5d4b;
      --accent: #b6582f;
      --accent-dark: #7e371a;
      --success: #e2f5dd;
      --error: #ffe5de;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 24px 14px 48px;
      font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top left, rgba(182, 88, 47, 0.18), transparent 28%),
        radial-gradient(circle at bottom right, rgba(126, 55, 26, 0.14), transparent 24%),
        linear-gradient(135deg, #f6f0e7, #efe4d4);
      min-height: 100vh;
    }
    .shell {
      max-width: 1240px;
      margin: 0 auto;
      display: grid;
      gap: 18px;
    }
    .hero, .panel {
      background: var(--panel);
      border: 1px solid rgba(217, 204, 185, 0.95);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(74, 43, 23, 0.08);
      backdrop-filter: blur(6px);
    }
    .hero {
      padding: 28px;
    }
    .eyebrow {
      display: inline-block;
      padding: 6px 12px;
      border-radius: 999px;
      background: rgba(182, 88, 47, 0.12);
      color: var(--accent-dark);
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.04em;
    }
    h1 {
      margin: 14px 0 10px;
      font-size: clamp(28px, 3.6vw, 44px);
      line-height: 1.08;
    }
    .sub {
      margin: 0;
      color: var(--muted);
      font-size: 16px;
      line-height: 1.65;
    }
    .known {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
    }
    .tag {
      border-radius: 999px;
      padding: 6px 10px;
      background: rgba(45, 36, 26, 0.06);
      font-size: 13px;
    }
    .messages {
      display: grid;
      gap: 10px;
    }
    .message {
      border-radius: 16px;
      padding: 14px 16px;
      border: 1px solid var(--line);
      font-size: 14px;
      line-height: 1.5;
    }
    .message.success { background: var(--success); }
    .message.error { background: var(--error); }
    .panel {
      padding: 24px;
    }
    .toolbar {
      display: grid;
      grid-template-columns: 220px 1fr;
      gap: 14px;
      margin-bottom: 18px;
      align-items: end;
    }
    .field {
      display: grid;
      gap: 8px;
    }
    label {
      font-weight: 700;
      font-size: 14px;
    }
    input, select, textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 14px;
      background: #fffdf9;
      padding: 12px 14px;
      color: var(--text);
      font-size: 14px;
    }
    textarea {
      min-height: 130px;
      resize: vertical;
    }
    .hint {
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }
    .channel-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }
    .channel-card {
      border: 1px solid var(--line);
      border-radius: 20px;
      background: rgba(255, 255, 255, 0.72);
      padding: 18px;
      display: grid;
      gap: 14px;
    }
    .channel-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }
    .channel-head h2 {
      margin: 0;
      font-size: 20px;
    }
    .badge {
      border-radius: 999px;
      padding: 6px 10px;
      background: rgba(182, 88, 47, 0.1);
      color: var(--accent-dark);
      font-size: 12px;
      font-weight: 700;
    }
    .card-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }
    .card-grid .full {
      grid-column: 1 / -1;
    }
    .actions {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      margin-top: 18px;
      flex-wrap: wrap;
    }
    button {
      border: 0;
      border-radius: 999px;
      padding: 14px 24px;
      background: linear-gradient(135deg, var(--accent), var(--accent-dark));
      color: white;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 14px 30px rgba(126, 55, 26, 0.22);
    }
    .dropzone {
      position: relative;
      border: 1px dashed #c89d87;
      border-radius: 16px;
      background:
        linear-gradient(180deg, rgba(255, 255, 255, 0.92), rgba(247, 239, 228, 0.9));
      min-height: 132px;
      overflow: hidden;
      transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }
    .dropzone.is-dragover {
      border-color: var(--accent);
      box-shadow: 0 12px 26px rgba(182, 88, 47, 0.14);
      transform: translateY(-1px);
    }
    .dropzone input[type="file"] {
      position: absolute;
      inset: 0;
      opacity: 0;
      cursor: pointer;
      z-index: 2;
    }
    .dropzone-body {
      position: relative;
      z-index: 1;
      min-height: 132px;
      display: grid;
      place-items: center;
      padding: 16px;
      text-align: center;
      color: var(--muted);
      line-height: 1.55;
    }
    .dropzone-title {
      display: block;
      color: var(--text);
      font-weight: 700;
      margin-bottom: 6px;
    }
    .dropzone-file {
      display: block;
      margin-top: 8px;
      color: var(--accent-dark);
      font-weight: 700;
      word-break: break-all;
    }
    @media (max-width: 980px) {
      .channel-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 720px) {
      .hero, .panel { padding: 20px; }
      .toolbar, .card-grid { grid-template-columns: 1fr; }
      .actions { align-items: stretch; }
      button { width: 100%; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <section class="hero">
      <span class="eyebrow">LOCAL WEB UPLOADER</span>
      <h1>유튜브 자동 업로드</h1>
      <p class="sub">
        채널 6개를 한 화면에서 관리합니다. 각 채널마다 제목, 설명, 영상, 썸네일을 따로 넣고
        한 번에 업로드하면 채널명에 맞춰 파일명이 자동 정리된 뒤 순서대로 YouTube 업로드가 실행됩니다.
      </p>
      <div class="known">
        {% for channel in channels %}
          <span class="tag">{{ channel }}</span>
        {% endfor %}
      </div>
    </section>

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        <section class="messages">
          {% for category, message in messages %}
            <div class="message {{ category }}">{{ message }}</div>
          {% endfor %}
        </section>
      {% endif %}
    {% endwith %}

    <section class="panel">
      <form method="post" action="{{ url_for('upload') }}" enctype="multipart/form-data">
        <div class="toolbar">
          <div class="field">
            <label for="content_type">업로드 종류</label>
            <select id="content_type" name="content_type">
              <option value="long">롱폼</option>
              <option value="short">쇼츠</option>
            </select>
          </div>
          <div class="hint">
            각 채널 카드에서 필요한 항목만 채우면 됩니다. 영상 파일이 들어간 카드만 업로드 대상으로 처리됩니다.
            썸네일은 선택 사항이고, `300client_id.json`과 채널별 `*_token.pickle` 파일은 프로그램 폴더에 직접 넣어두는 방식입니다.
          </div>
        </div>

        <div class="channel-grid">
          {% for channel in channels %}
            <section class="channel-card">
              <div class="channel-head">
                <h2>{{ channel }}</h2>
                <span class="badge">채널 {{ loop.index }}</span>
              </div>

              <div class="card-grid">
                <div class="field full">
                  <label for="title_{{ loop.index0 }}">제목</label>
                  <input id="title_{{ loop.index0 }}" name="title_{{ loop.index0 }}" placeholder="{{ channel }} 제목 입력">
                </div>

                <div class="field full">
                  <label for="description_{{ loop.index0 }}">설명</label>
                  <textarea id="description_{{ loop.index0 }}" name="description_{{ loop.index0 }}" placeholder="{{ channel }} 설명 입력"></textarea>
                </div>

                <div class="field">
                  <label for="video_file_{{ loop.index0 }}">영상 파일</label>
                  <div class="dropzone" data-dropzone>
                    <input id="video_file_{{ loop.index0 }}" name="video_file_{{ loop.index0 }}" type="file" accept="video/*" data-file-input>
                    <div class="dropzone-body">
                      <div>
                        <span class="dropzone-title">영상 파일 드래그 또는 클릭</span>
                        <span>여기에 영상을 끌어놓거나 눌러서 선택하세요.</span>
                        <span class="dropzone-file" data-file-name>선택된 파일 없음</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="field">
                  <label for="thumbnail_file_{{ loop.index0 }}">썸네일 파일</label>
                  <div class="dropzone" data-dropzone>
                    <input id="thumbnail_file_{{ loop.index0 }}" name="thumbnail_file_{{ loop.index0 }}" type="file" accept="image/*" data-file-input>
                    <div class="dropzone-body">
                      <div>
                        <span class="dropzone-title">썸네일 파일 드래그 또는 클릭</span>
                        <span>여기에 썸네일을 끌어놓거나 눌러서 선택하세요.</span>
                        <span class="dropzone-file" data-file-name>선택된 파일 없음</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </section>
          {% endfor %}
        </div>

        <div class="actions">
          <div class="hint">영상이 선택된 채널만 업로드합니다. 파일명은 예: 재벌코인_long_video.mp4 형태로 자동 저장됩니다.</div>
          <button type="submit">전체 업로드 시작</button>
        </div>
      </form>
    </section>
  </div>
  <script>
    const dropzones = document.querySelectorAll("[data-dropzone]");

    function updateFileName(input) {
      const container = input.closest("[data-dropzone]");
      const label = container.querySelector("[data-file-name]");
      const fileName = input.files && input.files.length ? input.files[0].name : "선택된 파일 없음";
      label.textContent = fileName;
    }

    dropzones.forEach((dropzone) => {
      const input = dropzone.querySelector("[data-file-input]");

      ["dragenter", "dragover"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
          event.preventDefault();
          event.stopPropagation();
          dropzone.classList.add("is-dragover");
        });
      });

      ["dragleave", "dragend", "drop"].forEach((eventName) => {
        dropzone.addEventListener(eventName, (event) => {
          event.preventDefault();
          event.stopPropagation();
          dropzone.classList.remove("is-dragover");
        });
      });

      dropzone.addEventListener("drop", (event) => {
        const files = event.dataTransfer.files;
        if (!files || !files.length) {
          return;
        }

        input.files = files;
        updateFileName(input);
      });

      input.addEventListener("change", () => updateFileName(input));
    });
  </script>
</body>
</html>
"""


def ensure_upload_dir() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def normalize_channel_name(channel_name: str) -> str:
    cleaned = " ".join(channel_name.split()).strip()
    if not cleaned:
        raise ValueError("채널명이 비어 있습니다.")
    return cleaned


def build_safe_stem(channel_name: str, content_type: str, asset_kind: str) -> str:
    type_label = "long" if content_type == "long" else "short"
    raw_name = f"{channel_name}_{type_label}_{asset_kind}"
    safe_name = re.sub(r'[<>:"/\\\\|?*]', "", raw_name)
    safe_name = re.sub(r"\s+", "_", safe_name).strip(" .")
    return safe_name or f"upload_{type_label}_{asset_kind}"


def save_uploaded_file(file_storage, channel_name: str, content_type: str, asset_kind: str, allowed_extensions: set[str]) -> Path:
    original_name = file_storage.filename or ""
    extension = Path(original_name).suffix.lower()
    if extension not in allowed_extensions:
        raise ValueError(f"{asset_kind} 파일 형식이 올바르지 않습니다: {extension or '확장자 없음'}")

    ensure_upload_dir()
    destination = UPLOAD_DIR / f"{build_safe_stem(channel_name, content_type, asset_kind)}{extension}"
    file_storage.save(destination)
    return destination


def get_authenticated_service(channel_name: str):
    token_file = BASE_DIR / f"{channel_name}_token.pickle"
    credentials = None

    if token_file.exists():
        with token_file.open("rb") as token:
            credentials = pickle.load(token)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            if not CLIENT_SECRET_FILE.exists():
                raise FileNotFoundError("300client_id.json 파일을 찾을 수 없습니다.")

            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), SCOPES)
            credentials = flow.run_local_server(port=0)

        with token_file.open("wb") as token:
            pickle.dump(credentials, token)

    return build("youtube", "v3", credentials=credentials)


def upload_video(youtube, video_path: Path, title: str, description: str, thumbnail_path: Optional[Path] = None) -> str:
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": "public",
        },
    }

    media_file = MediaFileUpload(str(video_path), resumable=True)
    request_call = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media_file,
    )

    response = None
    while response is None:
        _, response = request_call.next_chunk()

    video_id = response["id"]

    if thumbnail_path:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(str(thumbnail_path)),
        ).execute()

    return f"https://youtu.be/{video_id}"


@app.get("/")
def index():
    return render_template_string(HTML_TEMPLATE, channels=CHANNELS)


@app.post("/upload")
def upload():
    try:
        content_type = request.form.get("content_type", "long")
        if content_type not in {"long", "short"}:
            raise ValueError("업로드 종류가 올바르지 않습니다.")

        upload_jobs = []
        for index, channel_name in enumerate(CHANNELS):
            video_file = request.files.get(f"video_file_{index}")
            if not video_file or not video_file.filename:
                continue

            title = request.form.get(f"title_{index}", "").strip()
            description = request.form.get(f"description_{index}", "").strip()
            thumbnail_file = request.files.get(f"thumbnail_file_{index}")

            if not title:
                raise ValueError(f"{channel_name} 제목을 입력해주세요.")
            if not description:
                raise ValueError(f"{channel_name} 설명을 입력해주세요.")

            upload_jobs.append(
                {
                    "channel_name": normalize_channel_name(channel_name),
                    "title": title,
                    "description": description,
                    "video_file": video_file,
                    "thumbnail_file": thumbnail_file,
                }
            )

        if not upload_jobs:
            raise ValueError("업로드할 채널에 영상 파일을 하나 이상 넣어주세요.")

        success_messages = []
        failure_messages = []

        for job in upload_jobs:
            channel_name = job["channel_name"]
            try:
                saved_video = save_uploaded_file(
                    job["video_file"],
                    channel_name=channel_name,
                    content_type=content_type,
                    asset_kind="video",
                    allowed_extensions=ALLOWED_VIDEO_EXTENSIONS,
                )

                saved_thumbnail = None
                thumbnail_file = job["thumbnail_file"]
                if thumbnail_file and thumbnail_file.filename:
                    saved_thumbnail = save_uploaded_file(
                        thumbnail_file,
                        channel_name=channel_name,
                        content_type=content_type,
                        asset_kind="thumbnail",
                        allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
                    )

                youtube = get_authenticated_service(channel_name)
                video_url = upload_video(
                    youtube,
                    video_path=saved_video,
                    title=job["title"],
                    description=job["description"],
                    thumbnail_path=saved_thumbnail,
                )
                success_messages.append(f"{channel_name}: {video_url}")
            except Exception as channel_exc:
                failure_messages.append(f"{channel_name}: {channel_exc}")

        if success_messages:
            flash("업로드 완료 | " + " / ".join(success_messages), "success")
        if failure_messages:
            flash("일부 업로드 실패 | " + " / ".join(failure_messages), "error")
    except Exception as exc:
        flash(f"업로드 실패: {exc}", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    ensure_upload_dir()
    app.run(host="127.0.0.1", port=5000, debug=True)
