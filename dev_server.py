"""
シンプルなヘルスチェック専用サーバー（開発用）

依存関係の問題でアプリ全体が起動しない場合に使用します。
"""
from fastapi import FastAPI
import uvicorn

app = FastAPI(title="ヘルスチェックサーバー（開発用）")


@app.get("/health")
async def health():
    """ヘルスチェックエンドポイント"""
    return {
        "status": "ok",
        "message": "開発用ヘルスチェックサーバーが動作しています",
    }


@app.get("/")
async def root():
    """ルートエンドポイント"""
    return {
        "message": "自治体向けRAGプラットフォーム（開発用）",
        "version": "0.1.0-dev",
        "docs": "http://localhost:8000/docs",
    }


if __name__ == "__main__":
    print("=" * 60)
    print("開発用ヘルスチェックサーバーを起動します")
    print("アクセス: http://localhost:8000")
    print("API ドキュメント: http://localhost:8000/docs")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)
