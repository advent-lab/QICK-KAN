// 2-class argmax, 6-bit signed scores, latency 0 cycle(s); ties go to the lower class index.
module argmax_c2_w6_l0 #(
    parameter int C = 2,
    parameter int W = 6,
    parameter int IW = 1
)(
    input  logic               clk,
    input  logic               reset_n,
    input  logic               in_valid,
    input  logic [C*W-1:0]     in_flat,
    output logic               out_valid,
    output logic [IW-1:0]      out_idx
);
    logic signed [W-1:0] v0 [2];
    logic [IW-1:0] x0 [2];
    always_comb begin
        for (int i = 0; i < 2; i++) begin
            v0[i] = (i < C) ? $signed(in_flat[i*W +: W]) : {1'b1, {(W-1){1'b0}}};
            x0[i] = IW'(i);
        end
    end
    logic [IW-1:0] x1 [1];
    always_comb begin
        for (int i = 0; i < 1; i++) begin
            if (v0[2*i+1] > v0[2*i]) begin
                x1[i] = x0[2*i+1];
            end else begin
                x1[i] = x0[2*i];
            end
        end
    end
    assign out_idx = x1[0];
    /* verilator lint_off UNUSED */
    logic unused_ok;
    assign unused_ok = clk ^ reset_n;
    /* verilator lint_on UNUSED */
    assign out_valid = in_valid;
endmodule
