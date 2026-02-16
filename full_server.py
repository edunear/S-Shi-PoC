"""
完全版サーバー（モックデータ使用）

PostgreSQLなしで全機能を試せる開発用サーバー。
実際のデータベースの代わりにインメモリストレージを使用します。
"""
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Any
import uvicorn
from datetime import datetime
import random
import os
import csv
import io

# モックデータのインポート
from mock_data import (
    mock_vector_store,
    seed_sample_data,
    get_mock_llm_response,
    DOCUMENTS,
    USERS,
    QUERY_LOGS,
    TRIAGE_LOGS,
    POC_LOGS,
    DEPARTMENTS,
    log_query,
    log_triage,
    log_poc,
)

app = FastAPI(
    title="自治体向けRAGプラットフォーム（完全版・モック）",
    description="PostgreSQL不要のデモ版。全機能が動作します。",
    version="0.1.0-mock",
)

# 静的ファイルの提供
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# === モデル定義 ===
class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    role: str
    name: str
    message: str

class QueryRequest(BaseModel):
    query: str
    persona: Optional[str] = "general"
    top_k: Optional[int] = 5
    classification_filter: Optional[List[str]] = None
    user_id: Optional[str] = "anonymous"


class Citation(BaseModel):
    doc_id: str
    title: str
    snippet: str
    similarity: float


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence: float
    query_id: str
    persona_used: str


class IngestRequest(BaseModel):
    doc_id: str
    title: str
    content: str
    classification: str = "internal"
    tenant_id: Optional[str] = "default"


class TriageRequest(BaseModel):
    inquiry_text: str
    user_id: Optional[str] = "anonymous"


class DepartmentSuggestion(BaseModel):
    name: str
    confidence: str
    reason: str


class TriageResponse(BaseModel):
    suggested_departments: List[DepartmentSuggestion]
    priority: str
    initial_response: str


class PoCCitation(BaseModel):
    doc_id: str
    title: str
    snippet: str
    similarity: float


class PoCQueryRequest(BaseModel):
    question: str
    tenant_id: str
    audience: str = "public"
    top_k: Optional[int] = 5
    user_id: Optional[str] = "anonymous"


class PoCQueryResponse(BaseModel):
    answer: str
    confidence: str
    citations: List[PoCCitation]
    checklist: List[str]
    warnings: List[str]
    audience: str
    tenant_id: str


# === 起動時処理 ===
@app.on_event("startup")
async def startup():
    """サンプルデータを投入"""
    print("=" * 60)
    print("完全版サーバー（モック）を起動します")
    print("=" * 60)
    seed_sample_data()
    print("[OK] 起動完了")


# === エンドポイント ===
@app.get("/")
async def root():
    """Webインターフェース"""
    static_index = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(static_index):
        return FileResponse(static_index)
    
    # HTMLファイルがない場合はAPI情報を返す
    return {
        "message": "自治体向けRAGプラットフォーム（完全版・モック）",
        "version": "0.1.0-mock",
        "status": "running",
        "note": "PostgreSQL不要。全機能が動作します。",
        "endpoints": {
            "docs": "/docs - API仕様書",
            "health": "/health - ヘルスチェック",
            "query": "/query - 質問応答",
            "ingest": "/ingest/document - 文書投入",
            "triage": "/triage - 問い合わせ振り分け",
            "poc": "/poc/query - PoC専門AI",
            "documents": "/documents - 文書一覧",
        },
        "sample_queries": [
            "休暇制度について教えてください",
            "住民票の取得方法を教えてください",
            "デジタル化の予算はいくらですか",
        ],
    }


@app.get("/health")
async def health():
    """ヘルスチェック"""
    return {
        "status": "healthy",
        "version": "0.1.0-mock",
        "database": "in-memory (mock)",
        "documents": len(DOCUMENTS),
        "chunks": len(mock_vector_store.chunks),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/documents")
async def list_documents():
    """文書一覧を取得"""
    return {
        "total": len(DOCUMENTS),
        "documents": [
            {
                "doc_id": doc["doc_id"],
                "title": doc["title"],
                "classification": doc["classification"],
                "tenant_id": doc.get("tenant_id", "default"),
            }
            for doc in DOCUMENTS
        ],
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """質問応答エンドポイント"""
    query_id = f"query_{datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}"

    # 関連文書を検索
    fake_embedding = [0.1] * 1536
    chunks = mock_vector_store.search(
        query_embedding=fake_embedding,
        top_k=request.top_k,
        tenant_id="default",
    )

    if not chunks:
        return QueryResponse(
            answer="申し訳ございません。関連する文書が見つかりませんでした。",
            citations=[],
            confidence=0.0,
            query_id=query_id,
            persona_used=request.persona,
        )

    # コンテキスト作成
    context = "\n\n".join([c["text"] for c in chunks[:3]])

    # 回答生成（モック）
    answer = get_mock_llm_response(request.query, context, request.persona)

    # Citation作成
    citations = [
        Citation(
            doc_id=chunk["metadata"]["doc_id"],
            title=chunk["metadata"]["title"],
            snippet=chunk["text"][:100] + "...",
            similarity=chunk["similarity"],
        )
        for chunk in chunks[:3]
    ]

    # ログ記録
    log_query(
        user_id=request.user_id,
        question=request.query,
        persona=request.persona,
        answer=answer,
        citations=[{"doc_id": c.doc_id, "title": c.title} for c in citations],
    )

    return QueryResponse(
        answer=answer,
        citations=citations,
        confidence=0.85,
        query_id=query_id,
        persona_used=request.persona,
    )


@app.post("/ingest/document")
async def ingest_document(request: IngestRequest):
    """文書投入エンドポイント"""
    global DOCUMENTS

    # 文書を保存
    DOCUMENTS.append({
        "doc_id": request.doc_id,
        "title": request.title,
        "content": request.content,
        "classification": request.classification,
        "tenant_id": request.tenant_id,
        "created_at": datetime.now().isoformat(),
    })

    # チャンク化して保存
    sentences = request.content.split("。")
    chunk_count = 0
    for i, sentence in enumerate(sentences):
        if sentence.strip():
            fake_embedding = [0.1] * 1536
            mock_vector_store.insert(
                doc_id=request.doc_id,
                text=sentence + "。",
                embedding=fake_embedding,
                metadata={
                    "doc_id": request.doc_id,
                    "title": request.title,
                    "classification": request.classification,
                    "chunk_index": i,
                },
                tenant_id=request.tenant_id,
            )
            chunk_count += 1

    return {
        "status": "success",
        "doc_id": request.doc_id,
        "chunks_created": chunk_count,
        "message": f"文書「{request.title}」を投入しました",
    }


@app.post("/triage", response_model=TriageResponse)
async def triage(request: TriageRequest):
    """問い合わせ自動振り分け"""
    inquiry = request.inquiry_text.lower()

    # 簡易的なキーワードマッチング
    departments = []
    if "住民票" in inquiry or "戸籍" in inquiry or "証明" in inquiry:
        departments.append(DepartmentSuggestion(
            name="市民課",
            confidence="high",
            reason="住民票・戸籍関連の問い合わせ",
        ))
    if "税" in inquiry or "納付" in inquiry:
        departments.append(DepartmentSuggestion(
            name="税務課",
            confidence="high",
            reason="税金関連の問い合わせ",
        ))
    if "福祉" in inquiry or "介護" in inquiry or "生活保護" in inquiry:
        departments.append(DepartmentSuggestion(
            name="福祉課",
            confidence="high",
            reason="福祉・介護関連の問い合わせ",
        ))
    if "道路" in inquiry or "工事" in inquiry:
        departments.append(DepartmentSuggestion(
            name="道路課",
            confidence="medium",
            reason="道路・インフラ関連",
        ))

    if not departments:
        departments.append(DepartmentSuggestion(
            name="総合案内",
            confidence="low",
            reason="担当部署が不明",
        ))

    priority = "high" if any(word in inquiry for word in ["緊急", "至急", "すぐ"]) else "normal"

    # ログ記録
    log_triage(
        user_id=request.user_id,
        inquiry=request.inquiry_text,
        category="general",
        urgency=priority,
        departments=[d.name for d in departments],
    )

    return TriageResponse(
        suggested_departments=departments,
        priority=priority,
        initial_response=f"お問い合わせありがとうございます。{departments[0].name}が対応いたします。",
    )


@app.post("/poc/query", response_model=PoCQueryResponse)
async def poc_query(request: PoCQueryRequest):
    """PoC専門AIエンドポイント"""
    fake_embedding = [0.1] * 1536
    chunks = mock_vector_store.search(
        query_embedding=fake_embedding,
        top_k=request.top_k,
        tenant_id=request.tenant_id,
    )

    if not chunks:
        return PoCQueryResponse(
            answer="申し訳ございませんが、該当する情報が見つかりませんでした。担当部署までお問い合わせください。",
            confidence="unknown",
            citations=[],
            checklist=[],
            warnings=["文書が見つかりませんでした"],
            audience=request.audience,
            tenant_id=request.tenant_id,
        )

    context = "\n".join([c["text"] for c in chunks[:3]])
    answer = get_mock_llm_response(request.question, context)

    # チェックリスト生成（簡易版）
    checklist = []
    if "申請" in request.question:
        checklist = ["申請書の記入", "必要書類の準備", "窓口での提出"]

    citations = [
        PoCCitation(
            doc_id=c["metadata"]["doc_id"],
            title=c["metadata"]["title"],
            snippet=c["text"][:80],
            similarity=c["similarity"],
        )
        for c in chunks[:3]
    ]

    # 確度判定
    avg_similarity = sum(c["similarity"] for c in chunks[:3]) / len(chunks[:3])
    if avg_similarity >= 0.85:
        confidence = "high"
    elif avg_similarity >= 0.75:
        confidence = "medium"
    elif avg_similarity >= 0.65:
        confidence = "low"
    else:
        confidence = "unknown"

    # ログ記録
    log_poc(
        user_id=request.user_id,
        tenant_id=request.tenant_id,
        question=request.question,
        answer=answer,
        citations=[{"doc_id": c.doc_id, "title": c.title} for c in citations],
    )

    return PoCQueryResponse(
        answer=answer,
        confidence=confidence,
        citations=citations,
        checklist=checklist,
        warnings=[],
        audience=request.audience,
        tenant_id=request.tenant_id,
    )


# === 管理者用エンドポイント ===
@app.post("/admin/login", response_model=LoginResponse)
async def admin_login(request: LoginRequest):
    """ログイン認証"""
    user = USERS.get(request.username)
    if not user or user["password"] != request.password:
        return LoginResponse(
            success=False,
            role="",
            name="",
            message="ユーザー名またはパスワードが間違っています",
        )
    
    return LoginResponse(
        success=True,
        role=user["role"],
        name=user["name"],
        message="ログインに成功しました",
    )


@app.get("/admin/logs/query")
async def get_query_logs(limit: int = 50):
    """質問応答ログを取得（管理者用）"""
    return {
        "total": len(QUERY_LOGS),
        "logs": sorted(QUERY_LOGS, key=lambda x: x["timestamp"], reverse=True)[:limit],
    }


@app.get("/admin/logs/triage")
async def get_triage_logs(limit: int = 50):
    """トリアージログを取得（管理者用）"""
    return {
        "total": len(TRIAGE_LOGS),
        "logs": sorted(TRIAGE_LOGS, key=lambda x: x["timestamp"], reverse=True)[:limit],
    }


@app.get("/admin/logs/poc")
async def get_poc_logs(limit: int = 50):
    """PoC専門AIログを取得（管理者用）"""
    return {
        "total": len(POC_LOGS),
        "logs": sorted(POC_LOGS, key=lambda x: x["timestamp"], reverse=True)[:limit],
    }


@app.get("/admin/departments")
async def get_departments():
    """部門情報を取得"""
    return {"departments": DEPARTMENTS}


@app.post("/admin/departments")
async def add_department(department: dict):
    """部門を追加"""
    DEPARTMENTS.append(department)
    return {"status": "success", "department": department}


@app.put("/admin/departments/{dept_id}")
async def update_department(dept_id: str, department: dict):
    """部門を更新"""
    for i, dept in enumerate(DEPARTMENTS):
        if dept["id"] == dept_id:
            DEPARTMENTS[i] = department
            return {"status": "success", "department": department}
    raise HTTPException(status_code=404, detail="部門が見つかりません")


@app.delete("/admin/departments/{dept_id}")
async def delete_department(dept_id: str):
    """部門を削除"""
    for i, dept in enumerate(DEPARTMENTS):
        if dept["id"] == dept_id:
            deleted = DEPARTMENTS.pop(i)
            return {"status": "success", "deleted": deleted}
    raise HTTPException(status_code=404, detail="部門が見つかりません")


@app.post("/admin/departments/upload-csv")
async def upload_departments_csv(file: UploadFile = File(...)):
    """CSVファイルから部門を一括登録"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="CSVファイルのみアップロード可能です")
    
    try:
        # CSVファイルを読み込み
        contents = await file.read()
        decoded = contents.decode('utf-8-sig')  # BOM付きUTF-8対応
        csv_reader = csv.DictReader(io.StringIO(decoded))
        
        added_count = 0
        updated_count = 0
        errors = []
        
        for row_num, row in enumerate(csv_reader, start=2):  # 2行目から（ヘッダーが1行目）
            try:
                # 必須フィールドのチェック
                if not row.get('部門ID') or not row.get('部門名'):
                    errors.append(f"行{row_num}: 部門IDと部門名は必須です")
                    continue
                
                dept = {
                    "id": row['部門ID'].strip(),
                    "name": row['部門名'].strip(),
                    "role": row.get('部門の役割', '').strip(),
                    "counter": row.get('窓口名', '').strip(),
                }
                
                # 既存部門のチェック
                existing_index = None
                for i, existing_dept in enumerate(DEPARTMENTS):
                    if existing_dept["id"] == dept["id"]:
                        existing_index = i
                        break
                
                if existing_index is not None:
                    # 更新
                    DEPARTMENTS[existing_index] = dept
                    updated_count += 1
                else:
                    # 新規追加
                    DEPARTMENTS.append(dept)
                    added_count += 1
                    
            except Exception as e:
                errors.append(f"行{row_num}: {str(e)}")
        
        return {
            "status": "success",
            "added": added_count,
            "updated": updated_count,
            "errors": errors,
            "total_departments": len(DEPARTMENTS),
        }
        
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="ファイルのエンコーディングエラー。UTF-8で保存してください")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSVの処理中にエラーが発生しました: {str(e)}")


@app.get("/admin/stats")
async def get_stats():
    """統計情報を取得"""
    return {
        "documents": len(DOCUMENTS),
        "chunks": len(mock_vector_store.chunks),
        "users": len(USERS),
        "departments": len(DEPARTMENTS),
        "query_logs": len(QUERY_LOGS),
        "triage_logs": len(TRIAGE_LOGS),
        "poc_logs": len(POC_LOGS),
    }


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("完全版サーバー（モック）を起動します")
    print("=" * 60)
    print("\nアクセス先:")
    print("   http://localhost:8000")
    print("   http://localhost:8000/docs (API仕様書)")
    print("\n利用可能な機能:")
    print("   - 質問応答 (POST /query)")
    print("   - 文書投入 (POST /ingest/document)")
    print("   - トリアージ (POST /triage)")
    print("   - PoC専門AI (POST /poc/query)")
    print("   - 文書一覧 (GET /documents)")
    print("\nサンプル質問:")
    print('   curl -X POST http://localhost:8000/query -H "Content-Type: application/json" -d "{\\"query\\":\\"休暇制度について\\",\\"persona\\":\\"general\\"}"')
    print("\n" + "=" * 60 + "\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)
