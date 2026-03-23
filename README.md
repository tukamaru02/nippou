# 現場日報 MVP

建設・土木などの現場向けに、音声から日報を自動生成する最小構成の Web アプリです。

## できること

- iPhone 向けの 1 タップ録音 UI
- 音声アップロード
- OpenAI 音声認識で文字起こし
- LLM で日報項目を抽出
- 整形済み日報を表示、コピー、共有
- PWA/Web クリップ向けの manifest / service worker

## 技術構成

- Backend: FastAPI
- Frontend: HTML / CSS / Vanilla JavaScript
- AI:
  - 音声認識: `gpt-4o-mini-transcribe`
  - 項目抽出: `gpt-4o-mini`
- 保存: ローカル JSON

## ローカル起動

`uv` を使う場合:

```bash
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

起動後は [http://127.0.0.1:8000](http://127.0.0.1:8000) を開きます。
