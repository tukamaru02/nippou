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

## テスト用音声 fixture

毎回録音しなくても試せるように、固定のテスト音声を作れます。

音声 fixture を生成:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\generate_sample_audio.ps1
```

生成先:

- `fixtures/audio/sample_normal.wav`
- `fixtures/audio/sample_issue.wav`

アプリ画面の `サンプル音声で試す` ボタンは `app/static/samples/sample-normal.wav` を使います。

ローカル API に投げて確認:

```powershell
.\.venv\Scripts\python .\scripts\test_report_api.py
```

別の音声を使う場合:

```powershell
.\.venv\Scripts\python .\scripts\test_report_api.py --audio-path .\fixtures\audio\sample_issue.wav
```

結果は `fixtures/results/` に JSON で保存されます。

文字起こし部分を飛ばして、整形だけを固定テキストで試す場合:

```powershell
.\.venv\Scripts\python .\scripts\test_report_from_text.py
```

開発中はこのテキスト fixture 経路の方が安定します。

## 評価と fixture 運用

- 構想設計書: [docs/architecture.md](/C:/work/日報/docs/architecture.md)
- 評価観点: [docs/evaluation-checklist.md](/C:/work/日報/docs/evaluation-checklist.md)
- システム構成図: [docs/system-diagram.md](/C:/work/日報/docs/system-diagram.md)
- fixture 管理ルール: [fixtures/README.md](/C:/work/日報/fixtures/README.md)
- fixture 一覧: [fixtures/catalog.json](/C:/work/日報/fixtures/catalog.json)

自動判定:

```powershell
.\.venv\Scripts\python .\scripts\evaluate_fixtures.py
```

既定では `text fixture` を評価します。`audio fixture` も回す場合:

```powershell
.\.venv\Scripts\python .\scripts\evaluate_fixtures.py --mode all
```

特定 fixture だけ回す場合:

```powershell
.\.venv\Scripts\python .\scripts\evaluate_fixtures.py --fixture-id sample_normal
```

結果は `fixtures/results/evaluation-*.json` に保存され、失敗時は終了コード `1` になります。
現在の `audio fixture` は TTS ベースなので、認識品質の評価では fail が出ることがあります。

## Render で公開

`render.yaml` は無料デモ用です。`render-paid.yaml` は本番寄りの有料構成の控えです。

### 前提

- Render の Web Service を使う
- 録音機能のため HTTPS で公開する
- 無料デモでは永続化しない
- 無料デモでは OpenAI を使わず `ENABLE_MOCK_AI=true` で動かす

### 設定済みファイル

- `render.yaml`
- `render-paid.yaml`
- `.python-version`

### 無料デモのデプロイ手順

1. Render で `New +` -> `Blueprint`
2. GitHub リポジトリ `tukamaru02/nippou` を選択
3. `render.yaml` を読み込ませる
4. そのままデプロイする

### 無料デモ版の実行設定

- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health Check: `/api/health`
- `ENABLE_MOCK_AI=true`
- `DATA_DIR=/tmp/nippou-data`

### 無料デモ版の注意

- Render の free web service は 15 分 idle でスリープする
- 次のアクセス時に起動まで少し待つ
- ファイルは再起動、再デプロイ、スリープ復帰で消える
- 無料デモ版は UI とフロー確認用で、本番用途ではない

### 本番寄りに切り替える場合

- `render-paid.yaml` を参考に有料プランへ変更する
- Persistent Disk を付ける
- `ENABLE_MOCK_AI=false` にして `OPENAI_API_KEY` を設定する
