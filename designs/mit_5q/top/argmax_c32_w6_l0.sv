// 32-class argmax, 6-bit signed scores, latency 0 cycle(s); ties go to the lower class index.
module argmax_c32_w6_l0 #(
    parameter int C = 32,
    parameter int W = 6,
    parameter int IW = 5
)(
    input  logic               clk,
    input  logic               reset_n,
    input  logic               in_valid,
    input  logic [C*W-1:0]     in_flat,
    output logic               out_valid,
    output logic [IW-1:0]      out_idx
);
    logic signed [W-1:0] v0 [32];
    logic [IW-1:0] x0 [32];
    always_comb begin
        for (int i = 0; i < 32; i++) begin
            v0[i] = (i < C) ? $signed(in_flat[i*W +: W]) : {1'b1, {(W-1){1'b0}}};
            x0[i] = IW'(i);
        end
    end
    logic signed [W-1:0] v1 [16];
    logic [IW-1:0] x1 [16];
    always_comb begin
        for (int i = 0; i < 16; i++) begin
            if (v0[2*i+1] > v0[2*i]) begin
                v1[i] = v0[2*i+1]; x1[i] = x0[2*i+1];
            end else begin
                v1[i] = v0[2*i]; x1[i] = x0[2*i];
            end
        end
    end
    logic signed [W-1:0] v2 [8];
    logic [IW-1:0] x2 [8];
    always_comb begin
        for (int i = 0; i < 8; i++) begin
            if (v1[2*i+1] > v1[2*i]) begin
                v2[i] = v1[2*i+1]; x2[i] = x1[2*i+1];
            end else begin
                v2[i] = v1[2*i]; x2[i] = x1[2*i];
            end
        end
    end
    logic signed [W-1:0] v3 [4];
    logic [IW-1:0] x3 [4];
    always_comb begin
        for (int i = 0; i < 4; i++) begin
            if (v2[2*i+1] > v2[2*i]) begin
                v3[i] = v2[2*i+1]; x3[i] = x2[2*i+1];
            end else begin
                v3[i] = v2[2*i]; x3[i] = x2[2*i];
            end
        end
    end
    logic signed [W-1:0] v4 [2];
    logic [IW-1:0] x4 [2];
    always_comb begin
        for (int i = 0; i < 2; i++) begin
            if (v3[2*i+1] > v3[2*i]) begin
                v4[i] = v3[2*i+1]; x4[i] = x3[2*i+1];
            end else begin
                v4[i] = v3[2*i]; x4[i] = x3[2*i];
            end
        end
    end
    logic [IW-1:0] x5 [1];
    always_comb begin
        for (int i = 0; i < 1; i++) begin
            if (v4[2*i+1] > v4[2*i]) begin
                x5[i] = x4[2*i+1];
            end else begin
                x5[i] = x4[2*i];
            end
        end
    end
    assign out_idx = x5[0];
    /* verilator lint_off UNUSED */
    logic unused_ok;
    assign unused_ok = clk ^ reset_n;
    /* verilator lint_on UNUSED */
    assign out_valid = in_valid;
endmodule
