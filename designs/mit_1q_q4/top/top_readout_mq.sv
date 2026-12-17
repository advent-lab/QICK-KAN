// Readout chain: 1 qubit stream(s) -> 1 preprocessor(s) (10 codes x 6 bits) -> KAN -> 2-class argmax.
// Decision latency: 1 + 5 + 0 = 6 cycles after the slowest stream's last sample.
`timescale 1ns/1ps
module top_readout_mq (
    input  logic        clk,
    input  logic        reset_n,
    input  logic [31:0] s_axis_tdata_4,   // qubit stream 4: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_4,
    output logic        s_axis_tready_4,
    output logic [0:0] state,          // joint class index (compact joint label)
    output logic        state_valid,
    output logic [11:0] kan_out_flat
);
    logic [59:0] codes_all;
    logic [0:0]   cv_all;
    logic [59:0] codes_0;
    logic              cv_0, rdy_0;
    (* keep_hierarchy = "yes" *)
    pp_q4_mf u_p0 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_4), .s_axis_tvalid(s_axis_tvalid_4),
        .s_axis_tready(rdy_0),
        .m_axis_tdata(codes_0), .m_axis_tvalid(cv_0), .m_axis_tready(1'b1));
    assign codes_all[59:0] = codes_0;
    assign cv_all[0] = cv_0;
    assign s_axis_tready_4 = rdy_0;

    // join: fire in the cycle the last preprocessor's codes latch
    logic [0:0] done;
    logic           fire;
    assign fire = &(done | cv_all);
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n)  done <= '0;
        else if (fire) done <= '0;
        else           done <= done | cv_all;
    end

    kan_flat u_kan (.clk(clk), .en(1'b1), .codes_flat(codes_all), .out_flat(kan_out_flat));

    logic argmax_in_valid;
    logic [4:0] kvpipe;               // fire -> KAN output valid
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) kvpipe <= '0;
        else          kvpipe <= {kvpipe[3:0], fire};
    end
    assign argmax_in_valid = kvpipe[4];
    argmax_c2_w6_l0 u_argmax (.clk(clk), .reset_n(reset_n), .in_valid(argmax_in_valid),
                        .in_flat(kan_out_flat), .out_valid(state_valid), .out_idx(state));
endmodule
