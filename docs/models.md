# Model Choices

## LLM: Qwen 2.5 1.5B Instruct (Q4_K_M)

| Property | Value |
|---|---|
| Model | Qwen 2.5 1.5B Instruct |
| Quantization | Q4_K_M (GGUF) |
| File size | ~1.0 GB |
| RAM usage | ~1.5 GB |
| Speed on Pi 5 | ~10 tokens/second |
| Context window | 4096 tokens (configurable) |
| Prompt format | ChatML |

**Why this model:** Qwen 2.5 1.5B strikes the best balance of quality and size for the Pi 5. At Q4_K_M quantization it fits comfortably in RAM while producing coherent, instruction-following responses. It handles RAG-style "answer based on this context" prompts well.

**ChatML prompt format:**

```
<|im_start|>system
You are a helpful assistant. Answer the question using only the provided context.
<|im_end|>
<|im_start|>user
Context:
{retrieved_chunks}

Question: {user_question}
<|im_end|>
<|im_start|>assistant
```

## STT: whisper.cpp (tiny.en)

| Property | Value |
|---|---|
| Model | whisper tiny.en |
| Runtime | whisper.cpp (via pywhispercpp) |
| RAM usage | ~150 MB |
| Speed on Pi 5 | ~3 seconds for 10 seconds of audio |
| Accuracy | ~95% for clear English speech |
| Language | English only |

**Why this model:** The tiny.en model is specifically tuned for English and provides solid accuracy at a fraction of the cost of larger whisper models. On the Pi 5, it transcribes faster than real-time, which keeps the overall latency budget manageable.

## TTS: Piper (en_US-lessac-medium)

| Property | Value |
|---|---|
| Model | en_US-lessac-medium |
| Runtime | Piper TTS |
| RAM usage | ~100 MB |
| Speed on Pi 5 | 2-3x realtime (1s of audio generated in ~0.3-0.5s) |
| Sample rate | 22050 Hz |
| Quality | Natural-sounding, clear articulation |

**Why this model:** Piper is designed for on-device TTS and runs efficiently on ARM. The lessac-medium voice is one of the most natural-sounding options available and synthesizes well above realtime on the Pi 5.

## Embeddings: all-MiniLM-L6-v2

| Property | Value |
|---|---|
| Model | sentence-transformers/all-MiniLM-L6-v2 |
| Dimensions | 384 |
| RAM usage | ~200 MB |
| Similarity metric | Cosine similarity |
| Speed | Fast inference, suitable for Pi 5 |

**Why this model:** MiniLM-L6-v2 is the standard lightweight embedding model. At 384 dimensions it keeps the ChromaDB index small while providing good semantic search quality. It is well-supported by sentence-transformers and ChromaDB.

## RAM Budget

| Component | RAM Usage |
|---|---|
| Qwen 2.5 1.5B Q4_K_M | ~1,500 MB |
| whisper.cpp tiny.en | ~150 MB |
| Piper TTS | ~100 MB |
| all-MiniLM-L6-v2 | ~200 MB |
| ChromaDB + Python overhead | ~300 MB |
| OS and system | ~250 MB |
| **Total** | **~2,500 MB** |
| **Available (Pi 5 8 GB)** | **~5,500 MB headroom** |

Not all models are loaded simultaneously at peak. The LLM dominates RAM usage. whisper.cpp and Piper load their models on demand but are kept in memory to avoid reload latency.

## Latency Budget (per query)

| Stage | Estimated Time |
|---|---|
| Audio recording | Variable (user speaks) |
| Silence detection + stop | ~1.5 s |
| STT (whisper.cpp) | ~3 s |
| Embedding query | <0.5 s |
| ChromaDB retrieval | <0.5 s |
| LLM generation (~150 tokens) | ~15 s |
| TTS synthesis | ~2 s |
| **Total (excl. recording)** | **~20-22 s** |

The LLM generation is the bottleneck. Shorter answers are faster. The system begins TTS playback as soon as generation completes (streaming TTS is a potential future optimization).

## Alternative Models

| Component | Alternative | Trade-off |
|---|---|---|
| LLM | Phi-3.5 Mini 3.8B Q4_K_M | Better quality, but ~2.5 GB RAM and slower |
| LLM | TinyLlama 1.1B Q4_K_M | Faster, but noticeably lower quality |
| STT | whisper small.en | Better accuracy, but ~500 MB RAM and slower |
| STT | whisper base.en | Middle ground, ~200 MB RAM |
| TTS | en_US-amy-low | Faster and smaller, but lower audio quality |
| Embeddings | all-MiniLM-L12-v2 | Slightly better retrieval, slightly more RAM |
