// Per-qubit-stream top: one window gate per stream, passing samples [0, 500) of
// each stream's shot; shot_start is shared. TRACE_LEN = samples per shot (0 = framed by
// shot_start only).
`timescale 1ns/1ps
module top_readout_mq_gated #(
    parameter int TRACE_LEN = 1000
) (
    input  logic        clk,
    input  logic        reset_n,
    input  logic [31:0] s_axis_tdata_1,
    input  logic        s_axis_tvalid_1,
    output logic        s_axis_tready_1,
    input  logic [31:0] s_axis_tdata_2,
    input  logic        s_axis_tvalid_2,
    output logic        s_axis_tready_2,
    input  logic [31:0] s_axis_tdata_3,
    input  logic        s_axis_tvalid_3,
    output logic        s_axis_tready_3,
    input  logic [31:0] s_axis_tdata_4,
    input  logic        s_axis_tvalid_4,
    output logic        s_axis_tready_4,
    input  logic [31:0] s_axis_tdata_5,
    input  logic        s_axis_tvalid_5,
    output logic        s_axis_tready_5,
    input  logic        shot_start,     // tie 0 if unused
    output logic [4:0] state,
    output logic        state_valid,
    output logic [191:0] kan_out_flat
);
    logic beat_1, pass_1;
    assign beat_1 = s_axis_tvalid_1 & s_axis_tready_1;
    win_gate_s #(.TRACE_LEN(TRACE_LEN)) u_gate_1 (
        .clk(clk), .reset_n(reset_n), .beat(beat_1), .shot_start(shot_start), .pass(pass_1));
    logic beat_2, pass_2;
    assign beat_2 = s_axis_tvalid_2 & s_axis_tready_2;
    win_gate_s #(.TRACE_LEN(TRACE_LEN)) u_gate_2 (
        .clk(clk), .reset_n(reset_n), .beat(beat_2), .shot_start(shot_start), .pass(pass_2));
    logic beat_3, pass_3;
    assign beat_3 = s_axis_tvalid_3 & s_axis_tready_3;
    win_gate_s #(.TRACE_LEN(TRACE_LEN)) u_gate_3 (
        .clk(clk), .reset_n(reset_n), .beat(beat_3), .shot_start(shot_start), .pass(pass_3));
    logic beat_4, pass_4;
    assign beat_4 = s_axis_tvalid_4 & s_axis_tready_4;
    win_gate_s #(.TRACE_LEN(TRACE_LEN)) u_gate_4 (
        .clk(clk), .reset_n(reset_n), .beat(beat_4), .shot_start(shot_start), .pass(pass_4));
    logic beat_5, pass_5;
    assign beat_5 = s_axis_tvalid_5 & s_axis_tready_5;
    win_gate_s #(.TRACE_LEN(TRACE_LEN)) u_gate_5 (
        .clk(clk), .reset_n(reset_n), .beat(beat_5), .shot_start(shot_start), .pass(pass_5));
    top_readout_mq u_top (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata_1(s_axis_tdata_1), .s_axis_tvalid_1(pass_1), .s_axis_tready_1(s_axis_tready_1),
        .s_axis_tdata_2(s_axis_tdata_2), .s_axis_tvalid_2(pass_2), .s_axis_tready_2(s_axis_tready_2),
        .s_axis_tdata_3(s_axis_tdata_3), .s_axis_tvalid_3(pass_3), .s_axis_tready_3(s_axis_tready_3),
        .s_axis_tdata_4(s_axis_tdata_4), .s_axis_tvalid_4(pass_4), .s_axis_tready_4(s_axis_tready_4),
        .s_axis_tdata_5(s_axis_tdata_5), .s_axis_tvalid_5(pass_5), .s_axis_tready_5(s_axis_tready_5),
        .state(state), .state_valid(state_valid), .kan_out_flat(kan_out_flat));
endmodule

// Acquisition-window gate: passes samples [0, 500) of each shot.
// A shot starts after reset (TRACE_LEN > 0), on shot_start, or every TRACE_LEN beats;
// TRACE_LEN = 0 frames by shot_start only.
`timescale 1ns/1ps
module win_gate_s #(
    parameter int TRACE_LEN = 0
) (
    input  logic clk,
    input  logic reset_n,
    input  logic beat,          // tvalid & tready
    input  logic shot_start,
    output logic pass
);
    localparam int WIN_START = 0;
    localparam int WIN_END   = 500;
    localparam int TOP       = (TRACE_LEN > WIN_END) ? TRACE_LEN : WIN_END;
    localparam int CW        = $clog2(TOP + 1);
    logic [CW-1:0] nxt;         // index of the next beat
    logic          in_win_q;    // nxt is inside the window
    logic          pend;        // shot_start seen without a beat
    logic          start;
    logic [CW-1:0] idx, nxt_d;
    assign start = shot_start | pend;
    assign idx   = start ? '0 : nxt;
    assign pass  = beat && (start ? 1'b1 : in_win_q);
    always_comb begin
        if (TRACE_LEN > 0) nxt_d = (idx == CW'(TRACE_LEN - 1)) ? '0 : idx + 1'b1;
        else               nxt_d = (idx >= CW'(WIN_END)) ? CW'(WIN_END) : idx + 1'b1;
    end
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            nxt      <= (TRACE_LEN > 0) ? '0 : CW'(WIN_END);
            in_win_q <= (TRACE_LEN > 0) ? 1'b1 : 1'b0;
            pend     <= 1'b0;
        end else if (beat) begin
            pend     <= 1'b0;
            nxt      <= nxt_d;
            in_win_q <= (nxt_d < CW'(WIN_END));
        end else if (shot_start) begin
            pend     <= 1'b1;
        end
    end
endmodule
