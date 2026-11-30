# RAG data layer starter corpus

## 01-architecture, pass 1

The project uses a web tier, a CPU-only inference tier, and a vector database. A retrieval-augmented generation request retrieves relevant passages from the vector database, adds those passages to the prompt, and returns an answer with source citations.


## 02-rag-flow, pass 1

A RAG ingestion pipeline loads documents, divides them into overlapping chunks, creates an embedding for each chunk, and stores each vector with its source and text. At query time, vector similarity identifies passages that may answer the user's question.


## 03-qdrant, pass 1

Qdrant is a server-based vector database. It stores vectors and JSON payloads in collections, supports similarity search, and can run in a container with persistent storage mounted from the host.


## 04-pgvector, pass 1

pgvector adds vector similarity search to PostgreSQL. It supports vector columns and indexes, so an application can keep relational data and embedding search in the same database service.


## 05-local-embeddings, pass 1

Embedding models convert text into numeric vectors that represent semantic features. Generating embeddings locally avoids sending document content to a hosted embedding API and allows an offline inference design.


## 06-chunking, pass 1

Chunk size affects retrieval quality and prompt length. Overlapping adjacent chunks can preserve context across a boundary, while storing each chunk's source and index supports citations and document reconstruction.


## 07-idempotent-ingestion, pass 1

An idempotent ingestion job can run repeatedly without accumulating duplicate records. Deterministic point identifiers or replacing all points for a source before writing its current chunks are common approaches.


## 08-lvm, pass 1

Linux Logical Volume Manager combines physical storage into a volume group and allocates logical volumes from that pool. Logical volumes can be formatted, mounted, resized, and snapshotted independently.


## 09-db-volume, pass 1

The database logical volume should mount at /data/db and hold the database's persistent files. A Docker bind mount from that path keeps data outside the container writable layer.


## 10-model-volume, pass 1

The model logical volume should mount at /models and hold downloaded model weights. Mounting the volume into an inference or embedding container preserves model files when containers are replaced.


## 11-fstab, pass 1

An /etc/fstab entry using a filesystem UUID identifies a filesystem independently of device naming order. The nofail option lets a system boot when an optional data disk is unavailable, while monitoring should still detect the missing mount.


## 12-lvm-snapshot, pass 1

An LVM snapshot records a point-in-time view of a logical volume using copy-on-write storage. The snapshot can fill as the origin changes, so its data usage should be monitored and the snapshot should not replace an independent backup.


## 13-docker-bind-mount, pass 1

A Docker bind mount maps a host path into a container. The host filesystem must be mounted before the container starts, and directory ownership and permissions must allow the container process to write its data.


## 14-compose-network, pass 1

Docker Compose networks let services communicate by service name. An internal network restricts external connectivity, and omitting published ports prevents a service port from being bound on the VM host.


## 15-container-restarts, pass 1

A container restart policy can restart a process after it exits or after the Docker daemon restarts. Restart policies improve recovery but do not replace readiness checks, monitoring, or application-level failover.


## 16-health-checks, pass 1

A readiness check should verify that a service can perform useful work, not only that its TCP port accepts connections. For model serving, a stronger check confirms the model loaded and responds to a small prompt.


## 17-resource-limits, pass 1

Container CPU and memory limits constrain resource consumption on a shared VM. Limits should be selected from measured usage, and model memory estimates should include weights, context cache, and runtime overhead.


## 18-network-security, pass 1

The public firewall should expose only intended ingress ports. Database and inference ports should remain private to application services, and administrative SSH access should be restricted to trusted sources or an identity-aware proxy.


## 19-load-balancing, pass 1

A load balancer distributes requests across healthy service replicas. Long-running language model requests need suitable proxy timeouts, and streamed responses often require response buffering to be disabled.


## 20-rate-limiting, pass 1

Rate limiting protects an AI endpoint from bursts of costly requests. A gateway can return HTTP 429 after a client exceeds its configured request rate while leaving other application routes available.


## 21-observability, pass 1

Useful service metrics include request rate, error rate, and latency percentiles. AI systems can also record time to first token and token throughput, while host monitoring tracks CPU, memory, and each logical volume's capacity.


## 22-gce-startup, pass 1

A Google Compute Engine startup script can install packages and configure a VM on boot. A safe startup script checks existing state before creating resources so reboots do not reinitialize storage or duplicate application data.


## 23-secrets, pass 1

Credentials should not be committed to source control or embedded in startup scripts. Cloud Secret Manager and narrowly scoped service account permissions provide a managed way to retrieve secrets at runtime.


## 24-local-inference, pass 1

CPU-only local inference uses an open-weight model served by software such as Ollama or llama.cpp. Quantization can reduce memory use, but response speed depends on model size, CPU features, available memory, and prompt length.


## 25-smoke-tests, pass 1

A RAG smoke test should confirm the web application responds, the inference service is ready, a known question returns a correct fact with its source, and database and inference ports are inaccessible from the public internet.


## 01-architecture, pass 2

The project uses a web tier, a CPU-only inference tier, and a vector database. A retrieval-augmented generation request retrieves relevant passages from the vector database, adds those passages to the prompt, and returns an answer with source citations.


## 02-rag-flow, pass 2

A RAG ingestion pipeline loads documents, divides them into overlapping chunks, creates an embedding for each chunk, and stores each vector with its source and text. At query time, vector similarity identifies passages that may answer the user's question.


## 03-qdrant, pass 2

Qdrant is a server-based vector database. It stores vectors and JSON payloads in collections, supports similarity search, and can run in a container with persistent storage mounted from the host.


## 04-pgvector, pass 2

pgvector adds vector similarity search to PostgreSQL. It supports vector columns and indexes, so an application can keep relational data and embedding search in the same database service.


## 05-local-embeddings, pass 2

Embedding models convert text into numeric vectors that represent semantic features. Generating embeddings locally avoids sending document content to a hosted embedding API and allows an offline inference design.


## 06-chunking, pass 2

Chunk size affects retrieval quality and prompt length. Overlapping adjacent chunks can preserve context across a boundary, while storing each chunk's source and index supports citations and document reconstruction.


## 07-idempotent-ingestion, pass 2

An idempotent ingestion job can run repeatedly without accumulating duplicate records. Deterministic point identifiers or replacing all points for a source before writing its current chunks are common approaches.


## 08-lvm, pass 2

Linux Logical Volume Manager combines physical storage into a volume group and allocates logical volumes from that pool. Logical volumes can be formatted, mounted, resized, and snapshotted independently.


## 09-db-volume, pass 2

The database logical volume should mount at /data/db and hold the database's persistent files. A Docker bind mount from that path keeps data outside the container writable layer.


## 10-model-volume, pass 2

The model logical volume should mount at /models and hold downloaded model weights. Mounting the volume into an inference or embedding container preserves model files when containers are replaced.


## 11-fstab, pass 2

An /etc/fstab entry using a filesystem UUID identifies a filesystem independently of device naming order. The nofail option lets a system boot when an optional data disk is unavailable, while monitoring should still detect the missing mount.


## 12-lvm-snapshot, pass 2

An LVM snapshot records a point-in-time view of a logical volume using copy-on-write storage. The snapshot can fill as the origin changes, so its data usage should be monitored and the snapshot should not replace an independent backup.


## 13-docker-bind-mount, pass 2

A Docker bind mount maps a host path into a container. The host filesystem must be mounted before the container starts, and directory ownership and permissions must allow the container process to write its data.


## 14-compose-network, pass 2

Docker Compose networks let services communicate by service name. An internal network restricts external connectivity, and omitting published ports prevents a service port from being bound on the VM host.


## 15-container-restarts, pass 2

A container restart policy can restart a process after it exits or after the Docker daemon restarts. Restart policies improve recovery but do not replace readiness checks, monitoring, or application-level failover.


## 16-health-checks, pass 2

A readiness check should verify that a service can perform useful work, not only that its TCP port accepts connections. For model serving, a stronger check confirms the model loaded and responds to a small prompt.


## 17-resource-limits, pass 2

Container CPU and memory limits constrain resource consumption on a shared VM. Limits should be selected from measured usage, and model memory estimates should include weights, context cache, and runtime overhead.


## 18-network-security, pass 2

The public firewall should expose only intended ingress ports. Database and inference ports should remain private to application services, and administrative SSH access should be restricted to trusted sources or an identity-aware proxy.


## 19-load-balancing, pass 2

A load balancer distributes requests across healthy service replicas. Long-running language model requests need suitable proxy timeouts, and streamed responses often require response buffering to be disabled.


## 20-rate-limiting, pass 2

Rate limiting protects an AI endpoint from bursts of costly requests. A gateway can return HTTP 429 after a client exceeds its configured request rate while leaving other application routes available.


## 21-observability, pass 2

Useful service metrics include request rate, error rate, and latency percentiles. AI systems can also record time to first token and token throughput, while host monitoring tracks CPU, memory, and each logical volume's capacity.


## 22-gce-startup, pass 2

A Google Compute Engine startup script can install packages and configure a VM on boot. A safe startup script checks existing state before creating resources so reboots do not reinitialize storage or duplicate application data.


## 23-secrets, pass 2

Credentials should not be committed to source control or embedded in startup scripts. Cloud Secret Manager and narrowly scoped service account permissions provide a managed way to retrieve secrets at runtime.


## 24-local-inference, pass 2

CPU-only local inference uses an open-weight model served by software such as Ollama or llama.cpp. Quantization can reduce memory use, but response speed depends on model size, CPU features, available memory, and prompt length.


## 25-smoke-tests, pass 2

A RAG smoke test should confirm the web application responds, the inference service is ready, a known question returns a correct fact with its source, and database and inference ports are inaccessible from the public internet.

