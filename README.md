# Distributed RAG Infrastructure on GCP

A containerized Retrieval-Augmented Generation (RAG) web app deployed on Google Cloud Platform (`e2-standard-4`, Ubuntu 24.04.5 LTS) using Docker Compose, Nginx load balancing, Qdrant vector search, and dual Ollama LLM replicas.

## Team Members
- **Connor Brown** — Cloud infrastructure, Terraform, LVM storage/snapshots, Secret Manager, and startup automation
- **Sutton Wilterdink** — AI platform, model selection/benchmarking, memory budgeting, and Cloud Monitoring
- **Randy Moses (TechmanDaDawg)** — Qdrant vector database and idempotent document ingestion
- **Asa Hays** — FastAPI web frontend, SSE streaming, Nginx load balancing, and rate limiting

## Architecture
- **Nginx (`rag-nginx`):** Reverse proxy on port `80` (public ingress + HTTP 429 rate limiting) and internal port `8080` (`least_conn` load balancer across Ollama replicas)
- **Web App (`web` x 4):** FastAPI replicas handling query embedding, Qdrant retrieval, SSE token streaming, and retrieval-only fallback if inference goes offline
- **Vector DB (`qdrant`):** Qdrant `v1.13.4` storing the `rag_docs` collection on `/data/db`
- **LLM Inference (`ollama-a`, `ollama-b`):** Dual Ollama `0.40.18` containers sharing `/models` (`llama3.2:3b` and `nomic-embed-text:v1.5`)

## Repository Structure
- `terraform/` — GCP VPC, firewall rules, IAM service account, persistent disk, and VM config
- `scripts/` — Boot automation (`startup.sh`), LVM setup (`setup-lvm.sh`), and RAG ingestion (`ingest-rag.py`)
- `nginx/` — Nginx reverse-proxy, load-balancing, SSE, and rate-limit configuration
- `web/` — FastAPI backend and static frontend UI
- `docs/` — RAG corpus (`rag-corpus.md`), model cards, and benchmark evidence
- `docker-compose.yml` & `docker-compose.rag.yml` — Multi-container service definitions

## Quick Start
1. **Provision infrastructure:**
   ```bash
   cd terraform && terraform init && terraform apply
   ```
2. **Start services on the VM:**
   ```bash
   cd /opt/unix-final
   sudo docker compose -f docker-compose.yml -f docker-compose.rag.yml up -d --build
   ```
3. **Ingest documents into Qdrant (idempotent):**
   ```bash
   sudo docker compose -f docker-compose.yml -f docker-compose.rag.yml --profile rag run --rm rag-ingest
   ```
4. **Access the UI:** Open `http://<VM_EXTERNAL_IP>` in a browser.
