// Readout chain: 5 qubit stream(s) -> 5 preprocessor(s) (24 codes x 6 bits) -> KAN -> 32-class argmax.
// Decision latency: 1 + 6 + 0 = 7 cycles after the slowest stream's last sample.
`timescale 1ns/1ps
module top_readout_mq (
    input  logic        clk,
    input  logic        reset_n,
    input  logic [31:0] s_axis_tdata_1,   // qubit stream 1: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_1,
    output logic        s_axis_tready_1,
    input  logic [31:0] s_axis_tdata_2,   // qubit stream 2: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_2,
    output logic        s_axis_tready_2,
    input  logic [31:0] s_axis_tdata_3,   // qubit stream 3: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_3,
    output logic        s_axis_tready_3,
    input  logic [31:0] s_axis_tdata_4,   // qubit stream 4: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_4,
    output logic        s_axis_tready_4,
    input  logic [31:0] s_axis_tdata_5,   // qubit stream 5: I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid_5,
    output logic        s_axis_tready_5,
    output logic [4:0] state,          // joint class index (compact joint label)
    output logic        state_valid,
    output logic [191:0] kan_out_flat
);
    logic [143:0] codes_all;
    logic [4:0]   cv_all;
    logic [23:0] codes_0;
    logic              cv_0, rdy_0;
    (* keep_hierarchy = "yes" *)
    pp_q5_mf u_p0 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_5), .s_axis_tvalid(s_axis_tvalid_5),
        .s_axis_tready(rdy_0),
        .m_axis_tdata(codes_0), .m_axis_tvalid(cv_0), .m_axis_tready(1'b1));
    assign codes_all[23:0] = codes_0;
    assign cv_all[0] = cv_0;
    logic [23:0] codes_1;
    logic              cv_1, rdy_1;
    (* keep_hierarchy = "yes" *)
    pp_q4_mf u_p1 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_4), .s_axis_tvalid(s_axis_tvalid_4),
        .s_axis_tready(rdy_1),
        .m_axis_tdata(codes_1), .m_axis_tvalid(cv_1), .m_axis_tready(1'b1));
    assign codes_all[47:24] = codes_1;
    assign cv_all[1] = cv_1;
    logic [47:0] codes_2;
    logic              cv_2, rdy_2;
    (* keep_hierarchy = "yes" *)
    pp_q3_mf u_p2 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_3), .s_axis_tvalid(s_axis_tvalid_3),
        .s_axis_tready(rdy_2),
        .m_axis_tdata(codes_2), .m_axis_tvalid(cv_2), .m_axis_tready(1'b1));
    assign codes_all[95:48] = codes_2;
    assign cv_all[2] = cv_2;
    logic [23:0] codes_3;
    logic              cv_3, rdy_3;
    (* keep_hierarchy = "yes" *)
    pp_q2_mf u_p3 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_2), .s_axis_tvalid(s_axis_tvalid_2),
        .s_axis_tready(rdy_3),
        .m_axis_tdata(codes_3), .m_axis_tvalid(cv_3), .m_axis_tready(1'b1));
    assign codes_all[119:96] = codes_3;
    assign cv_all[3] = cv_3;
    logic [23:0] codes_4;
    logic              cv_4, rdy_4;
    (* keep_hierarchy = "yes" *)
    pp_q1_mf u_p4 (
        .clk(clk), .reset_n(reset_n),
        .s_axis_tdata(s_axis_tdata_1), .s_axis_tvalid(s_axis_tvalid_1),
        .s_axis_tready(rdy_4),
        .m_axis_tdata(codes_4), .m_axis_tvalid(cv_4), .m_axis_tready(1'b1));
    assign codes_all[143:120] = codes_4;
    assign cv_all[4] = cv_4;
    assign s_axis_tready_1 = rdy_4;
    assign s_axis_tready_2 = rdy_3;
    assign s_axis_tready_3 = rdy_2;
    assign s_axis_tready_4 = rdy_1;
    assign s_axis_tready_5 = rdy_0;

    // join: fire in the cycle the last preprocessor's codes latch
    logic [4:0] done;
    logic           fire;
    assign fire = &(done | cv_all);
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n)  done <= '0;
        else if (fire) done <= '0;
        else           done <= done | cv_all;
    end

    kan_flat u_kan (.clk(clk), .en(1'b1), .codes_flat(codes_all), .out_flat(kan_out_flat));

    logic argmax_in_valid;
    logic [5:0] kvpipe;               // fire -> KAN output valid
    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) kvpipe <= '0;
        else          kvpipe <= {kvpipe[4:0], fire};
    end
    assign argmax_in_valid = kvpipe[5];
    argmax_c32_w6_l0 u_argmax (.clk(clk), .reset_n(reset_n), .in_valid(argmax_in_valid),
                        .in_flat(kan_out_flat), .out_valid(state_valid), .out_idx(state));
endmodule
