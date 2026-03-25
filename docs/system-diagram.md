# システム構成図

## 1. 全体構成

```mermaid
flowchart TD
    U["現場ユーザー<br/>iPhone Safari / PWA"] --> FE["フロントエンド<br/>HTML / CSS / JavaScript"]

    subgraph Front["クライアント"]
        FE --> REC["録音<br/>MediaRecorder"]
        FE --> SAMPLE["サンプル音声<br/>sample-normal.wav"]
        FE --> VIEW["結果表示<br/>日報 / 文字起こし / 抽出JSON"]
    end

    REC --> API["FastAPI"]
    SAMPLE --> API

    subgraph Server["バックエンド"]
        API --> HEALTH["GET /api/health"]
        API --> AUDIO["POST /api/reports"]
        API --> TEXT["POST /api/reports/from-text"]

        AUDIO --> SAVE_AUDIO["音声保存<br/>data/uploads"]
        AUDIO --> STT["音声認識<br/>gpt-4o-mini-transcribe"]
        STT --> EXTRACT["項目抽出<br/>gpt-4o-mini"]
        TEXT --> EXTRACT
        EXTRACT --> FORMAT["日報整形"]
        FORMAT --> SAVE_REPORT["JSON保存<br/>data/reports"]
    end

    FORMAT --> VIEW
    VIEW --> U
```

## 2. 日報生成フロー

```mermaid
sequenceDiagram
    participant User as 現場ユーザー
    participant Front as フロント
    participant API as FastAPI
    participant Storage as ローカル保存
    participant STT as 音声認識
    participant LLM as 項目抽出

    User->>Front: 録音開始 / 停止
    Front->>API: POST /api/reports (audio)
    API->>Storage: 音声ファイル保存
    API->>STT: 文字起こし
    STT-->>API: transcript
    API->>LLM: 日報項目抽出
    LLM-->>API: structured JSON
    API->>API: formatted_report を生成
    API->>Storage: report JSON 保存
    API-->>Front: report response
    Front-->>User: 結果表示 / コピー / 共有
```

## 3. 開発用評価フロー

```mermaid
flowchart LR
    CAT["fixtures/catalog.json"] --> EVAL["evaluate_fixtures.py"]
    TXT["fixtures/texts/*.txt"] --> EVAL
    AUD["fixtures/audio/*.wav"] --> EVAL

    EVAL -->|text mode| API1["POST /api/reports/from-text"]
    EVAL -->|audio mode| API2["POST /api/reports"]

    API1 --> REPORT["ReportRecord"]
    API2 --> REPORT

    REPORT --> CHECK["自動判定<br/>keyword / field / category / forbidden"]
    CHECK --> OUT["fixtures/results/evaluation-*.json"]
    CHECK --> CONSOLE["PASS / FAIL 出力"]
```

## 4. データの流れ

```mermaid
flowchart TD
    A["audio blob"] --> B["transcript"]
    B --> C["structured fields"]
    C --> D["formatted report"]

    B --> E["workflow.transcript"]
    C --> F["workflow.extracted_fields"]
    D --> G["formatted_report"]

    E --> H["ReportRecord JSON"]
    F --> H
    G --> H
```
