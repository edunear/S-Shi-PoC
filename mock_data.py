"""
モックデータとインメモリストレージ（開発・デモ用）

PostgreSQLがない環境で動作確認するためのシンプルな実装。
本番環境では使用しないでください。
"""
from typing import List, Dict, Optional
import json
from datetime import datetime
import uuid

# インメモリドキュメントストレージ
DOCUMENTS = []
DOCUMENT_ID_COUNTER = 0

# ユーザー管理
USERS = {
    "admin": {"password": "admin123", "role": "admin", "name": "管理者"},
    "user": {"password": "user123", "role": "user", "name": "一般ユーザー"},
}

# ログ管理
QUERY_LOGS = []
TRIAGE_LOGS = []
POC_LOGS = []

# 部門情報
DEPARTMENTS = [
    {"id": "citizen_dept", "name": "市民課", "role": "住民票、戸籍、転入転出等", "counter": "本庁舎1階 市民課窓口"},
    {"id": "welfare_dept", "name": "福祉課", "role": "介護、障害者支援、生活保護等", "counter": "本庁舎1階 福祉課窓口"},
    {"id": "tax_dept", "name": "税務課", "role": "住民税、固定資産税等", "counter": "本庁舎2階 税務課窓口"},
    {"id": "child_dept", "name": "子育て支援課", "role": "保育園、児童手当等", "counter": "本庁舎1階 子育て支援課窓口"},
    {"id": "road_dept", "name": "道路課", "role": "道路維持、交通安全等", "counter": "別館1階 道路課窓口"},
]


class MockVectorStore:
    """ベクトルストアのモック実装"""

    def __init__(self):
        self.chunks = []
        self.chunk_id_counter = 0

    def insert(
        self,
        doc_id: str,
        text: str,
        embedding: List[float],
        metadata: Dict,
        tenant_id: str = "default",
    ) -> str:
        """文書チャンクを保存"""
        self.chunk_id_counter += 1
        chunk = {
            "chunk_id": f"chunk_{self.chunk_id_counter}",
            "doc_id": doc_id,
            "tenant_id": tenant_id,
            "text": text,
            "embedding": embedding,
            "metadata": metadata,
            "created_at": datetime.now().isoformat(),
        }
        self.chunks.append(chunk)
        return chunk["chunk_id"]

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        tenant_id: Optional[str] = None,
        metadata_filter: Optional[Dict] = None,
    ) -> List[Dict]:
        """類似文書を検索（簡易版 - コサイン類似度は計算せず、ランダムに返す）"""
        import random

        # tenant_idでフィルタリング
        filtered_chunks = self.chunks
        if tenant_id:
            filtered_chunks = [c for c in self.chunks if c["tenant_id"] == tenant_id]

        # metadata_filterでフィルタリング
        if metadata_filter:
            for key, value in metadata_filter.items():
                filtered_chunks = [
                    c for c in filtered_chunks if c["metadata"].get(key) == value
                ]

        # ランダムに選択（実際はembeddingの類似度で選択すべき）
        results = random.sample(
            filtered_chunks, min(top_k, len(filtered_chunks))
        ) if filtered_chunks else []

        # 疑似類似度スコアを追加
        for i, chunk in enumerate(results):
            chunk["similarity"] = 0.9 - (i * 0.1)  # 0.9, 0.8, 0.7...

        return results

    def delete_by_doc_id(self, doc_id: str):
        """文書IDでチャンクを削除"""
        self.chunks = [c for c in self.chunks if c["doc_id"] != doc_id]


# グローバルインスタンス
mock_vector_store = MockVectorStore()


# ログ記録関数
def log_query(user_id: str, question: str, persona: str, answer: str, citations: List[Dict]):
    """質問応答のログを記録"""
    QUERY_LOGS.append({
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "user_id": user_id,
        "question": question,
        "persona": persona,
        "answer": answer,
        "citations_count": len(citations),
    })

def log_triage(user_id: str, inquiry: str, category: str, urgency: str, departments: List[str]):
    """トリアージのログを記録"""
    TRIAGE_LOGS.append({
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "user_id": user_id,
        "inquiry": inquiry,
        "category": category,
        "urgency": urgency,
        "departments": departments,
    })

def log_poc(user_id: str, tenant_id: str, question: str, answer: str, citations: List[Dict]):
    """PoC専門AIのログを記録"""
    POC_LOGS.append({
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now().isoformat(),
        "user_id": user_id,
        "tenant_id": tenant_id,
        "question": question,
        "answer": answer,
        "citations_count": len(citations),
    })


def seed_sample_data():
    """サンプルデータを投入"""
    global DOCUMENTS, DOCUMENT_ID_COUNTER

    samples = [
        {
            "doc_id": "doc_001",
            "title": "職員向け休暇制度マニュアル",
            "content": """職員の休暇制度について説明します。
年次有給休暇は年間20日付与されます。
特別休暇として、結婚休暇（7日）、忌引休暇（最長7日）があります。
病気休暇は診断書が必要です。
休暇申請はシステムから3日前までに提出してください。""",
            "classification": "internal",
            "tenant_id": "default",
        },
        {
            "doc_id": "doc_002",
            "title": "デジタル化推進計画",
            "content": """市のデジタル化推進計画の概要です。
2026年度の重点施策として、行政手続きのオンライン化を進めます。
住民票のコンビニ交付、オンライン申請システムの拡充を実施します。
予算は3億円を計上しています。
職員研修も並行して実施します。""",
            "classification": "internal",
            "tenant_id": "default",
        },
        {
            "doc_id": "doc_003",
            "title": "住民向け 住民票取得ガイド",
            "content": """住民票の写しの取得方法をご案内します。
窓口での取得: 市役所1階市民課にて受付。
必要なもの: 本人確認書類（運転免許証等）
手数料: 300円/1通
受付時間: 平日 8:30-17:00
郵送請求も可能です。""",
            "classification": "public",
            "tenant_id": "default",
        },
        {
            "doc_id": "doc_004",
            "title": "福祉課 生活保護申請マニュアル",
            "content": """生活保護申請の受付手順です。
1. 申請書類の受理（本人確認必須）
2. 収入・資産調査票の記入依頼
3. 扶養義務者への照会
4. ケースワーカーによる家庭訪問調査
5. 審査（原則14日以内、最長30日）
6. 決定通知の送付""",
            "classification": "internal",
            "tenant_id": "welfare_dept",
        },
        {
            "doc_id": "doc_005",
            "title": "福祉課 介護保険要介護認定の流れ",
            "content": """要介護認定申請から認定までの流れ：
1. 申請受付（本人または家族、ケアマネジャー等）
2. 訪問調査の日程調整（申請から1週間以内）
3. 認定調査の実施（基本調査74項目）
4. 主治医意見書の取得
5. 介護認定審査会での審査
6. 認定結果通知（原則30日以内）
7. 介護サービス計画の作成開始""",
            "classification": "internal",
            "tenant_id": "welfare_dept",
        },
    ]

    for sample in samples:
        DOCUMENT_ID_COUNTER += 1
        doc_id = sample["doc_id"]
        DOCUMENTS.append(sample)

        # チャンキング（簡易版: 文単位で分割）
        sentences = sample["content"].split("。")
        for i, sentence in enumerate(sentences):
            if sentence.strip():
                # 疑似embedding（実際はOpenAI APIなどで生成）
                fake_embedding = [0.1] * 1536  # 1536次元のダミーベクトル

                mock_vector_store.insert(
                    doc_id=doc_id,
                    text=sentence + "。",
                    embedding=fake_embedding,
                    metadata={
                        "doc_id": doc_id,
                        "title": sample["title"],
                        "classification": sample["classification"],
                        "chunk_index": i,
                    },
                    tenant_id=sample.get("tenant_id", "default"),
                )

    print(f"[OK] サンプルデータを投入しました: {len(DOCUMENTS)}件の文書、{len(mock_vector_store.chunks)}個のチャンク")


def get_mock_llm_response(query: str, context: str, persona: str = "general") -> str:
    """LLMレスポンスのモック"""
    responses = {
        "休暇": f"お問い合わせありがとうございます。\n\n{context}\n\n上記の通り、休暇制度が整備されています。詳細は人事課までお問い合わせください。",
        "住民票": f"ご質問の件についてご案内いたします。\n\n{context}\n\n不明な点がございましたら、市民課窓口までお問い合わせください。",
        "デジタル": f"デジタル化推進についてご説明いたします。\n\n{context}\n\n引き続き市民の皆様の利便性向上に努めてまいります。",
        "生活保護": f"生活保護の申請について説明いたします。\n\n{context}\n\n詳細は福祉課窓口にてご相談ください。",
        "介護": f"介護保険についてご案内します。\n\n{context}\n\n個別のご相談は地域包括支援センターまでお問い合わせください。",
    }

    for keyword, response in responses.items():
        if keyword in query:
            return response

    return f"お問い合わせありがとうございます。\n\n参考情報：\n{context}\n\n詳しくは担当課までお問い合わせください。"


if __name__ == "__main__":
    seed_sample_data()
    print("\n検索テスト:")
    results = mock_vector_store.search([0.1] * 1536, top_k=3)
    for r in results:
        print(f"  - {r['metadata']['title']}: {r['text'][:50]}...")
