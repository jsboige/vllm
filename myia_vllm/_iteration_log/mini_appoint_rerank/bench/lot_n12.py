# -*- coding: utf-8 -*-
"""rerank_lot_n12.py -- frozen lot of pre-registration n° 12 (replication on a FRESH lot).
55 needs in an agent's voice, each with ONE oracle file, all in the upstream part of the repository (lot 1 was in myia_vllm/scripts).
Written and frozen BEFORE the first call of n° 12. Writes .tmp/s6/rerank-needs-n12.json and prints its sha256.
The lexical control of n° 11 was already known when these needs were written (declared bias, see the pre-registration)."""
import hashlib
import json

ITEMS = [
    (1, "sched_admission", "Requests wait a long time for their first token while a long prompt is being read. Where does the engine choose which waiting requests enter a step, and which running ones are preempted?", "vllm/v1/core/sched/scheduler.py"),
    (2, "block_handover", "Where are KV cache blocks handed to a request and taken back when it finishes?", "vllm/v1/core/kv_cache_manager.py"),
    (3, "free_list", "A leak of KV blocks is suspected after aborted requests. Where are the pool of blocks and its free list kept?", "vllm/v1/core/block_pool.py"),
    (4, "sliding_manager", "Prefix reuse looks wrong for the layers that have a sliding window. Which manager handles the KV cache of one attention type?", "vllm/v1/core/single_type_kv_cache_manager.py"),
    (5, "block_hash", "Two prompts with the same beginning do not share their cached blocks. Where are the hashes that identify a cached block computed?", "vllm/v1/core/kv_cache_utils.py"),
    (6, "gpu_peak", "The memory profile printed at start says the activation peak is far above what is seen later. Where does the GPU worker measure its peak before the KV cache is sized?", "vllm/v1/worker/gpu_worker.py"),
    (7, "async_loop", "Where is the loop that takes requests from the HTTP side and pushes them into the engine until they finish?", "vllm/v1/engine/async_llm.py"),
    (8, "logprob_assembly", "In the V1 engine, where are the log probabilities of a finished request assembled into the objects the API returns?", "vllm/v1/engine/logprobs.py"),
    (9, "output_text", "Where do the engine's finished outputs become per-request text, with the stop reason decided?", "vllm/v1/engine/output_processor.py"),
    (10, "request_object", "I need the internal request object: its list of output token ids, its status and its sampling parameters.", "vllm/v1/request.py"),
    (11, "iteration_stats", "Where are the iteration and request statistics kept between two logs, such as the time spent prefilling versus decoding?", "vllm/v1/metrics/stats.py"),
    (12, "periodic_logs", "Every ten seconds a line gives the running and waiting counts. Where are those periodic log lines written?", "vllm/v1/metrics/loggers.py"),
    (13, "flash_backend", "Attention runs slower than expected with long prompts on this card. Where is the FlashAttention backend of the V1 engine?", "vllm/v1/attention/backends/flash_attn.py"),
    (14, "worker_launch", "Four model processes must be started, one per card, and told their rank. Where are the worker processes launched?", "vllm/v1/executor/multiproc_executor.py"),
    (15, "cli_flags", "A new server flag has to be added and end up in the engine configuration. Where are the command-line arguments turned into the config objects?", "vllm/engine/arg_utils.py"),
    (16, "context_length", "The model card says a context of 262 144 tokens, but the server refuses anything above the default. Where is the maximum model length set, and defaulted from the model's configuration?", "vllm/config/model.py"),
    (17, "batch_limits", "Only 32 sequences may run at once on this host. In which configuration object do the sequences per batch and the token budget of a step live?", "vllm/config/scheduler.py"),
    (18, "cache_settings", "The KV cache is stored in fp8 on this model. Where are the cache settings declared, such as its data type and how much of the card it may take?", "vllm/config/cache.py"),
    (19, "parallel_cfg", "Two cards serve one model, split over tensor and pipeline parallel. Where are those parallel choices read into the configuration?", "vllm/config/parallel.py"),
    (20, "draft_cfg", "A draft model is proposed to speed decoding. Where are the speculative decoding settings defined: the method, the draft model, how many tokens are proposed?", "vllm/config/speculative.py"),
    (21, "compile_cfg", "Piecewise CUDA graphs need the model compiled piece by piece. Where are the compilation settings: the backend, the splitting rules, the size of the pieces?", "vllm/config/compilation.py"),
    (22, "http_routes", "I want to add one route to the OpenAI-compatible server. Where are the HTTP endpoints registered?", "vllm/entrypoints/openai/api_server.py"),
    (23, "deltanet_model", "DeltaNet layers with gated deltas alternate with attention in this model, and the KV of its linear layers must stay small. Where is that architecture implemented?", "vllm/model_executor/models/qwen3_next.py"),
    (24, "moe_kernel", "The mixture-of-experts layer spends most of its time in one kernel call. Where is that fused kernel invoked from the Python layer?", "vllm/model_executor/layers/fused_moe/fused_moe.py"),
    (25, "last_logits", "Only the last token's hidden state should go through the language-model head. Where are the logits computed from the hidden states?", "vllm/model_executor/layers/logits_processor.py"),
    (26, "process_groups", "Tensor and pipeline parallel workers must find each other at start. Where are the process groups created?", "vllm/distributed/parallel_state.py"),
    (27, "nccl_hang", "An all-reduce between two cards hangs on this host. Where is the CUDA communicator that wraps the collective calls?", "vllm/distributed/device_communicators/cuda_communicator.py"),
    (28, "connector_base", "I have to write a connector that moves KV blocks to another machine. Which base class must it derive from, and which methods does that class declare?", "vllm/distributed/kv_transfer/kv_connector/v1/base.py"),
    (29, "env_defaults", "A behaviour changes only when an environment variable is set. Where are the environment variables read by vLLM declared, with their defaults?", "vllm/envs.py"),
    (30, "version_string", "The image reports a version that does not match the code. Where is the package's version string written?", "vllm/version.py"),
    (31, "profiler_trace", "I need a torch profiler trace of ten decoding steps written to a file. Where is the profiler started and stopped?", "vllm/profiler/wrapper.py"),
    (32, "hf_config", "The model folder has no config.json in the expected format and the server fails at start. Where is the model's Hugging Face configuration read and patched?", "vllm/transformers_utils/config.py"),
    (33, "host_ram", "The machine runs out of RAM while the model weights are loaded, although the cards have room. Where is the available host memory measured?", "vllm/utils/host_memory.py"),
    (34, "watchdog_thread", "The engine dies with a watchdog timeout after a hang in a step. Where is the watchdog thread that raises it?", "vllm/utils/watch_dog.py"),
    (35, "adapter_request", "A fine-tuned adapter is named in the request and must reach the worker that holds the adapters. Where is the adapter request object defined?", "vllm/lora/request.py"),
    (36, "adapter_workers", "Twenty adapters are loaded on four cards; a request can land on a worker without its adapter. Where are the adapters chosen and loaded on each worker?", "vllm/lora/worker_manager.py"),
    (37, "pooling_params", "An embedding request carries a dimension and flags I do not recognise. Where are the pooling request parameters defined?", "vllm/pooling_params.py"),
    (38, "rope_common", "Rotary embeddings must be computed once and shared by all layers. Where is that common implementation?", "vllm/model_executor/layers/rotary_embedding/common.py"),
    (39, "mrope", "This vision-language model encodes the position with several rotary sections. Where is that multi-modal rotary embedding?", "vllm/model_executor/layers/rotary_embedding/mrope.py"),
    (40, "yarn_rope", "The context must stretch beyond what the model was trained on, with a scaling of the rotary frequencies. Where is that yarn-style scaling written for the DeepSeek models?", "vllm/model_executor/layers/rotary_embedding/deepseek_scaling_rope.py"),
    (41, "detokenizer", "Generated token ids come back incrementally and must be turned into text without cutting a multi-byte character. Where does the engine detokenize?", "vllm/v1/engine/detokenizer.py"),
    (42, "admission", "Under heavy load the server should refuse new requests instead of queueing them forever. Where is that admission control implemented?", "vllm/v1/engine/admission_control.py"),
    (43, "graph_cuts", "The graph is split into pieces at the attention layers. Where are the rules that decide where the compiled graph is cut?", "vllm/compilation/partition_rules.py"),
    (44, "model_task", "How does the package decide, from the model's configuration, whether it is here to generate, to embed or to rank?", "vllm/tasks.py"),
    (45, "micro_batches", "Long prefill and decode run together by splitting a batch into smaller batches; where is that driven on the worker side?", "vllm/v1/worker/ubatching.py"),
    (46, "notebook_class", "In a notebook I need the synchronous class that generates from a list of prompts, without a server. Where is it?", "vllm/entrypoints/llm.py"),
    (47, "fp8_scheme", "Weights in fp8 carry a scale per block, and the card needs them rearranged before the kernel. Where is the fp8 quantization scheme implemented?", "vllm/model_executor/layers/quantization/fp8.py"),
    (48, "grammar_mask", "Structured output must follow a JSON schema during decoding. Where is the grammar compiler that turns the schema into a token mask?", "vllm/v1/structured_output/backend_xgrammar.py"),
    (49, "forward_ctx", "Attention modules need the batch metadata (sequence lengths, block tables, slot mappings) at forward time, without passing it through every layer. Where is that context held?", "vllm/forward_context.py"),
    (50, "short_conv", "Before the state-space scan, a short causal convolution is applied over the channel dimension. Where is it computed?", "vllm/model_executor/layers/mamba/short_conv.py"),
    (51, "reasoning_base", "The model writes its reasoning inside think tags and the chat API must return it in its own field. Which class must a reasoning parser derive from?", "vllm/reasoning/abs_reasoning_parsers.py"),
    (52, "numa", "The model processes must bind to the memory node next to their card. Where are the NUMA nodes of a device read?", "vllm/utils/numa_utils.py"),
    (53, "offload_connector", "KV blocks must go to a second tier, CPU memory or a file, when the card is full. Where is the connector that offloads them?", "vllm/distributed/kv_transfer/kv_connector/v1/offloading_connector.py"),
    (54, "sampling_validation", "Temperature, top-p and the repetition penalty arrive as strings in the query. Where are the sampling parameters validated before they reach the engine?", "vllm/sampling_params.py"),
    (55, "sched_tests", "I changed the scheduler's loop that admits waiting requests. Which test module covers the Scheduler class itself?", "tests/v1/core/test_scheduler.py"),
]

body = json.dumps({"_doc": "frozen lot of pre-registration n° 12 (replication, fresh lot, upstream part of the repository). "
                            "Synthetic: needs written by the lane on 28/12/2026, one oracle file each.",
                   "items": [{"id": i, "key": k, "need": n, "oracle": o} for i, k, n, o in ITEMS]},
                  ensure_ascii=False, indent=1).encode("utf-8")
with open("D:/Dev/vllm/.tmp/s6/rerank-needs-n12.json", "wb") as fh:
    fh.write(body)
print("items=%d sha256=%s" % (len(ITEMS), hashlib.sha256(body).hexdigest()))
