# Inception of Context (IoC) — Master TODO

Project: Inception of Context v1.1
Goal: Build a fully local code intelligence system with indexing, RAG, code generation, and automated validation.

Legend:
- [ ] Not started
- [x] Completed

---

# 0. PROJECT FOUNDATION

- [x] Create repository structure
- [ ] Create demo application
- [ ] Configure Python environment and dependencies
- [ ] Configure Docker and Docker Compose
- [ ] Configure local persistent storage
- [ ] Configure .gitignore
- [ ] Create ioc.config.yml
- [ ] Create README.md

# 1. P1 — INDEXING AND SYNCHRONIZATION

## 1.1 Codebase scanning and chunking

- [x] Scan target directory
- [x] Extract Python functions and classes using AST
- [ ] Support nested functions and qualified symbol names
- [ ] Handle decorators and async functions
- [ ] Support configuration blocks and other relevant file formats
- [ ] Handle parsing errors gracefully
- [ ] Skip binary files and unsupported formats
- [ ] Ignore .git, .venv, node_modules, build directories, etc.
- [ ] Prevent indexing the vector database itself

## 1.2 Embeddings

- [x] Integrate Sentence Transformers
- [x] Load all-MiniLM-L6-v2 locally
- [x] Generate embeddings for code chunks
- [ ] Verify embedding dimensions and consistency
- [ ] Handle large files and batches efficiently
- [ ] Ensure embeddings are generated locally

## 1.3 Vector database

- [x] Integrate ChromaDB
- [x] Create persistent collection
- [x] Store chunk IDs, source code and metadata
- [x] Implement vector insertion and updates
- [x] Implement similarity search
- [ ] Verify persistence after restarting
- [ ] Prevent duplicate and stale chunks
- [ ] Validate metadata and similarity scores

## 1.4 Incremental indexing

- [x] Calculate SHA-256 file hashes
- [x] Detect modified files
- [x] Avoid re-indexing unchanged files
- [x] Remove outdated chunks when files are deleted
- [ ] Make indexing updates safe if embedding generation fails
- [x] Basic rename and move handling
- [ ] Persist indexing state reliably

## 1.5 Automatic synchronization

- [x] Integrate Watchdog
- [x] Detect file creation
- [x] Detect file modification
- [x] Detect file deletion
- [x] Implement basic rename handling
- [x] Implement basic debouncing
- [ ] Improve concurrency safety
- [ ] Handle editor-generated temporary files
- [ ] Handle directory moves and deletions
- [ ] Add robust error handling and logging
- [ ] Ensure watcher doesn't monitor its own database

## 1.6 P1 validation

- [ ] Test initial indexing
- [ ] Test newly created files
- [ ] Test modified files
- [ ] Test deleted files
- [ ] Test renamed files
- [ ] Test unchanged files
- [ ] Test restarting the indexer
- [ ] Test ignored directories
- [ ] Verify expected chunk count in ChromaDB

## 1.7 Dashboard — Overview

- [ ] Display target codebase path
- [ ] Display total indexed chunks
- [ ] Display embedding model information
- [ ] Display configured LLM information
- [ ] Display chunks indexed per file
- [ ] Display live indexing activity
- [ ] Display indexing status and errors

# 2. P2 — ARCHITECT API AND RAG

## 2.1 Architect API

- [ ] Create FastAPI application
- [ ] Connect API to indexing engine
- [ ] Implement application status endpoint
- [ ] Implement indexed files endpoint
- [ ] Implement code chunks endpoint
- [ ] Implement indexing statistics endpoint
- [ ] Implement manual synchronization endpoint
- [ ] Implement /events using Server-Sent Events (SSE)

## 2.2 Retrieval system

- [ ] Accept natural-language queries
- [ ] Generate query embeddings
- [ ] Search ChromaDB
- [ ] Retrieve top-k chunks
- [ ] Return similarity scores
- [ ] Return source file paths and line numbers
- [ ] Implement configurable retrieval parameters
- [ ] Add BM25 or keyword-based re-ranking
- [ ] Improve exact symbol and identifier matching
- [ ] Handle queries with no relevant results

## 2.3 Exact symbol resolution

- [ ] Detect questions referring to specific functions or classes
- [ ] Search indexed metadata for exact symbol names
- [ ] Resolve exact symbols before semantic retrieval
- [ ] Avoid inventing functions, classes or file paths
- [ ] Return evidence from indexed code

## 2.4 Local LLM integration

- [ ] Install and configure Ollama
- [ ] Select a local model of at most 3B parameters
- [ ] Evaluate qwen2.5:3b
- [ ] Test qwen2.5-coder:3b
- [ ] Implement local model inference
- [ ] Build prompts using retrieved code context
- [ ] Implement retrieve-then-generate workflow
- [ ] Prevent unsupported answers
- [ ] Handle model errors and timeouts

## 2.5 /context endpoint

- [ ] Accept a user query
- [ ] Retrieve relevant chunks
- [ ] Return top-k code chunks
- [ ] Return relevance scores
- [ ] Include file paths and line numbers
- [ ] Validate API responses

## 2.6 /ask endpoint

- [ ] Accept natural-language questions
- [ ] Retrieve relevant code
- [ ] Build augmented prompt
- [ ] Generate response using local LLM
- [ ] Include source references
- [ ] Handle insufficient context
- [ ] Validate response quality

## 2.7 Dashboard — Ask & Retrieve

- [ ] Create natural-language query input
- [ ] Display retrieved code chunks
- [ ] Display relevance scores
- [ ] Display source files and line numbers
- [ ] Display generated answer
- [ ] Allow top-k configuration
- [ ] Display retrieval and generation activity
- [ ] Support streaming events

# 3. P3 — GENERATION, APPLICATION AND VALIDATION

## 3.1 User intent and patch generation

- [ ] Accept natural-language modification requests
- [ ] Retrieve relevant code context
- [ ] Send context and instructions to local LLM
- [ ] Generate structured JSON patches
- [ ] Validate JSON schema
- [ ] Support create operations
- [ ] Support modify operations
- [ ] Support delete operations
- [ ] Require complete post-change file content
- [ ] Reject invalid operations
- [ ] Reject malformed JSON
- [ ] Reject unsupported file paths

## 3.2 Patch validation and security

- [ ] Validate patch structure
- [ ] Resolve and validate target paths
- [ ] Prevent path traversal outside target directory
- [ ] Prevent unauthorized file modifications
- [ ] Validate file operation types
- [ ] Check that modifications target existing files
- [ ] Check that creations target valid locations
- [ ] Validate deletion requests
- [ ] Create backups of affected files

## 3.3 Patch application

- [ ] Implement file creation
- [ ] Implement file modification
- [ ] Implement file deletion
- [ ] Apply changes atomically
- [ ] Preserve exact pre-change state
- [ ] Handle partial application failures
- [ ] Maintain patch execution history

## 3.4 Validation loop

- [ ] Read validation command from ioc.config.yml
- [ ] Execute validation inside isolated container
- [ ] Capture stdout and stderr
- [ ] Detect validation failures
- [ ] Send failure information to LLM
- [ ] Generate corrected patch
- [ ] Limit retries to a maximum of three
- [ ] Roll back if all attempts fail
- [ ] Verify successful changes
- [ ] Ensure rollback restores exact original files

## 3.5 Dashboard — Patch Loop

- [ ] Create natural-language change request input
- [ ] Display generated patch
- [ ] Display affected files
- [ ] Display create/modify/delete operations
- [ ] Display patch validation results
- [ ] Display execution progress
- [ ] Display test results
- [ ] Display retry attempts
- [ ] Display rollback status
- [ ] Display final success/failure result

# 4. INFRASTRUCTURE AND ARCHITECTURE

- [ ] Finalize Dockerfile
- [ ] Finalize Docker Compose
- [ ] Isolate code execution and validation
- [ ] Configure persistent ChromaDB storage
- [ ] Configure local model access
- [ ] Configure volume mounts for target codebase
- [ ] Keep model weights outside Git
- [ ] Keep vector database files outside Git
- [ ] Configure environment variables
- [ ] Ensure no remote LLM API is used
- [ ] Enforce filesystem path restrictions
- [ ] Add structured logging
- [ ] Handle startup and shutdown cleanly

# 5. DEMO APPLICATION

- [x] Create calculator application
- [x] Create number validator
- [x] Create main application
- [x] Create initial unit tests
- [ ] Expand application with more functions and classes
- [ ] Add configuration file for indexing tests
- [ ] Add meaningful documentation and comments
- [ ] Add more test cases
- [ ] Use demo application to test P1
- [ ] Ask questions about demo through P2
- [ ] Modify demo through P3
- [ ] Verify validation and rollback

# 6. FINAL TESTING AND DELIVERY

- [ ] Test complete application from fresh installation
- [ ] Verify all three parts work together
- [ ] Verify fully local execution
- [ ] Verify Docker isolation
- [ ] Verify persistence after restart
- [ ] Verify dashboard/backend communication
- [ ] Test failure scenarios
- [ ] Test performance on available hardware
- [ ] Complete README
- [ ] Document architecture and data flow
- [ ] Document installation and usage
- [ ] Add dashboard screenshots
- [ ] Prepare end-to-end demonstration
- [ ] Clean up repository
- [ ] Push final project to GitHub

---

# IMPLEMENTATION ORDER

1. Finish P1 filtering and synchronization
2. Test and stabilize P1
3. Build P1 Overview dashboard
4. Build FastAPI foundation
5. Implement P2 retrieval and RAG
6. Integrate local LLM
7. Build Ask & Retrieve dashboard
8. Implement P3 patch generation
9. Implement safe patch application
10. Implement validation, retries and rollback
11. Build Patch Loop dashboard
12. Complete Docker, integration tests and final delivery

