# 現場日報 MVP 設計

## 全体方針

- 現場の人に AI を意識させず、`録音して送るだけ` で日報のたたきを作る
- 画面は 1 ページ中心、状態としては `録音` `処理中` `結果確認` の 3 段階に絞る
- AI は 1 回で全部やらせず、`文字起こし` と `情報抽出` に分ける
- 保存は最小限にして、まずは `音声 -> 日報表示` を確実に動かす

## MVP 要件定義

### 必須

- iPhone Safari で開ける
- ホーム画面追加を前提にした PWA/Web クリップ対応
- 1 タップで録音開始 / 停止
- 録音データをアップロードできる
- 音声を文字起こしできる
- 日報項目を抽出して整形済みテキストを返せる
- 結果をその場で修正できる
- コピー / 共有ができる

### 後回し

- 案件一覧
- 管理画面
- 詳細な権限管理
- 複雑な検索
- 多段承認

## 画面遷移

### 1. 録音画面

- 役割: 開いた瞬間に録音できる
- 要素: 大きな録音ボタン、録音時間、送信ボタン、撮り直しボタン

### 2. 処理中画面

- 役割: 今なにをしているかだけ見せる
- 要素: `アップロード中` `文字起こし中` `日報整形中`

### 3. 結果画面

- 役割: 生成結果を確認して少し直す
- 要素: 日報テキスト、コピー、共有、文字起こし表示、抽出データ表示

## 画面モック

```text
[現場日報]
録音して送るだけ。日報のたたきをすぐ作ります。

[  大きい録音ボタン  ]
        00:00

[撮り直す] [送信して日報作成]

Safari の共有メニューからホーム画面に追加
```

```text
[処理中]
- 音声アップロード
- 文字起こし
- 日報整形
```

```text
[生成された日報]
--------------------------------
【現場日報】
現場名: A工区
作業日: 2026-03-23
...
--------------------------------

[コピー] [共有]

> 文字起こしを見る
> 抽出データを見る
```

## 推奨技術スタック

- フロント: HTML / CSS / Vanilla JavaScript
- バックエンド: FastAPI
- 音声認識: OpenAI 音声認識 API
- 項目抽出: OpenAI LLM
- 保存: ローカル JSON
- 配布: まずは単一サーバー

## PWA / Web クリップ実装ポイント

- `manifest.webmanifest` を用意する
- `display: standalone` にする
- `theme_color` と `background_color` を指定する
- `apple-touch-icon` を置く
- `service worker` でアプリシェルだけキャッシュする
- iPhone Safari は install prompt が弱いので、画面内に `ホーム画面に追加` の案内を出す

## 認証を軽くする案

### MVP では未実装

- まずはログインなしで使い勝手を優先

### 次点案

- 専用 URL
- 4 桁 PIN を端末ローカルに保存
- 端末固定トークン
- 現場単位の共有コード

## AI ワークフロー

1. 音声入力
2. 音声認識
3. 情報抽出
4. 日報フォーマット整形
5. 出力

### 分割理由

- どこで失敗したか追いやすい
- 文字起こしと抽出の改善を別々にできる
- 将来的に `写真解析` `資材集計` `作業分類` を足しやすい

## 最初に作るべき API

### `GET /api/health`

- 用途: 起動確認

### `POST /api/reports`

- 用途: 音声を送って日報を生成
- 形式: `multipart/form-data`
- 入力:
  - `audio`: 音声ファイル
- 出力:
  - `id`
  - `created_at`
  - `transcript`
  - `structured`
  - `formatted_report`

### `GET /api/reports/{id}`

- 用途: 生成済み日報の再取得

## データ構造

```json
{
  "id": "string",
  "created_at": "datetime",
  "audio_filename": "string",
  "transcript": "string",
  "structured": {
    "site_name": "string | null",
    "work_date": "string | null",
    "weather": "string | null",
    "members_count": "number | null",
    "start_time": "string | null",
    "end_time": "string | null",
    "work_summary": "string",
    "work_details": ["string"],
    "issues": ["string"],
    "safety_notes": ["string"],
    "next_actions": ["string"],
    "remarks": ["string"]
  },
  "formatted_report": "string"
}
```

## ディレクトリ構成

```text
app/
  main.py
  config.py
  schemas.py
  prompts.py
  services/
    storage.py
    workflow.py
  static/
    index.html
    styles.css
    app.js
    manifest.webmanifest
    sw.js
    icons/
      icon-192.png
      icon-512.png
      apple-touch-icon.png
      icon.svg
data/
  uploads/
  reports/
docs/
  mvp-design.md
requirements.txt
.env.example
README.md
```

## 最速プロトタイプ手順

1. 録音 UI を 1 ページで作る
2. `POST /api/reports` だけ先に作る
3. モック AI で UI と API を通す
4. 音声認識 API につなぐ
5. 項目抽出をつなぐ
6. PWA 設定を足す
7. iPhone Safari で実機確認する

## 将来的な拡張

- 写真添付から黒板や進捗の補足
- 現場名候補の自動補完
- 前日データとの比較
- Excel / LINE WORKS / Slack 連携
- 協力会社別のフォーマット切替
- 管理者向け承認フロー
- 音声以外のテキスト追記

## 現場に定着しやすい UX 上の注意点

- 開いてすぐ録音できることを優先する
- 入力項目を最初から増やさない
- AI 用語を出さない
- エラー文言は短く具体的にする
- 再録音を簡単にする
- 共有やコピーを結果画面の上部に置く
- オンライン前提であることを隠さない
- 初期状態では一覧や履歴を見せない
