.PHONY: help run stop logs test lint clean ingest-samples

help:
	@echo "利用可能なコマンド:"
	@echo "  make run            - Docker Composeでサービスを起動"
	@echo "  make stop           - サービスを停止"
	@echo "  make logs           - ログを表示"
	@echo "  make test           - テストを実行"
	@echo "  make lint           - コード品質チェック"
	@echo "  make clean          - 生成ファイルとDockerボリュームを削除"
	@echo "  make ingest-samples - サンプルドキュメントを投入"

run:
	docker-compose -f infra/docker/docker-compose.yml up -d
	@echo "サービスが起動しました。"
	@echo "API: http://localhost:8000"
	@echo "ヘルスチェック: curl http://localhost:8000/health"

stop:
	docker-compose -f infra/docker/docker-compose.yml down

logs:
	docker-compose -f infra/docker/docker-compose.yml logs -f

test:
	docker-compose -f infra/docker/docker-compose.yml exec api pytest -v

lint:
	docker-compose -f infra/docker/docker-compose.yml exec api flake8 apps/ libs/ --max-line-length=120
	docker-compose -f infra/docker/docker-compose.yml exec api black --check apps/ libs/

clean:
	docker-compose -f infra/docker/docker-compose.yml down -v
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

ingest-samples:
	@echo "サンプルドキュメントを投入しています..."
	docker-compose -f infra/docker/docker-compose.yml exec api python -m apps.api.ingest_samples
