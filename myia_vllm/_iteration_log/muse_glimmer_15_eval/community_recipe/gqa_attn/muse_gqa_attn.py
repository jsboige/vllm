"""[gqa_attn] GQA-packed paged attention for speculative-decode verify / DFlash-2 drafter queries.

FlashAttention-2 does not pack GQA heads for multi-token queries: on a k=7 verify step every one of the 16 query
heads of a KV head re-reads that KV head's cache (8 query rows padded to a 64-row tile), so a sliding-window
(2048) layer costs ~15 us at short context and ~67 us once the window is full, and a global layer at 128K ~3 ms.
FlashInfer packs the heads but plans its work split on the host from exact sequence lengths, which with spec
decode costs a GPU->CPU sync per step (the CPU can no longer run ahead, ~1-2 ms GPU idle per step).

This kernel packs all (query token, query head) rows that share a KV head into one tile (target: 8 tokens x 16
heads = 128 rows), so each KV tile is read once per m-tile; the KV range of each request is split into SPLITS
chunks computed on the GPU from the device seq_lens (no host plan, no sync; CUDA-graph capturable: fixed grid
for a given batch shape), and a second kernel merges the split partials (log-sum-exp weights, fp32).

Numerics follow FA2: QK^T in fp32 accumulation, scores * (scale * log2 e), exp2 online softmax in fp32,
P cast to the activation dtype for the PV MMA with fp32 accumulation, fp32 split partials. Only the tile /
split boundaries (summation order) differ from FA2.

Masks (same convention as vLLM's FA2 path, bottom-right aligned): query token t of a request with L keys and
nq queries sits at position p = L - nq + t; key j is visible iff j < L, (causal) j <= p, (window w) j >= p - w,
where w = sliding_window - 1 (FA2's window_size[0]). Non-causal windowed (DFlash-2 drafter): j >= p - w only
(FA2's symmetrized window (w, w) gives the same set since every key is < L <= p + nq).
"""

from __future__ import annotations

import os

import torch
import triton
import triton.language as tl

LOG2E = 1.4426950408889634


@triton.jit
def _tile(acc, m_i, l_i, q, K, V, bt_row, kh, start, end, prefix, qt,
          sk0, sk1, sk2, sv0, sv1, sv2, scale_log2,
          D: tl.constexpr, PAGE: tl.constexpr, BN: tl.constexpr,
          WINDOW: tl.constexpr, CAUSAL: tl.constexpr, MASKED: tl.constexpr):
    """One BN-key tile of the online softmax. MASKED=False: the tile lies inside [begin, end) and every key is
    visible to every row of the m-tile (no bounds / causal / window masks)."""
    d = tl.arange(0, D)
    ns = start + tl.arange(0, BN)
    if MASKED:
        valid = ns < end
        blk = tl.load(bt_row + ns // PAGE, mask=valid, other=0).to(tl.int64)
    else:
        blk = tl.load(bt_row + ns // PAGE).to(tl.int64)
    inside = ns % PAGE
    koff = blk[:, None] * sk0 + inside[:, None] * sk1 + kh * sk2 + d[None, :]
    voff = blk[:, None] * sv0 + inside[:, None] * sv1 + kh * sv2 + d[None, :]
    if MASKED:
        k = tl.load(K + koff, mask=valid[:, None], other=0.0)
    else:
        k = tl.load(K + koff)
    s = tl.dot(q, tl.trans(k)) * scale_log2
    if MASKED:
        vis = valid[None, :]
        if CAUSAL:
            vis = vis & (ns[None, :] <= (prefix + qt)[:, None])
        if WINDOW >= 0:
            vis = vis & (ns[None, :] >= (prefix + qt - WINDOW)[:, None])
        s = tl.where(vis, s, float("-inf"))
    m_new = tl.maximum(m_i, tl.max(s, 1))
    m_safe = tl.where(m_new == float("-inf"), 0.0, m_new)
    alpha = tl.exp2(m_i - m_safe)
    p = tl.exp2(s - m_safe[:, None])
    l_i = l_i * alpha + tl.sum(p, 1)
    if MASKED:
        v = tl.load(V + voff, mask=valid[:, None], other=0.0)
    else:
        v = tl.load(V + voff)
    acc = acc * alpha[:, None]
    acc = tl.dot(p.to(v.dtype), v, acc)
    return acc, m_new, l_i


@triton.jit
def _attn_range(q, K, V, bt_row, kh, begin, end, prefix, qt, t_first, t_last,
                sk0, sk1, sk2, sv0, sv1, sv2, scale_log2,
                BM: tl.constexpr, D: tl.constexpr, PAGE: tl.constexpr, BN: tl.constexpr,
                WINDOW: tl.constexpr, CAUSAL: tl.constexpr):
    """Online softmax of the m-tile's rows over keys [begin, end): masked edge tiles, unmasked middle tiles."""
    m_i = tl.full((BM,), float("-inf"), tl.float32)
    l_i = tl.zeros((BM,), tl.float32)
    acc = tl.zeros((BM, D), tl.float32)
    ntiles = tl.cdiv(tl.maximum(end - begin, 0), BN)
    # keys visible to every row of the m-tile: [u_lo, u_hi)
    u_lo = begin
    if WINDOW >= 0:
        u_lo = tl.maximum(begin, prefix + t_last - WINDOW)
    u_hi = end
    if CAUSAL:
        u_hi = tl.minimum(end, prefix + t_first + 1)
    i_a = tl.minimum(tl.cdiv(u_lo - begin, BN), ntiles)
    i_b = tl.maximum(i_a, tl.minimum(tl.maximum(u_hi - begin, 0) // BN, ntiles))
    for i in range(0, i_a):
        acc, m_i, l_i = _tile(acc, m_i, l_i, q, K, V, bt_row, kh, begin + i * BN, end, prefix, qt,
                              sk0, sk1, sk2, sv0, sv1, sv2, scale_log2, D, PAGE, BN, WINDOW, CAUSAL, True)
    for i in range(i_a, i_b):
        acc, m_i, l_i = _tile(acc, m_i, l_i, q, K, V, bt_row, kh, begin + i * BN, end, prefix, qt,
                              sk0, sk1, sk2, sv0, sv1, sv2, scale_log2, D, PAGE, BN, WINDOW, CAUSAL, False)
    for i in range(i_b, ntiles):
        acc, m_i, l_i = _tile(acc, m_i, l_i, q, K, V, bt_row, kh, begin + i * BN, end, prefix, qt,
                              sk0, sk1, sk2, sv0, sv1, sv2, scale_log2, D, PAGE, BN, WINDOW, CAUSAL, True)
    return acc, m_i, l_i


@triton.jit
def _rows(QSL, SEQ, T, seq, mb, kh, G: tl.constexpr, BM: tl.constexpr, WINDOW: tl.constexpr, CAUSAL: tl.constexpr):
    q0 = tl.load(QSL + seq)
    nq = tl.load(QSL + seq + 1) - q0
    nrows = nq * G
    L = tl.load(SEQ + seq)
    prefix = L - nq
    m = mb * BM + tl.arange(0, BM)
    qt = m // G
    row_ok = (m < nrows) & (q0 + qt < T)  # never touch rows beyond the T tokens passed in
    qh = kh * G + m % G
    # KV range of this m-tile (union over its rows)
    t_first = (mb * BM) // G
    t_last = (tl.minimum((mb + 1) * BM, nrows) - 1) // G
    lo = 0
    if WINDOW >= 0:
        lo = tl.maximum(prefix + t_first - WINDOW, 0)
    hi = L
    if CAUSAL:
        hi = tl.minimum(L, prefix + t_last + 1)
    return q0, nrows, prefix, row_ok, qt, qh, t_first, t_last, lo, hi


@triton.jit
def _gqa_stage(
    Q, K, V, BT, QSL, SEQ, PART, LSE, T,
    sq0, sq1, sk0, sk1, sk2, sv0, sv1, sv2, sbt,
    scale_log2,
    HQ: tl.constexpr, HK: tl.constexpr, D: tl.constexpr, PAGE: tl.constexpr,
    BM: tl.constexpr, BN: tl.constexpr, SPLITS: tl.constexpr, MIN_TILES: tl.constexpr,
    WINDOW: tl.constexpr, CAUSAL: tl.constexpr,
):
    item = tl.program_id(0)
    mb = tl.program_id(1)
    split = tl.program_id(2)
    seq = item // HK
    kh = item % HK
    G: tl.constexpr = HQ // HK
    q0, nrows, prefix, row_ok, qt, qh, t_first, t_last, lo, hi = _rows(QSL, SEQ, T, seq, mb, kh, G, BM, WINDOW, CAUSAL)
    if mb * BM >= nrows:
        return
    # split s covers keys [lo + s * seg, lo + (s + 1) * seg) (at least MIN_TILES tiles each, so short contexts use
    # few splits); an empty split only records lse = -inf, which the merge skips
    seg = tl.maximum(tl.cdiv(tl.maximum(hi - lo, 0), SPLITS * BN), MIN_TILES) * BN
    begin = lo + split * seg
    end = tl.minimum(begin + seg, hi)
    prow = ((q0 + qt).to(tl.int64) * HQ + qh) * SPLITS + split
    if begin >= end:
        tl.store(LSE + prow, tl.full((BM,), float("-inf"), tl.float32), mask=row_ok)
        return
    d = tl.arange(0, D)
    q = tl.load(Q + (q0 + qt)[:, None] * sq0 + qh[:, None] * sq1 + d[None, :], mask=row_ok[:, None], other=0.0)
    bt_row = BT + seq.to(tl.int64) * sbt
    acc, m_i, l_i = _attn_range(q, K, V, bt_row, kh, begin, end, prefix, qt, t_first, t_last,
                                sk0, sk1, sk2, sv0, sv1, sv2, scale_log2, BM, D, PAGE, BN, WINDOW, CAUSAL)
    o = acc / tl.where(l_i > 0.0, l_i, 1.0)[:, None]
    lse = m_i + tl.log2(l_i)  # -inf for a row that saw no visible key in this split
    tl.store(PART + prow[:, None] * D + d[None, :], o, mask=row_ok[:, None])
    tl.store(LSE + prow, lse, mask=row_ok)


@triton.jit
def _gqa_stage_direct(
    Q, K, V, BT, QSL, SEQ, OUT, T,
    sq0, sq1, so0, so1, sk0, sk1, sk2, sv0, sv1, sv2, sbt,
    scale_log2,
    HQ: tl.constexpr, HK: tl.constexpr, D: tl.constexpr, PAGE: tl.constexpr,
    BM: tl.constexpr, BN: tl.constexpr,
    WINDOW: tl.constexpr, CAUSAL: tl.constexpr,
):
    """SPLITS == 1: write the normalized output directly (no partials / merge)."""
    item = tl.program_id(0)
    mb = tl.program_id(1)
    seq = item // HK
    kh = item % HK
    G: tl.constexpr = HQ // HK
    q0, nrows, prefix, row_ok, qt, qh, t_first, t_last, lo, hi = _rows(QSL, SEQ, T, seq, mb, kh, G, BM, WINDOW, CAUSAL)
    if mb * BM >= nrows:
        return
    d = tl.arange(0, D)
    q = tl.load(Q + (q0 + qt)[:, None] * sq0 + qh[:, None] * sq1 + d[None, :], mask=row_ok[:, None], other=0.0)
    bt_row = BT + seq.to(tl.int64) * sbt
    acc, m_i, l_i = _attn_range(q, K, V, bt_row, kh, lo, hi, prefix, qt, t_first, t_last,
                                sk0, sk1, sk2, sv0, sv1, sv2, scale_log2, BM, D, PAGE, BN, WINDOW, CAUSAL)
    o = acc / tl.where(l_i > 0.0, l_i, 1.0)[:, None]
    tl.store(OUT + (q0 + qt)[:, None] * so0 + qh[:, None] * so1 + d[None, :], o.to(OUT.dtype.element_ty),
             mask=row_ok[:, None])


@triton.jit
def _gqa_reduce(
    PART, LSE, OUT, so0, so1,
    HQ: tl.constexpr, D: tl.constexpr, SPLITS: tl.constexpr, HB: tl.constexpr, SB: tl.constexpr,
):
    """One program per (query token, block of HB heads): merge SPLITS partials with log-sum-exp weights."""
    tok = tl.program_id(0)
    hb = tl.program_id(1)
    h = hb * HB + tl.arange(0, HB)
    s = tl.arange(0, SPLITS)
    d = tl.arange(0, D)
    prow = (tok.to(tl.int64) * HQ + h) * SPLITS  # [HB]
    lse = tl.load(LSE + prow[:, None] + s[None, :])  # [HB, SPLITS]
    mx = tl.max(lse, 1)
    mx_safe = tl.where(mx == float("-inf"), 0.0, mx)
    wsum = tl.sum(tl.exp2(lse - mx_safe[:, None]), 1)  # empty splits weigh 0
    o = tl.zeros((HB, D), tl.float32)
    for s0 in tl.static_range(0, SPLITS, SB):
        sb = s0 + tl.arange(0, SB)
        l_sb = tl.load(LSE + prow[:, None] + sb[None, :])  # [HB, SB]
        w = tl.exp2(l_sb - mx_safe[:, None])
        live = (l_sb > float("-inf"))[:, :, None]  # partials of empty splits are never written
        part = tl.load(PART + (prow[:, None, None] + sb[None, :, None]) * D + d[None, None, :], mask=live,
                       other=0.0)  # [HB, SB, D]
        o += tl.sum(part * w[:, :, None], 1)
    o = o / tl.where(wsum > 0.0, wsum, 1.0)[:, None]
    tl.store(OUT + tok * so0 + h[:, None] * so1 + d[None, :], o.to(OUT.dtype.element_ty))


# (BM, BN, SPLITS, num_warps, num_stages, MIN_TILES per split) per kind; tuned on RTX 3090 (see notes/attention.md).
#   "swa":   causal, sliding window (target SWA layers)
#   "draft": non-causal, sliding window (DFlash-2 drafter)
#   "full":  causal, no window (target global layers)
_DEFAULT_CFG = {
    "swa": (64, 32, 32, 4, 2, 1),
    "draft": (32, 32, 16, 4, 2, 1),
    "full": (128, 32, 64, 8, 2, 4),
}


def _env_cfg(kind: str):
    v = os.environ.get(f"MUSE_GQA_CFG_{kind.upper()}")
    if not v:
        return _DEFAULT_CFG[kind]
    t = tuple(int(x) for x in v.split(","))
    assert len(t) in (5, 6), v
    return t if len(t) == 6 else t + (1,)


_CFG = {k: _env_cfg(k) for k in _DEFAULT_CFG}


def kind_of(window_left: int, causal: bool) -> str:
    if window_left < 0:
        return "full"
    return "swa" if causal else "draft"


def gqa_paged_attention(
    q: torch.Tensor,  # [T, HQ, D] (dim stride 1)
    k_cache: torch.Tensor,  # [num_blocks, PAGE, HK, D] view (dim stride 1)
    v_cache: torch.Tensor,
    out: torch.Tensor,  # [T, HQ, D]
    query_start_loc: torch.Tensor,  # [B + 1] int32 (device)
    seq_lens: torch.Tensor,  # [B] int32 (device), keys incl. this step's queries
    block_table: torch.Tensor,  # [B, max_blocks] int32
    max_query_len: int,
    scale: float,
    window_left: int,  # -1 = none, else keys j >= p - window_left are visible
    causal: bool,
    cfg: tuple | None = None,
) -> torch.Tensor:
    T, HQ, D = q.shape
    _, PAGE, HK, _ = k_cache.shape
    B = seq_lens.shape[0]
    G = HQ // HK
    if cfg is None:
        cfg = _CFG[kind_of(window_left, causal)]
    BM, BN, SPLITS, nw, ns = cfg[:5]
    min_tiles = cfg[5] if len(cfg) > 5 else 1
    # SPLITS is tuned for one request of <= 16 tokens; with B requests, or a prefill of more tokens (more m-tiles), keep the
    # CTA count (and the fp32 partials) about constant
    SPLITS = max(1, SPLITS // max(triton.next_power_of_2(B), triton.next_power_of_2(triton.cdiv(max_query_len * G, 256))))
    m_tiles = triton.cdiv(max_query_len * G, BM)
    window = window_left if window_left >= 0 else -1
    if SPLITS == 1:
        _gqa_stage_direct[(B * HK, m_tiles)](
            q, k_cache, v_cache, block_table, query_start_loc, seq_lens, out, T,
            q.stride(0), q.stride(1), out.stride(0), out.stride(1),
            k_cache.stride(0), k_cache.stride(1), k_cache.stride(2),
            v_cache.stride(0), v_cache.stride(1), v_cache.stride(2), block_table.stride(0),
            scale * LOG2E,
            HQ=HQ, HK=HK, D=D, PAGE=PAGE, BM=BM, BN=BN, WINDOW=window, CAUSAL=causal,
            num_warps=nw, num_stages=ns,
        )
        return out
    part = torch.empty((T, HQ, SPLITS, D), dtype=torch.float32, device=q.device)
    lse = torch.empty((T, HQ, SPLITS), dtype=torch.float32, device=q.device)
    _gqa_stage[(B * HK, m_tiles, SPLITS)](
        q, k_cache, v_cache, block_table, query_start_loc, seq_lens, part, lse, T,
        q.stride(0), q.stride(1),
        k_cache.stride(0), k_cache.stride(1), k_cache.stride(2),
        v_cache.stride(0), v_cache.stride(1), v_cache.stride(2), block_table.stride(0),
        scale * LOG2E,
        HQ=HQ, HK=HK, D=D, PAGE=PAGE, BM=BM, BN=BN, SPLITS=SPLITS, MIN_TILES=min_tiles, WINDOW=window,
        CAUSAL=causal,
        num_warps=nw, num_stages=ns,
    )
    HB = 4 if HQ % 4 == 0 else 1
    SB = min(SPLITS, 16 // HB * 4)
    # Every one of the T query rows belongs to a request (nq >= 1), whose stage programs wrote all SPLITS
    # partials of the row (lse = -inf for an empty split; a zero-length padded request merges to 0).
    _gqa_reduce[(T, HQ // HB)](part, lse, out, out.stride(0), out.stride(1),
                               HQ=HQ, D=D, SPLITS=SPLITS, HB=HB, SB=SB, num_warps=4)
    return out


# ----------------------------------------------------------------------------------------------------------------
# vLLM integration: wraps FlashAttentionImpl.forward (installed by muse_gqa_hook when MUSE_GQA_ATTN=1). Batches whose
# longest query is <= MUSE_GQA_QMAX tokens (spec-decode verify, DFlash-2 drafter queries, plain decode; with QMAX=128 also
# prefills in CUDA graphs and pov's parts up to 128 rows) run the kernel above; everything else runs the stock FA2 path.
# The KV cache write (do_kv_cache_update) and the metadata builder are untouched.
# ----------------------------------------------------------------------------------------------------------------
_QMAX = int(os.environ.get("MUSE_GQA_QMAX", "16"))
_KINDS = set(os.environ.get("MUSE_GQA_KINDS", "swa,draft,full").split(","))
_LOGGED: set = set()


def _eligible(impl) -> str | None:
    """Kind of this FlashAttentionImpl layer if the kernel supports it, else None (checked once per layer)."""
    from vllm.v1.attention.backend import AttentionType

    sw = impl.sliding_window
    if not (impl.kv_cache_dtype == "auto" and impl.alibi_slopes is None and impl.sinks is None
            and not impl.logits_soft_cap and impl.attn_type == AttentionType.DECODER
            and impl.head_size in (64, 128, 256) and impl.num_heads % impl.num_kv_heads == 0
            and getattr(impl, "dcp_world_size", 1) == 1 and sw[1] in (0, -1)):
        return None
    return "window" if sw[0] >= 0 else "full"


def install(fa_module) -> None:
    from vllm.logger import init_logger

    logger = init_logger("vllm.muse_gqa_attn")
    Impl = fa_module.FlashAttentionImpl
    if getattr(Impl, "_muse_gqa_installed", False):
        return
    orig_forward = Impl.forward

    def forward(self, layer, query, key, value, kv_cache, attn_metadata, output, output_scale=None,
                output_block_scale=None):
        md = attn_metadata
        if md is not None and output_scale is None and output_block_scale is None and md.max_query_len <= _QMAX:
            wk = self.__dict__.get("_muse_gqa_kind", False)
            if wk is False:
                wk = self._muse_gqa_kind = _eligible(self)
            causal = md.causal
            if (wk is not None and type(causal) is bool and md.mm_prefix_query_range_tensor is None
                    and md.rswa_prefix_lens is None and md.dcp_context_kv_lens is None):
                window = self.sliding_window[0] if wk == "window" else -1
                kind = kind_of(window, causal)
                key_cache, value_cache = kv_cache.transpose(1, 2).split(self.head_size, dim=-1)
                if (kind in _KINDS and query.stride(-1) == 1 and output.stride(-1) == 1
                        and key_cache.stride(-1) == 1 and value_cache.stride(-1) == 1):
                    n = md.num_actual_tokens
                    key_ = (kind, self.num_heads, self.num_kv_heads, md.max_query_len)
                    if key_ not in _LOGGED:
                        _LOGGED.add(key_)
                        logger.info("[gqa_attn] %s layers: heads %d/%d, max_query_len %d, cfg %s, kv strides %s",
                                    kind, self.num_heads, self.num_kv_heads, md.max_query_len, _CFG[kind],
                                    tuple(key_cache.stride()))
                    gqa_paged_attention(query[:n], key_cache, value_cache, output[:n], md.query_start_loc,
                                        md.seq_lens, md.block_table, md.max_query_len, self.scale, window, causal)
                    return output
        return orig_forward(self, layer, query, key, value, kv_cache, attn_metadata, output, output_scale,
                            output_block_scale)

    Impl.forward = forward
    Impl._muse_gqa_installed = True
    logger.info("[gqa_attn] GQA-packed verify attention enabled for FlashAttention layers (kinds %s, "
                "max_query_len <= %d)", sorted(_KINDS), _QMAX)
