"""RTL templates and code generators for matched filter and KAN readout datapaths."""

import numpy as np

SAMPLE_IN_W = 14                     # ADC sample width (I and Q)


def clog2(v):
    v = int(v)
    return 1 if v <= 1 else int(np.ceil(np.log2(v)))


def sconst(v, w):
    """Signed SV literal of width w (negative values as -w'sdN; the most
    negative value, whose magnitude has no w-bit positive form, as hex)."""
    v = int(v)
    assert -(1 << (w - 1)) <= v < (1 << (w - 1)), f"{v} does not fit {w} bits signed"
    if v >= 0:
        return f"{w}'sd{v}"
    if v == -(1 << (w - 1)):
        return f"{w}'sh{1 << (w - 1):x}"
    return f"-{w}'sd{-v}"


def signed_bits(lo, hi):
    """Two's-complement width holding every integer in [lo, hi]."""
    lo, hi = int(lo), int(hi)
    w = 1
    while not (-(1 << (w - 1)) <= lo and hi <= (1 << (w - 1)) - 1):
        w += 1
    return w


def int_acc_width(PRE, spw):
    """Raw integrator accumulator width (14-s_m) + clog2(spw) (C2/C5)."""
    return (SAMPLE_IN_W - PRE) + clog2(spw)


def folded_acc_width(spw, sample_w, wmax, pmax):
    """Accumulator width: |sum x~ w'| + |preload| bound, + 2 guard bits."""
    bound = spw * (1 << (sample_w - 1)) * int(wmax) + int(pmax)
    return int(bound).bit_length() + 2


def write_weight_mem(path, wI, wQ, WW, header=()):
    """Interleaved I[0] Q[0] I[1] Q[1] ... two's-complement binary .mem
    ($readmemb), the layout emit_preproc_sv's weight memories expect."""
    wI = np.asarray(wI, dtype=np.int64)
    wQ = np.asarray(wQ, dtype=np.int64)
    assert len(wI) == len(wQ)
    lo, hi = -(1 << (WW - 1)), (1 << (WW - 1)) - 1
    assert wI.min() >= lo and wQ.min() >= lo and wI.max() <= hi and wQ.max() <= hi, \
        f"weights do not fit WEIGHT_W={WW}"
    mask = (1 << WW) - 1
    with open(path, "w") as f:
        for h in header:
            f.write(f"// {h}\n")
        if header:
            f.write("\n")
        for n in range(len(wI)):
            f.write(format(int(wI[n]) & mask, f"0{WW}b") + "\n")
            f.write(format(int(wQ[n]) & mask, f"0{WW}b") + "\n")



# ---------------------------------------------------------------------------
# Streaming preprocessor (one parameterized architecture)
# ---------------------------------------------------------------------------
def emit_preproc_sv(module, N, WINDOWS, PRE, mode, encoding,
                    POST=None,
                    WW=None, ACCW=None, mem_file=None,
                    b=None, preload_i=None, preload_q=None,
                    S2=None,
                    thr_i=None, thr_q=None,
                    window_stream=False, n_stream=None, use_dsp=True):
    """Streaming preprocessor, one parameterized architecture.

    mode      "mf" (weights, multiplier, weight ROM in LUTs) | "integrator" (none)
    encoding  "none"   -> per-window feature  (acc + x) >>> POST,
                          ACCW-POST bits (C1 / C2)
              "folded" -> per-window b-bit KAN code:
                 mf:         sat_[0,2^b-1]((acc + product) >>> S2), acc
                             preloaded per window with preload_{i,q}[w] (C4)
                 integrator: #{j : acc + x >= T[j,w]}, raw accumulator,
                             thr_{i,q}[w][j] non-decreasing (C5; equal = a skipped code)

    N is the number of samples per shot the stream carries; only
    WINDOWS * (N // WINDOWS) are consumed per shot (same as the extractors,
    which drop the tail), so callers stream exactly that many, unless
    n_stream is given: then each shot carries n_stream >= N_USED samples and
    the TAIL = n_stream - N_USED samples after the last window are consumed
    but not accumulated (multi-qubit tops: every qubit stream carries the
    same window even when N_F does not divide it). With no tail the emitted
    text is unchanged.

    ACCW defaults: mf -> required; integrator -> (14-PRE)+clog2(spw).
    window_stream: also expose each window's I/Q words as it closes
    (w_valid pulse + w_idx + w_out_i/q, registered on the same edge as the
    per-window output registers): the T2b streaming layer-0 interface.
    Returns the SystemVerilog text (module + weight-memory submodule).
    """
    assert mode in ("mf", "integrator"), mode
    assert encoding in ("none", "folded"), encoding
    spw = N // WINDOWS
    assert spw >= 1, (N, WINDOWS)
    n_used = spw * WINDOWS
    tail = 0 if n_stream is None else int(n_stream) - n_used
    assert tail >= 0, (n_stream, n_used)
    sample_w = SAMPLE_IN_W - PRE
    assert 1 <= sample_w <= SAMPLE_IN_W, PRE
    addr_w = clog2(n_used)
    win_w = clog2(WINDOWS)
    smp_w = clog2(spw)
    is_mf = mode == "mf"
    folded = encoding == "folded"

    if ACCW is None:
        assert not is_mf, "mf modes need an explicit ACCW"
        ACCW = int_acc_width(PRE, spw)
    if is_mf:
        assert WW is not None and mem_file, "mf modes need WW and mem_file"
        assert ACCW >= sample_w + WW, "accumulator narrower than one product"
    else:
        assert ACCW >= sample_w

    cls = {("mf", "none"): "C1", ("integrator", "none"): "C2",
           ("mf", "folded"): "C4", ("integrator", "folded"): "C5"}[(mode, encoding)]

    # ---- per-variant capture expression, output width, constants ----
    consts = []
    funcs = ""
    acc_reset_i = acc_reset_q = "'0"
    acc_next_block = ""
    if not folded:
        assert POST is not None and 0 <= POST < ACCW
        outw = ACCW - POST
        cap_i = f"OUT_W'(acc_fin_i >>> {POST})"
        cap_q = f"OUT_W'(acc_fin_q >>> {POST})"
        out_desc = f"feature = (acc + x) >>> {POST}, {outw}b signed"
        acc_after_close = ("'0", "'0")
    elif is_mf:                                   # C4
        assert b is not None and S2 is not None
        assert preload_i is not None and preload_q is not None
        assert len(preload_i) == WINDOWS and len(preload_q) == WINDOWS
        cmax = (1 << b) - 1
        outw = b
        for w in range(WINDOWS):
            for ch, pl in (("I", preload_i), ("Q", preload_q)):
                assert -(1 << (ACCW - 1)) <= int(pl[w]) < (1 << (ACCW - 1)), \
                    "preload does not fit ACCW"
                consts.append(f"    localparam logic signed [ACC_W-1:0] P_{ch}{w} = "
                              f"{sconst(int(pl[w]), ACCW)};")
        funcs = f"""
    function automatic logic [OUT_W-1:0] sat_code(input logic signed [ACC_W-1:0] v);
        if (v < 0) sat_code = '0;
        else if (v > {cmax}) sat_code = OUT_W'({cmax});
        else sat_code = v[OUT_W-1:0];
    endfunction
"""
        cap_i = f"sat_code(acc_fin_i >>> {S2})"
        cap_q = f"sat_code(acc_fin_q >>> {S2})"
        out_desc = f"code = sat_[0,{cmax}]((acc + x*w') >>> {S2}), {b}b"
        acc_reset_i, acc_reset_q = "P_I0", "P_Q0"
        case_pre = "\n".join(
            f"            {w}: begin acc_next_i = P_I{(w + 1) % WINDOWS}; "
            f"acc_next_q = P_Q{(w + 1) % WINDOWS}; end"
            for w in range(WINDOWS))
        acc_next_block = f"""
    // preload of the window that starts after the current one closes
    logic signed [ACC_W-1:0] acc_next_i, acc_next_q;
    always_comb begin
        acc_next_i = P_I0;
        acc_next_q = P_Q0;
        case (window_cnt)
{case_pre}
            default: ;
        endcase
    end
"""
        acc_after_close = ("acc_next_i", "acc_next_q")
    else:                                         # C5
        assert b is not None and thr_i is not None and thr_q is not None
        n_thr = (1 << b) - 1
        outw = b
        thr = {"I": np.asarray(thr_i, dtype=np.int64),
               "Q": np.asarray(thr_q, dtype=np.int64)}
        for ch in ("I", "Q"):
            assert thr[ch].shape == (WINDOWS, n_thr), \
                f"thr_{ch.lower()} must be (WINDOWS, 2^b-1) = {(WINDOWS, n_thr)}"
            assert (np.diff(thr[ch], axis=1) >= 0).all(), \
                "C5 constants must be non-decreasing per window (equal ones = a skipped code)"
        # comparator width: the accumulator's, widened only if a constant
        # lies outside the accumulator's range (keeps semantics exact)
        allT = np.concatenate([thr["I"].ravel(), thr["Q"].ravel()])
        CMPW = max(ACCW, signed_bits(allT.min(), allT.max()))
        cmp_w_note = "" if CMPW == ACCW else \
            f" (widened to {CMPW}b: a constant lies outside the accumulator range)"
        for ch in ("I", "Q"):
            for j in range(n_thr):
                consts.append(f"    logic signed [CMP_W-1:0] thr_{ch.lower()}_{j};")
            consts.append("    always_comb begin")
            for j in range(n_thr):
                consts.append(f"        thr_{ch.lower()}_{j} = "
                              f"{sconst(int(thr[ch][0, j]), CMPW)};")
            consts.append("        case (window_cnt)")
            for w in range(WINDOWS):
                body = " ".join(f"thr_{ch.lower()}_{j} = {sconst(int(thr[ch][w, j]), CMPW)};"
                                for j in range(n_thr))
                consts.append(f"            {w}: begin {body} end")
            consts.append("            default: ;")
            consts.append("        endcase")
            consts.append("    end")
        ge_i = "\n".join(f"    assign ge_i[{j}] = (cmp_i >= thr_i_{j});" for j in range(n_thr))
        ge_q = "\n".join(f"    assign ge_q[{j}] = (cmp_q >= thr_q_{j});" for j in range(n_thr))
        funcs = f"""
    // comparator bank (Step 7): raw accumulator vs the closing window's
    // constants T[j,w] = t[j,w] << s_n; code = popcount of the matches{cmp_w_note}
    logic signed [CMP_W-1:0] cmp_i, cmp_q;
    assign cmp_i = CMP_W'(acc_fin_i);
    assign cmp_q = CMP_W'(acc_fin_q);
    logic [{n_thr-1}:0] ge_i, ge_q;
{ge_i}
{ge_q}
    function automatic logic [OUT_W-1:0] popcount(input logic [{n_thr-1}:0] v);
        logic [OUT_W-1:0] c;
        c = '0;
        for (int j = 0; j < {n_thr}; j = j + 1) c = c + OUT_W'(v[j]);
        return c;
    endfunction
"""
        cap_i = "popcount(ge_i)"
        cap_q = "popcount(ge_q)"
        out_desc = f"code = #{{j : acc >= T[j,w]}}, {b}b ({n_thr} constants/window, raw acc)"
        acc_after_close = ("'0", "'0")

    total_out = outw * 2 * WINDOWS
    if window_stream:
        ws_ports = (f",\n    output logic        w_valid,          // a window closed this edge"
                    f"\n    output logic [{win_w-1}:0]  w_idx,"
                    f"\n    output logic [{outw-1}:0] w_out_i, w_out_q")
        ws_reset = "            w_valid <= 1'b0; w_idx <= '0; w_out_i <= '0; w_out_q <= '0;\n"
        ws_default = "            w_valid <= 1'b0;\n"
        ws_capture = (f"                    w_valid <= 1'b1; w_idx <= window_cnt;\n"
                      f"                    w_out_i <= {cap_i}; w_out_q <= {cap_q};\n")
    else:
        ws_ports = ws_reset = ws_default = ws_capture = ""
    out_regs = "\n".join(
        f"    logic [OUT_W-1:0] out_i_{w}, out_q_{w};" for w in range(WINDOWS))
    case_close = "\n".join(
        f"                    {w}: begin out_i_{w} <= {cap_i}; "
        f"out_q_{w} <= {cap_q}; end" for w in range(WINDOWS))
    concat = ",\n        ".join(
        [f"out_q_{w}" for w in reversed(range(WINDOWS))] +
        [f"out_i_{w}" for w in reversed(range(WINDOWS))])
    reset_outs = "\n".join(
        f"            out_i_{w} <= '0; out_q_{w} <= '0;" for w in range(WINDOWS))

    # USE_DSP: force each sample x weight multiply into a DSP48E2. On the
    # PRODUCT signals only: a module-level attribute is ignored by Vivado and
    # an instance-level one pulls the accumulator adders in too. Synthesis
    # attribute only: simulation and values are unchanged.
    dsp_attr = '    (* use_dsp = "yes" *)\n' if use_dsp else ""
    if is_mf:
        fetch = f"""
    // weight fetch: read address = index of the next sample, so w[k] meets sample k with or without gaps
    logic [ADDR_W-1:0] addr_cnt, addr_inc, addr;
    assign addr_inc = (addr_cnt == ADDR_W'(N_USED - 1)) ? '0 : addr_cnt + 1'b1;
    assign addr     = {"(consume && !in_tail)" if tail else "consume"} ? addr_inc : addr_cnt;

    logic signed [WEIGHT_W-1:0] weight_i, weight_q;
    {module}_weight_mem #(
        .DEPTH(N_USED), .W(WEIGHT_W), .ADDR_W(ADDR_W),
        .MEM_FILE("{mem_file}"), .STRIDE_OFFSET(0)
    ) u_mem_i (.clk(clk), .addr(addr), .rdata(weight_i));
    {module}_weight_mem #(
        .DEPTH(N_USED), .W(WEIGHT_W), .ADDR_W(ADDR_W),
        .MEM_FILE("{mem_file}"), .STRIDE_OFFSET(1)
    ) u_mem_q (.clk(clk), .addr(addr), .rdata(weight_q));

    // ---- MAC: the bus sample pairs with the registered weight, same cycle ----
{dsp_attr}    logic signed [SAMPLE_W+WEIGHT_W-1:0] product_i, product_q;
    assign product_i = shifted_i * weight_i;
    assign product_q = shifted_q * weight_q;
    logic signed [ACC_W-1:0] acc_fin_i, acc_fin_q;   // acc incl. this sample
    assign acc_fin_i = acc_i + ACC_W'(product_i);
    assign acc_fin_q = acc_q + ACC_W'(product_q);
"""
        addr_reset = "            addr_cnt   <= '0;\n"
        addr_params = (f"    localparam int N_USED   = N;\n"
                       f"    localparam int ADDR_W   = {addr_w};\n")
        addr_step = "                addr_cnt <= addr_inc;\n"
        params_extra = f"    parameter int WEIGHT_W = {WW},\n"
        mem_module = f"""

module {module}_weight_mem #(
    parameter int DEPTH          = {n_used},
    parameter int W              = {WW},
    parameter int ADDR_W         = {addr_w},
    parameter int STRIDE_OFFSET  = 0,
    parameter     MEM_FILE       = ""
)(
    input  logic                  clk,
    input  logic [ADDR_W-1:0]     addr,
    output logic signed [W-1:0]   rdata
);
    // distributed (LUT) ROM, no BRAM
    (* ram_style = "distributed" *)
    logic signed [W-1:0] mem [0:2*DEPTH-1];

    initial begin
        if (MEM_FILE != "") $readmemb(MEM_FILE, mem);
        else for (int k = 0; k < 2*DEPTH; k = k + 1) mem[k] = '0;
    end

    // interleaved I/Q words: entry 2*addr + STRIDE_OFFSET
    localparam logic OFF_BIT = (STRIDE_OFFSET != 0);
    logic signed [W-1:0] rdata_reg;
    always_ff @(posedge clk) begin
        rdata_reg <= mem[{{addr, OFF_BIT}}];
    end
    assign rdata = rdata_reg;
endmodule
"""
    else:
        fetch = """
    // ---- accumulate the shifted sample directly (no weights, no multiplier,
    //      no memory, no address logic) ----
    logic signed [ACC_W-1:0] acc_fin_i, acc_fin_q;   // acc incl. this sample
    assign acc_fin_i = acc_i + ACC_W'(shifted_i);
    assign acc_fin_q = acc_q + ACC_W'(shifted_q);
"""
        addr_reset = ""
        addr_params = ""
        addr_step = ""
        params_extra = ""
        mem_module = ""

    if tail:
        tw = clog2(tail)
        tail_decl = (f"    // tail: the {tail} sample(s) after the last window are consumed, not accumulated\n"
                     f"    localparam int TAIL = {tail};\n"
                     f"    logic in_tail;\n    logic [{tw-1}:0] tail_cnt;\n")
        tail_reset = "            in_tail       <= 1'b0;\n            tail_cnt      <= '0;\n"
        tail_branch = (f"            if (consume && in_tail) begin\n"
                       f"                if (tail_cnt == {tw}'(TAIL - 1)) begin tail_cnt <= '0; in_tail <= 1'b0; end\n"
                       f"                else tail_cnt <= tail_cnt + 1'b1;\n"
                       f"            end else ")
        last_win_set = "if (last_win) begin m_axis_tvalid <= 1'b1; in_tail <= 1'b1; end"
    else:
        tail_decl = tail_reset = tail_branch = ""
        last_win_set = "if (last_win) m_axis_tvalid <= 1'b1;"

    cmpw_param = ""
    if cls == "C5":
        cmpw_param = f"    localparam int CMP_W    = {CMPW};\n"

    return f"""// {'Matched filter' if is_mf else 'Integrator'} ({encoding}): {WINDOWS} window(s) x {spw} samples{f" + {tail}-sample tail (not accumulated)" if tail else ""}, pre-shift >>> {PRE}.
// Per window: {out_desc}. Output valid the cycle after the last sample.
`timescale 1ns/1ps

module {module} #(
    parameter int N        = {n_used},     // samples per shot = WINDOWS * SPW
    parameter int WINDOWS  = {WINDOWS},
    parameter int PRE      = {PRE},
{params_extra}    parameter int ACC_W    = {ACCW}
)(
    input  logic        clk,
    input  logic        reset_n,
    input  logic [31:0] s_axis_tdata,     // I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,
    output logic [{total_out-1}:0] m_axis_tdata,  // {{Q{WINDOWS-1}..Q0, I{WINDOWS-1}..I0}}, {outw}b each
    output logic        m_axis_tvalid,
    input  logic        m_axis_tready{ws_ports}
);
    localparam int SPW      = N / WINDOWS;
    localparam int SAMPLE_W = {sample_w};
    localparam int OUT_W    = {outw};
{addr_params}{cmpw_param}
    logic signed [13:0] raw_i, raw_q;
    logic signed [SAMPLE_W-1:0] shifted_i, shifted_q;
    assign raw_i = s_axis_tdata[13:0];
    assign raw_q = s_axis_tdata[31:18];
    assign shifted_i = SAMPLE_W'(raw_i >>> PRE);
    assign shifted_q = SAMPLE_W'(raw_q >>> PRE);

    assign s_axis_tready = ~m_axis_tvalid | m_axis_tready;
    logic consume;
    assign consume = s_axis_tvalid && s_axis_tready;

    // ---- window bookkeeping ----
    logic [{smp_w-1}:0] sample_cnt;
    logic [{win_w-1}:0] window_cnt;
    logic last_smp, last_win;
    assign last_smp = (sample_cnt == {smp_w}'(SPW - 1));
    assign last_win = (window_cnt == {win_w}'(WINDOWS - 1));
{tail_decl}
    logic signed [ACC_W-1:0] acc_i, acc_q;
{fetch}
{chr(10).join(consts)}
{funcs}{acc_next_block}
{out_regs}

    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
{addr_reset}{tail_reset}            sample_cnt    <= '0;
            window_cnt    <= '0;
            acc_i         <= {acc_reset_i};
            acc_q         <= {acc_reset_q};
            m_axis_tvalid <= 1'b0;
{reset_outs}
{ws_reset}        end else begin
{ws_default}            if (m_axis_tvalid && m_axis_tready) m_axis_tvalid <= 1'b0;
{tail_branch}{"" if tail else "            "}if (consume) begin
{addr_step}                if (last_smp) begin
                    // window closes on this sample's consume edge
{ws_capture}                    case (window_cnt)
{case_close}
                        default: ;
                    endcase
                    acc_i      <= {acc_after_close[0]};
                    acc_q      <= {acc_after_close[1]};
                    sample_cnt <= '0;
                    window_cnt <= last_win ? '0 : window_cnt + 1'b1;
                    {last_win_set}
                end else begin
                    acc_i      <= acc_fin_i;
                    acc_q      <= acc_fin_q;
                    sample_cnt <= sample_cnt + 1'b1;
                end
            end
        end
    end

    assign m_axis_tdata = {{
        {concat}
    }};
endmodule{mem_module}
"""


# ---------------------------------------------------------------------------
# KANELE KAN core: latency accounting + emission options
# ---------------------------------------------------------------------------
def kan_layer_depth(max_fan_in, n_add):
    """Registered adder-tree depth of one KAN layer: the EXACT expression
    KANELE's write_kan_core uses (float log; a 1-input layer still gets one
    registered stage), so the count matches the emitted RTL."""
    from math import ceil, log
    return ceil(log(max_fan_in, n_add)) if max_fan_in > 1 else 1


def kan_latency(max_fan_ins, n_add=2, rom_latency=1):
    """Cycles from KAN input to output: per layer the edge-ROM read
    (rom_latency) + its adder tree, plus one inter-layer register between
    consecutive layers. max_fan_ins: per layer, max active edges into one
    output channel."""
    return (sum(rom_latency + kan_layer_depth(m, n_add) for m in max_fan_ins)
            + len(max_fan_ins) - 1)


def set_kan_rom_latency(fw_dir, rom_latency):
    """Edge-ROM read latency option: KANELE's LUT_<i> entities expose the
    xpm_memory_sprom READ_LATENCY as a generic (default 1) that KAN.vhd never
    overrides. rom_latency=0 sets READ_LATENCY=>0 on every edge-ROM instance
    (distributed memory supports a combinational read: the read folds into
    the first adder stage, -1 cycle per layer). Returns the instance count."""
    import os
    import re
    assert rom_latency in (0, 1), rom_latency
    p = os.path.join(fw_dir, "src", "KAN.vhd")
    s = open(p).read()
    pat = re.compile(r'generic map \(MEMFILE=>"(lut_\d+_\d+_\d+\.mem)"\)')
    n = len(pat.findall(s))
    assert n > 0, "no edge-ROM instances found in KAN.vhd"
    if rom_latency == 0:
        s, m = pat.subn(r'generic map (MEMFILE=>"\1", READ_LATENCY=>0)', s)
        assert m == n
        open(p, "w").write(s)
    return n


def set_kan_output_sat_register(fw_dir):
    """OUTPUT-layer register AFTER saturation. KANELE registers each output
    neuron's last adder stage (`sum_L_k <= EXPR;` in the adder_tree process) and clamps it
    combinationally after the register (`output(k) <= saturate(sum_L_k, W);`),
    so the clamp and its fanout sit on the path into the argmax. Hidden layers
    already register AFTER the clamp (out_layer<i>_reg); this makes the output
    layer do the same WITHOUT an extra cycle: the last stage becomes
    `osat_L_k <= saturate(EXPR, W);` (registered 6-bit value) and the port is
    `output(k) <= osat_L_k;`. Same latency, same values (saturate commutes with
    the register), verified by rtl/sim/run_ghdl_kan.sh at the unchanged
    manifest latency. Channels with no active inputs are untouched.
    Returns the number of output channels patched."""
    import os
    import re
    p = os.path.join(fw_dir, "src", "KAN.vhd")
    s = open(p).read()
    outs = re.findall(r"^\s*output\((\d+)\) <= saturate\((sum_(\d+)_(\d+)), (\d+)\);\s*$", s, re.M)
    assert outs, "no saturated output assignments in KAN.vhd"
    n = 0
    for k, sig, L, kk, W in outs:
        assert k == kk, (k, kk)
        # the registered last adder stage (inside the adder_tree process)
        pat_sum = re.compile(rf"^(\s*){sig} <= (.+);\s*$", re.M)
        hits = pat_sum.findall(s)
        assert len(hits) == 1, (sig, len(hits))
        s = pat_sum.sub(lambda m: f"{m.group(1)}osat_{L}_{k} <= saturate({m.group(2)}, {W});", s)
        s, c1 = re.subn(rf"^(\s*)output\({k}\) <= saturate\({sig}, {W}\);\s*$",
                        rf"\1output({k}) <= osat_{L}_{k};", s, flags=re.M)
        s, c2 = re.subn(rf"^(\s*)signal {sig} : (sum_t_{L}_{k});\s*$",
                        rf"\1signal {sig} : \2;\n\1signal osat_{L}_{k} : output_t;", s, flags=re.M)
        assert c1 == 1 and c2 == 1, (sig, c1, c2)
        n += 1
    open(p, "w").write(s)
    return n


# ---------------------------------------------------------------------------
# Full-chain top (KANELE VHDL core wrapped for mixed-language use)
# ---------------------------------------------------------------------------
def emit_kan_flat_vhd():
    """Flat-port VHDL wrapper around the KANELE KAN entity."""
    return """-- Auto-generated: flat-port wrapper around the KANELE KAN entity,
-- for mixed-language (SV top) instantiation.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.PkgKAN.all;

entity kan_flat is
  port (
    clk        : in  std_logic;
    en         : in  std_logic := '1';
    codes_flat : in  std_logic_vector(N_INPUT*INPUT_WIDTH-1 downto 0);
    out_flat   : out std_logic_vector(N_OUTPUT*OUTPUT_WIDTH-1 downto 0)
  );
end entity;

architecture rtl of kan_flat is
  signal din  : input_vec_t;
  signal dout : output_vec_t;
begin
  g_in : for j in 0 to N_INPUT-1 generate
    din(j) <= unsigned(codes_flat((j+1)*INPUT_WIDTH-1 downto j*INPUT_WIDTH));
  end generate;
  kan_i : entity work.KAN port map (clk => clk, en => en, input => din, output => dout);
  g_out : for k in 0 to N_OUTPUT-1 generate
    out_flat((k+1)*OUTPUT_WIDTH-1 downto k*OUTPUT_WIDTH) <= std_logic_vector(dout(k));
  end generate;
end architecture;
"""


def argmax_latency(n_classes, levels_per_stage):
    """Cycles of emit_argmax_sv: 0 when fully combinational (levels_per_stage
    0), else one register per levels_per_stage comparator levels, rounded up
    (the last level is always registered)."""
    levels = max(1, (int(n_classes) - 1).bit_length())
    return 0 if levels_per_stage == 0 else -(-levels // int(levels_per_stage))


def emit_argmax_sv(n_classes, width, levels_per_stage, module="argmax_tree", signed=True):
    """N-class argmax: a comparator tree over (value, index) pairs. At each level adjacent pairs reduce and the right
    one wins only if STRICTLY greater, so ties go to the lower index (numpy
    argmax semantics, identical to the 2-class tops' out1 > out0). Classes
    are padded to a power of two with the most negative value. A register
    after every levels_per_stage levels (and after the last level);
    levels_per_stage 0 = fully combinational. in_valid is delayed to match.
    Ports: in_flat[c*W +: W] = class c score; out_idx = argmax index."""
    C, W, L = int(n_classes), int(width), int(levels_per_stage)
    levels = max(1, (C - 1).bit_length())
    P = 1 << levels
    lat = argmax_latency(C, L)
    sg = "signed " if signed else ""
    minv = "{1'b1, {(W-1){1'b0}}}" if signed else "'0"
    load = "$signed(in_flat[i*W +: W])" if signed else "in_flat[i*W +: W]"
    reg_levels = set() if L == 0 else {k for k in range(1, levels + 1)
                                       if k % L == 0 or k == levels}
    out = [
        f"// {C}-class argmax, {W}-bit {'signed' if signed else 'unsigned'} scores, latency {lat} cycle(s); "
        "ties go to the lower class index.",
        f"module {module} #(",
        f"    parameter int C = {C},",
        f"    parameter int W = {W},",
        f"    parameter int IW = {levels}",
        ")(",
        "    input  logic               clk,",
        "    input  logic               reset_n,",
        "    input  logic               in_valid,",
        "    input  logic [C*W-1:0]     in_flat,",
        "    output logic               out_valid,",
        "    output logic [IW-1:0]      out_idx",
        ");",
    ] + ([f"    localparam int LATENCY = {lat};"] if lat else []) + [
        f"    logic {sg}[W-1:0] v0 [{P}];",
        f"    logic [IW-1:0] x0 [{P}];",
        "    always_comb begin",
        f"        for (int i = 0; i < {P}; i++) begin",
        f"            v0[i] = (i < C) ? {load} : {minv};",
        "            x0[i] = IW'(i);",
        "        end",
        "    end",
    ]
    for k in range(1, levels + 1):
        n = P >> k
        a = "<=" if k in reg_levels else "="
        last = k == levels          # the last level needs only the index, not the max
        take_b = (f"                v{k}[i] {a} v{k-1}[2*i+1]; " if not last else "                ") \
            + f"x{k}[i] {a} x{k-1}[2*i+1];"
        take_a = (f"                v{k}[i] {a} v{k-1}[2*i]; " if not last else "                ") \
            + f"x{k}[i] {a} x{k-1}[2*i];"
        out += ([f"    logic {sg}[W-1:0] v{k} [{n}];"] if not last else []) + [
                f"    logic [IW-1:0] x{k} [{n}];",
                "    always_ff @(posedge clk) begin" if k in reg_levels else "    always_comb begin",
                f"        for (int i = 0; i < {n}; i++) begin",
                f"            if (v{k-1}[2*i+1] > v{k-1}[2*i]) begin",
                take_b,
                "            end else begin",
                take_a,
                "            end",
                "        end",
                "    end"]
    out.append(f"    assign out_idx = x{levels}[0];")
    if lat == 0:            # interface kept uniform; clk / reset_n unused here
        out += ["    /* verilator lint_off UNUSED */",
                "    logic unused_ok;",
                "    assign unused_ok = clk ^ reset_n;",
                "    /* verilator lint_on UNUSED */",
                "    assign out_valid = in_valid;"]
    else:
        out += ["    logic [LATENCY-1:0] vpipe;",
                "    always_ff @(posedge clk or negedge reset_n) begin",
                "        if (!reset_n) vpipe <= '0;",
                "        else          vpipe <= {vpipe[LATENCY-2:0], in_valid};" if lat > 1 else
                "        else          vpipe <= in_valid;",
                "    end",
                "    assign out_valid = vpipe[LATENCY-1];"]
    out.append("endmodule")
    return "\n".join(out) + "\n"


def emit_top_readout_mq_sv(preprocs, b, n_classes, out_bw, kan_lat, argmax_module, argmax_lat,
                           top="top_readout_mq"):
    """Multi-qubit folded full-chain top.

    preprocs: list of dicts {module, stream, n_codes} in the KAN's feature
    order (stream = which qubit's I/Q input feeds it; a qubit with RMF has two
    preprocessors on the same stream). Every preprocessor is a folded one
    (emit_preproc_sv(..., encoding="folded")): it emits its b-bit KAN codes
    on m_axis_tvalid and HOLDS them until its next shot completes.

    Streams arrive concurrently. The join fires in the
    cycle the LAST preprocessor's codes latch (0 extra cycles): each
    preprocessor's done flag is set by its valid pulse and all flags clear
    on fire. Assumption, documented: no stream completes shot s+1 before
    every stream has completed shot s (bounded skew, common trigger).
    Then kan_flat (VHDL) -> argmax_module (emit_argmax_sv, argmax_lat
    cycles). Decision latency after the last sample of the slowest stream =
    1 (code latch) + kan_lat + argmax_lat (cost model formula)."""
    streams = sorted({p["stream"] for p in preprocs})
    F = sum(int(p["n_codes"]) for p in preprocs)
    IW = max(1, (int(n_classes) - 1).bit_length())
    P = len(preprocs)
    ports = []
    for s in streams:
        ports += [f"    input  logic [31:0] s_axis_tdata_{s},   // qubit stream {s}: I=[13:0], Q=[31:18]",
                  f"    input  logic        s_axis_tvalid_{s},",
                  f"    output logic        s_axis_tready_{s},"]
    body, off = [], 0
    for j, p in enumerate(preprocs):
        n = int(p["n_codes"]) * int(b)
        body += [f"    logic [{n-1}:0] codes_{j};",
                 f"    logic              cv_{j}, rdy_{j};",
                 # keep each matched filter's boundary: flattened, synthesis optimizes across
                 # MF -> KAN and the MFs grow ~15-20 % over their standalone size (the MF
                 # predictor's basis); kept, they match it.
                 f"    (* keep_hierarchy = \"yes\" *)",
                 f"    {p['module']} u_p{j} (",
                 f"        .clk(clk), .reset_n(reset_n),",
                 f"        .s_axis_tdata(s_axis_tdata_{p['stream']}), .s_axis_tvalid(s_axis_tvalid_{p['stream']}),",
                 f"        .s_axis_tready(rdy_{j}),",
                 f"        .m_axis_tdata(codes_{j}), .m_axis_tvalid(cv_{j}), .m_axis_tready(1'b1));",
                 f"    assign codes_all[{off + n - 1}:{off}] = codes_{j};",
                 f"    assign cv_all[{j}] = cv_{j};"]
        off += n
    for s in streams:
        rs = " & ".join(f"rdy_{j}" for j, p in enumerate(preprocs) if p["stream"] == s)
        body.append(f"    assign s_axis_tready_{s} = {rs};")
    kv = ("    assign argmax_in_valid = fire;" if kan_lat == 0 else
          f"""    logic [{kan_lat-1}:0] kvpipe;               // fire -> KAN output valid
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) kvpipe <= '0;
        else          kvpipe <= {"{kvpipe[" + str(kan_lat - 2) + ":0], fire}" if kan_lat > 1 else "fire"};
    end
    assign argmax_in_valid = kvpipe[{kan_lat-1}];""")
    return f"""// Readout chain: {len(streams)} qubit stream(s) -> {P} preprocessor(s) ({F} codes x {b} bits) -> KAN -> {n_classes}-class argmax.
// Decision latency: 1 + {kan_lat} + {argmax_lat} = {1 + kan_lat + argmax_lat} cycles after the slowest stream's last sample.
`timescale 1ns/1ps
module {top} (
    input  logic        clk,
    input  logic        reset_n,
{chr(10).join(ports)}
    output logic [{IW-1}:0] state,          // joint class index (compact joint label)
    output logic        state_valid,
    output logic [{n_classes*out_bw-1}:0] kan_out_flat
);
    logic [{F*b-1}:0] codes_all;
    logic [{P-1}:0]   cv_all;
{chr(10).join(body)}

    // join: fire in the cycle the last preprocessor's codes latch
    logic [{P-1}:0] done;
    logic           fire;
    assign fire = &(done | cv_all);
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n)  done <= '0;
        else if (fire) done <= '0;
        else           done <= done | cv_all;
    end

    kan_flat u_kan (.clk(clk), .en(1'b1), .codes_flat(codes_all), .out_flat(kan_out_flat));

    logic argmax_in_valid;
{kv}
    {argmax_module} u_argmax (.clk(clk), .reset_n(reset_n), .in_valid(argmax_in_valid),
                        .in_flat(kan_out_flat), .out_valid(state_valid), .out_idx(state));
endmodule
"""

# Samples per shot as the readout delivers them in each dataset (the recorded
# trace): Fermilab/QICK 770 bins (0528_X_*_0_770.npy), Lienhard 1000 samples
# (DRaw_C_*_v0.hdf5). The default TRACE_LEN of the gated wrappers.
TRACE_LEN_BY_DATASET = {"fermilab": 770, "lienhard": 1000}


def emit_window_gate_sv(win_start, win_len, module="win_gate"):
    """The acquisition-window gate. The readout streams whole traces (the
    samples come straight from the ADC / down-converter), or a continuous
    stream framed by a trigger, so the trained window is cut here, in front of
    the preprocessors: the gate passes only samples [WIN_START, WIN_START +
    WIN_LEN) of every shot and drops every other sample. WIN_START / WIN_LEN
    are baked in (the folded MF weights assume that window); TRACE_LEN stays a
    parameter (deployment-specific).

    No cycle is added and the decision latency stays the inner top's, counted
    from the last window sample. The window compare is kept off the beat ->
    matched-filter fanout path: `in_win_q` = "the next beat, if it is not a
    shot start, is in the window" is registered together with the sample
    counter, and pass = beat && (start ? <sample 0 in window: a constant> :
    in_win_q), one LUT from registers and ports."""
    win_start, win_len = int(win_start), int(win_len)
    assert win_start >= 0 and win_len >= 1
    win_end = win_start + win_len
    in0 = int(win_start == 0)                     # is sample 0 inside the window (constant)
    nlo = "(nxt_d >= CW'(WIN_START)) && " if win_start > 0 else ""
    return f"""// Acquisition-window gate: passes samples [{win_start}, {win_end}) of each shot.
// A shot starts after reset (TRACE_LEN > 0), on shot_start, or every TRACE_LEN beats;
// TRACE_LEN = 0 frames by shot_start only.
`timescale 1ns/1ps
module {module} #(
    parameter int TRACE_LEN = 0
) (
    input  logic clk,
    input  logic reset_n,
    input  logic beat,          // tvalid & tready
    input  logic shot_start,
    output logic pass
);
    localparam int WIN_START = {win_start};
    localparam int WIN_END   = {win_end};
    localparam int TOP       = (TRACE_LEN > WIN_END) ? TRACE_LEN : WIN_END;
    localparam int CW        = $clog2(TOP + 1);
    logic [CW-1:0] nxt;         // index of the next beat
    logic          in_win_q;    // nxt is inside the window
    logic          pend;        // shot_start seen without a beat
    logic          start;
    logic [CW-1:0] idx, nxt_d;
    assign start = shot_start | pend;
    assign idx   = start ? '0 : nxt;
    assign pass  = beat && (start ? 1'b{in0} : in_win_q);
    always_comb begin
        if (TRACE_LEN > 0) nxt_d = (idx == CW'(TRACE_LEN - 1)) ? '0 : idx + 1'b1;
        else               nxt_d = (idx >= CW'(WIN_END)) ? CW'(WIN_END) : idx + 1'b1;
    end
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            nxt      <= (TRACE_LEN > 0) ? '0 : CW'(WIN_END);
            in_win_q <= (TRACE_LEN > 0) ? 1'b{in0} : 1'b0;
            pend     <= 1'b0;
        end else if (beat) begin
            pend     <= 1'b0;
            nxt      <= nxt_d;
            in_win_q <= {nlo}(nxt_d < CW'(WIN_END));
        end else if (shot_start) begin
            pend     <= 1'b1;
        end
    end
endmodule
"""


def emit_axi_super_wrapper_sv(layout, n_classes, out_bw, window, top="top_readout_mq",
                              wrapper="top_readout_mq_axi"):
    """Single-AXI-stream top with the acquisition-window gate: the integration
    side delivers one 32*NQ-bit "super packet" per sample tick: the per-qubit
    32-bit words of the single-qubit interface (I=[13:0], Q=[31:18], 14-bit
    samples) concatenated in LAYOUT order, word k = bits [32k+31:32k] = qubit
    layout[k]. One tvalid covers all qubits, so the streams are aligned by
    construction; tready is the AND of the per-qubit readys. The readout sends
    whole traces (or a stream framed by `shot_start`); the gate
    (emit_window_gate_sv, same file) passes only the trained window
    window=dict(start, length, trace_len). This is the synthesized top of the
    OOC bundle."""
    nq = len(layout)
    IW = max(1, (int(n_classes) - 1).bit_length())
    ws, wl, tl = int(window["start"]), int(window["length"]), int(window["trace_len"])
    assert tl == 0 or tl >= ws + wl, f"trace_len {tl} < window end {ws + wl}"
    conns = []
    for k, q in enumerate(layout):
        conns += [f"        .s_axis_tdata_{q}(s_axis_tdata[{32 * k + 31}:{32 * k}]),",
                  f"        .s_axis_tvalid_{q}(pass),",
                  f"        .s_axis_tready_{q}(rdy[{k}]),"]
    return f"""// Super-packet top: word k = bits [32k+31:32k] = qubit layout[k] (layout {list(layout)}),
// I=[13:0], Q=[31:18]. Window gate passes samples [{ws}, {ws + wl}) of each shot.
// TRACE_LEN = samples per shot (0 = framed by shot_start only).
`timescale 1ns/1ps
module {wrapper} #(
    parameter int TRACE_LEN = {tl}
) (
    input  logic        clk,
    input  logic        reset_n,
    input  logic [{32 * nq - 1}:0] s_axis_tdata,
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,
    input  logic        shot_start,     // tie 0 if unused
    output logic [{IW - 1}:0] state,
    output logic        state_valid,
    output logic [{n_classes * out_bw - 1}:0] kan_out_flat
);
    logic [{nq - 1}:0] rdy;
    logic beat, pass;
    assign s_axis_tready = &rdy;
    assign beat = s_axis_tvalid & s_axis_tready;
    win_gate #(.TRACE_LEN(TRACE_LEN)) u_gate (
        .clk(clk), .reset_n(reset_n), .beat(beat), .shot_start(shot_start), .pass(pass));
    {top} u_top (
        .clk(clk), .reset_n(reset_n),
{chr(10).join(conns)}
        .state(state), .state_valid(state_valid), .kan_out_flat(kan_out_flat));
endmodule

{emit_window_gate_sv(ws, wl)}"""


def emit_streams_gated_wrapper_sv(layout, n_classes, out_bw, window, top="top_readout_mq",
                                  wrapper="top_readout_mq_gated", gate_module="win_gate_s"):
    """Per-qubit-streams top WITH the acquisition-window gate. Same ports as
    `top_readout_mq` (one 32-bit AXI stream per qubit, s_axis_*_q for physical
    qubit q) plus a shared `shot_start`. Each stream gets its OWN gate on its
    own accepted beats, so streams may be skewed or gapped. A shared
    shot_start makes each stream's next accepted beat its sample 0, and with
    TRACE_LEN > 0 each stream wraps on its own count. No cycle added. The gate
    module is renamed (`win_gate_s`) so this file and the super-packet wrapper
    can sit in one project."""
    nq = len(layout)
    IW = max(1, (int(n_classes) - 1).bit_length())
    ws, wl, tl = int(window["start"]), int(window["length"]), int(window["trace_len"])
    assert tl == 0 or tl >= ws + wl, f"trace_len {tl} < window end {ws + wl}"
    qs = sorted(int(q) for q in layout)
    ports = []
    for q in qs:
        ports += [f"    input  logic [31:0] s_axis_tdata_{q},",
                  f"    input  logic        s_axis_tvalid_{q},",
                  f"    output logic        s_axis_tready_{q},"]
    gates, conns = [], []
    for q in qs:
        gates += [f"    logic beat_{q}, pass_{q};",
                  f"    assign beat_{q} = s_axis_tvalid_{q} & s_axis_tready_{q};",
                  f"    {gate_module} #(.TRACE_LEN(TRACE_LEN)) u_gate_{q} (",
                  f"        .clk(clk), .reset_n(reset_n), .beat(beat_{q}), .shot_start(shot_start), .pass(pass_{q}));"]
        conns += [f"        .s_axis_tdata_{q}(s_axis_tdata_{q}), .s_axis_tvalid_{q}(pass_{q}), .s_axis_tready_{q}(s_axis_tready_{q}),"]
    return f"""// Per-qubit-stream top: one window gate per stream, passing samples [{ws}, {ws + wl}) of
// each stream's shot; shot_start is shared. TRACE_LEN = samples per shot (0 = framed by
// shot_start only).
`timescale 1ns/1ps
module {wrapper} #(
    parameter int TRACE_LEN = {tl}
) (
    input  logic        clk,
    input  logic        reset_n,
{chr(10).join(ports)}
    input  logic        shot_start,     // tie 0 if unused
    output logic [{IW - 1}:0] state,
    output logic        state_valid,
    output logic [{n_classes * out_bw - 1}:0] kan_out_flat
);
{chr(10).join(gates)}
    {top} u_top (
        .clk(clk), .reset_n(reset_n),
{chr(10).join(conns)}
        .state(state), .state_valid(state_valid), .kan_out_flat(kan_out_flat));
endmodule

{emit_window_gate_sv(ws, wl, module=gate_module)}"""
