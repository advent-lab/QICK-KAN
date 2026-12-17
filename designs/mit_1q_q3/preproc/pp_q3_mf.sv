// Matched filter (folded): 5 window(s) x 100 samples, pre-shift >>> 4.
// Per window: code = sat_[0,63]((acc + x*w') >>> 16), 6b. Output valid the cycle after the last sample.
`timescale 1ns/1ps

module pp_q3_mf #(
    parameter int N        = 500,     // samples per shot = WINDOWS * SPW
    parameter int WINDOWS  = 5,
    parameter int PRE      = 4,
    parameter int WEIGHT_W = 13,
    parameter int ACC_W    = 30
)(
    input  logic        clk,
    input  logic        reset_n,
    input  logic [31:0] s_axis_tdata,     // I=[13:0], Q=[31:18]
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,
    output logic [59:0] m_axis_tdata,  // {Q4..Q0, I4..I0}, 6b each
    output logic        m_axis_tvalid,
    input  logic        m_axis_tready
);
    localparam int SPW      = N / WINDOWS;
    localparam int SAMPLE_W = 10;
    localparam int OUT_W    = 6;
    localparam int N_USED   = N;
    localparam int ADDR_W   = 9;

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
    logic [6:0] sample_cnt;
    logic [2:0] window_cnt;
    logic last_smp, last_win;
    assign last_smp = (sample_cnt == 7'(SPW - 1));
    assign last_win = (window_cnt == 3'(WINDOWS - 1));

    logic signed [ACC_W-1:0] acc_i, acc_q;

    // weight fetch: read address = index of the next sample, so w[k] meets sample k with or without gaps
    logic [ADDR_W-1:0] addr_cnt, addr_inc, addr;
    assign addr_inc = (addr_cnt == ADDR_W'(N_USED - 1)) ? '0 : addr_cnt + 1'b1;
    assign addr     = consume ? addr_inc : addr_cnt;

    logic signed [WEIGHT_W-1:0] weight_i, weight_q;
    pp_q3_mf_weight_mem #(
        .DEPTH(N_USED), .W(WEIGHT_W), .ADDR_W(ADDR_W),
        .MEM_FILE("pp_q3_mf_weights.mem"), .STRIDE_OFFSET(0)
    ) u_mem_i (.clk(clk), .addr(addr), .rdata(weight_i));
    pp_q3_mf_weight_mem #(
        .DEPTH(N_USED), .W(WEIGHT_W), .ADDR_W(ADDR_W),
        .MEM_FILE("pp_q3_mf_weights.mem"), .STRIDE_OFFSET(1)
    ) u_mem_q (.clk(clk), .addr(addr), .rdata(weight_q));

    // ---- MAC: the bus sample pairs with the registered weight, same cycle ----
    (* use_dsp = "yes" *)
    logic signed [SAMPLE_W+WEIGHT_W-1:0] product_i, product_q;
    assign product_i = shifted_i * weight_i;
    assign product_q = shifted_q * weight_q;
    logic signed [ACC_W-1:0] acc_fin_i, acc_fin_q;   // acc incl. this sample
    assign acc_fin_i = acc_i + ACC_W'(product_i);
    assign acc_fin_q = acc_q + ACC_W'(product_q);

    localparam logic signed [ACC_W-1:0] P_I0 = 30'sd3253850;
    localparam logic signed [ACC_W-1:0] P_Q0 = 30'sd5350223;
    localparam logic signed [ACC_W-1:0] P_I1 = 30'sd4217833;
    localparam logic signed [ACC_W-1:0] P_Q1 = 30'sd4017136;
    localparam logic signed [ACC_W-1:0] P_I2 = 30'sd3772696;
    localparam logic signed [ACC_W-1:0] P_Q2 = 30'sd1285089;
    localparam logic signed [ACC_W-1:0] P_I3 = 30'sd2016790;
    localparam logic signed [ACC_W-1:0] P_Q3 = 30'sd3710858;
    localparam logic signed [ACC_W-1:0] P_I4 = 30'sd2825822;
    localparam logic signed [ACC_W-1:0] P_Q4 = 30'sd3230363;

    function automatic logic [OUT_W-1:0] sat_code(input logic signed [ACC_W-1:0] v);
        if (v < 0) sat_code = '0;
        else if (v > 63) sat_code = OUT_W'(63);
        else sat_code = v[OUT_W-1:0];
    endfunction

    // preload of the window that starts after the current one closes
    logic signed [ACC_W-1:0] acc_next_i, acc_next_q;
    always_comb begin
        acc_next_i = P_I0;
        acc_next_q = P_Q0;
        case (window_cnt)
            0: begin acc_next_i = P_I1; acc_next_q = P_Q1; end
            1: begin acc_next_i = P_I2; acc_next_q = P_Q2; end
            2: begin acc_next_i = P_I3; acc_next_q = P_Q3; end
            3: begin acc_next_i = P_I4; acc_next_q = P_Q4; end
            4: begin acc_next_i = P_I0; acc_next_q = P_Q0; end
            default: ;
        endcase
    end

    logic [OUT_W-1:0] out_i_0, out_q_0;
    logic [OUT_W-1:0] out_i_1, out_q_1;
    logic [OUT_W-1:0] out_i_2, out_q_2;
    logic [OUT_W-1:0] out_i_3, out_q_3;
    logic [OUT_W-1:0] out_i_4, out_q_4;

    always_ff @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            addr_cnt   <= '0;
            sample_cnt    <= '0;
            window_cnt    <= '0;
            acc_i         <= P_I0;
            acc_q         <= P_Q0;
            m_axis_tvalid <= 1'b0;
            out_i_0 <= '0; out_q_0 <= '0;
            out_i_1 <= '0; out_q_1 <= '0;
            out_i_2 <= '0; out_q_2 <= '0;
            out_i_3 <= '0; out_q_3 <= '0;
            out_i_4 <= '0; out_q_4 <= '0;
        end else begin
            if (m_axis_tvalid && m_axis_tready) m_axis_tvalid <= 1'b0;
            if (consume) begin
                addr_cnt <= addr_inc;
                if (last_smp) begin
                    // window closes on this sample's consume edge
                    case (window_cnt)
                    0: begin out_i_0 <= sat_code(acc_fin_i >>> 16); out_q_0 <= sat_code(acc_fin_q >>> 16); end
                    1: begin out_i_1 <= sat_code(acc_fin_i >>> 16); out_q_1 <= sat_code(acc_fin_q >>> 16); end
                    2: begin out_i_2 <= sat_code(acc_fin_i >>> 16); out_q_2 <= sat_code(acc_fin_q >>> 16); end
                    3: begin out_i_3 <= sat_code(acc_fin_i >>> 16); out_q_3 <= sat_code(acc_fin_q >>> 16); end
                    4: begin out_i_4 <= sat_code(acc_fin_i >>> 16); out_q_4 <= sat_code(acc_fin_q >>> 16); end
                        default: ;
                    endcase
                    acc_i      <= acc_next_i;
                    acc_q      <= acc_next_q;
                    sample_cnt <= '0;
                    window_cnt <= last_win ? '0 : window_cnt + 1'b1;
                    if (last_win) m_axis_tvalid <= 1'b1;
                end else begin
                    acc_i      <= acc_fin_i;
                    acc_q      <= acc_fin_q;
                    sample_cnt <= sample_cnt + 1'b1;
                end
            end
        end
    end

    assign m_axis_tdata = {
        out_q_4,
        out_q_3,
        out_q_2,
        out_q_1,
        out_q_0,
        out_i_4,
        out_i_3,
        out_i_2,
        out_i_1,
        out_i_0
    };
endmodule

module pp_q3_mf_weight_mem #(
    parameter int DEPTH          = 500,
    parameter int W              = 13,
    parameter int ADDR_W         = 9,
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
        rdata_reg <= mem[{addr, OFF_BIT}];
    end
    assign rdata = rdata_reg;
endmodule

