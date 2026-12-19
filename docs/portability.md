# Hardware portability

The CPU evidence selector and offline replay have no vendor-specific GPU dependency. The optional model selector speaks a local OpenAI-compatible API. A backend can use CPU, AMD Vulkan/ROCm or NVIDIA Vulkan/CUDA if it supports the selected model and fits available memory; this repository does not certify any untested runtime. Citron's Vulkan path and specific RDNA4 kernels may depend on subgroup features, driver behavior, shader support, available memory and quantization.

For a new GPU:

1. Record board, VRAM, driver, OS, runtime/backend version, model/draft hashes, quantization, context limit, confidence and sampling settings.
2. Run the offline replay; this must retain 12/12 without GPU dependence.
3. Validate the live local selector on a fresh held-out benchmark, including comparisons, invalid indices, timeouts and fallback behavior.
4. Benchmark identical model/prompt conditions at multiple seeds, warm/cold starts and context lengths. Measure prefill/decode separately, request latency, output tokens, VRAM and errors. Compare against a matched baseline; include negative results.
5. Verify programming and reasoning quality separately, not just evidence coverage. Neither 90.72% context reduction nor RDNA4 throughput establishes that another device reaches those results.

Original reference hardware: RX 9070 XT, Vulkan on Linux. No NVIDIA or other AMD card has been benchmarked here. NEXO does not automatically migrate or tune GPU shaders. The public CLI never launches a GPU process; use your own operator-managed server.
