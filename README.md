# 自治体向けオンプレRAGプラットフォーム

庁内閉域環境で動作する、セキュアな文書検索・質問応答システムの共通基盤です。

## 特徴

- **閉域運用**: インターネット接続不要、庁内ネットワークで完結
- **厳格な権限管理**: ロールベースのアクセス制御（mayor/director_general/staff/admin/auditor）
- **ペルソナAI**: 市長AI・局長AIで役割に応じた最適な回答形式
- **トリアージ**: 外部問い合わせを自動振り分け（部署候補・優先度・一次回答案）
- **議事録自動化**: 録音→文字起こし→要約→議事録生成（PIIマスキング・原音声不保存）
- **データ分類対応**: public/internal/confidential/pii の4段階
- **監査対応**: 全操作ログ記録（個人情報は記録しない設計）
- **根拠提示**: 回答に必ず出典（citation）を付与
- **学習禁止**: LLMへのデータ学習を防ぐ運用ポリシー
- **差し替え可能**: OpenAI互換APIで、オンプレLLM/クラウドLLMを切替可能

## 前提条件

- Docker / Docker Compose
- Python 3.11+
- Make（推奨）

## クイックスタート

### 1. 環境変数の設定

```bash
cp .env.example .env
# .envを編集してLLM/Embeddingエンドポイントを設定
```

### 2. 起動

```bash
make run
```

サービスが起動します：
- API: http://localhost:8000
- PostgreSQL (pgvector): localhost:5432

### 3. サンプルデータの投入

```bash
make ingest-samples
```

### 4. 動作確認

```bash
# ヘルスチェック
curl http://localhost:8000/health

# 質問（要認証トークン）- 一般AI
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "休暇制度について教えてください", "persona": "general"}'

# 市長AI - 意思決定支援
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer MAYOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "デジタル化推進について判断材料を提示してください", "persona": "mayor"}'

# 局長AI - 実行計画立案
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer DG_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "子育て支援施策の実行計画を提案してください", "persona": "director_general"}'

# トリアージ - 外部問い合わせ自動振り分け（認証不要）
curl -X POST http://localhost:8000/triage \
  -H "Content-Type: application/json" \
  -d '{"inquiry_text": "住民票の写しを取りたいのですが、必要な書類を教えてください。"}'

# 要約・議事録生成 - 文字起こしから
curl -X POST http://localhost:8000/summarize/transcript \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{
  "transcript": "議長: それでは会議を開始します。\n田中課長: 新システムの導入について報告します。\n山田部長: 承認します。",
  "save_original": false
}
EOF
```

## 開発

### テスト実行

```bash
make test
```

### コード品質チェック

```bash
make lint
```

### ログ確認

```bash
make logs
```

## アーキテクチャ

```
┌─────────────┐
│  ユーザー   │
└──────┬──────┘
       │ HTTPS
       ▼
┌─────────────────────────────┐
│   FastAPI (apps/api)        │
│   - JWT認証                 │
│   - ロールベース認可        │
│   - 監査ログ                │
└──────┬──────────────────────┘
       │
       ▼
┌─────────────────────────────┐
│  RAG Core (libs/rag_core)   │
│   - Chunking                │
│   - Retrieval               │
│   - Citation                │
│   - Guardrails              │
│   - Access Control          │
└──────┬──────────────────────┘
       │
       ├─────────────┬──────────────┐
       ▼             ▼              ▼
┌──────────┐  ┌──────────┐  ┌──────────┐
│PostgreSQL│  │OpenAI互換│  │OpenAI互換│
│+pgvector │  │Embedding │  │   LLM    │
└──────────┘  └──────────┘  └──────────┘
```

## ディレクトリ構成

- `apps/api`: FastAPIアプリケーション
- `libs/rag_core`: RAG共通ロジック
- [docs/PERSONA_GUIDE.md](docs/PERSONA_GUIDE.md) - 市長AI・局長AI利用ガイド
- `infra/docker`: Docker設定
- `docs/`: 運用・セキュリティドキュメント
- `samples/`: サンプル文書
- `tests/`: テストコード

## セキュリティ

詳細は以下を参照：
- [docs/SECURITY.md](docs/SECURITY.md) - セキュリティ方針
- [docs/SECURITY_TODO.md](docs/SECURITY_TODO.md) - 未実装項目
- [docs/DATA_HANDLING.md](docs/DATA_HANDLING.md) - データ取扱い規程
- [docs/GOVERNANCE.md](docs/GOVERNANCE.md) - ガバナンス指針
- [docs/PERSONA_GUIDE.md](docs/PERSONA_GUIDE.md) - 市長AI・局長AI利用ガイド
- [docs/TRIAGE_GUIDE.md](docs/TRIAGE_GUIDE.md) - トリアージ利用ガイド
- [docs/AUDIO_HANDLING.md](docs/AUDIO_HANDLING.md) - 音声・録音データ取り扱い指針

## ライセンス

内部利用限定（自治体専用）

## サポート

庁内IT部門まで連絡してください。
