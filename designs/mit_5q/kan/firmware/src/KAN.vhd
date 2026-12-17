library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.PkgKAN.all;
use work.PkgLUT.all;

entity KAN is
  port (
    clk    : in  std_logic;
    en     : in  std_logic := '1';
    input  : in  input_vec_t;
    output : out output_vec_t
  );
end entity;

architecture rtl of KAN is
  -- === auto: signal declarations ===
  -- Layer 0 (24->12)
  signal act_0_0_0, act_0_0_1, act_0_0_2, act_0_0_3, act_0_0_4, act_0_0_5, act_0_0_6, act_0_0_7, act_0_0_8, act_0_0_9, act_0_0_10, act_0_0_11, act_0_1_0, act_0_1_1, act_0_1_2, act_0_1_3 : lut_output_t_0;
  signal act_0_1_4, act_0_1_5, act_0_1_6, act_0_1_7, act_0_1_8, act_0_1_9, act_0_1_10, act_0_1_11, act_0_2_0, act_0_2_1, act_0_2_2, act_0_2_3, act_0_2_4, act_0_2_5, act_0_2_6, act_0_2_7 : lut_output_t_0;
  signal act_0_2_8, act_0_2_9, act_0_2_10, act_0_2_11, act_0_3_0, act_0_3_1, act_0_3_2, act_0_3_3, act_0_3_4, act_0_3_5, act_0_3_6, act_0_3_7, act_0_3_8, act_0_3_9, act_0_3_10, act_0_4_0 : lut_output_t_0;
  signal act_0_4_1, act_0_4_2, act_0_4_3, act_0_4_4, act_0_4_5, act_0_4_6, act_0_4_7, act_0_4_8, act_0_4_9, act_0_4_10, act_0_4_11, act_0_5_0, act_0_5_1, act_0_5_2, act_0_5_3, act_0_5_4 : lut_output_t_0;
  signal act_0_5_5, act_0_5_6, act_0_5_7, act_0_5_8, act_0_5_9, act_0_5_10, act_0_5_11, act_0_6_0, act_0_6_1, act_0_6_2, act_0_6_3, act_0_6_4, act_0_6_5, act_0_6_6, act_0_6_7, act_0_6_8 : lut_output_t_0;
  signal act_0_6_9, act_0_6_10, act_0_6_11, act_0_7_0, act_0_7_1, act_0_7_2, act_0_7_3, act_0_7_4, act_0_7_5, act_0_7_6, act_0_7_7, act_0_7_8, act_0_7_9, act_0_7_10, act_0_7_11, act_0_8_0 : lut_output_t_0;
  signal act_0_8_1, act_0_8_2, act_0_8_3, act_0_8_4, act_0_8_5, act_0_8_6, act_0_8_7, act_0_8_8, act_0_8_9, act_0_8_10, act_0_8_11, act_0_9_0, act_0_9_1, act_0_9_2, act_0_9_3, act_0_9_4 : lut_output_t_0;
  signal act_0_9_5, act_0_9_6, act_0_9_7, act_0_9_8, act_0_9_9, act_0_9_10, act_0_9_11, act_0_10_0, act_0_10_1, act_0_10_2, act_0_10_3, act_0_10_4, act_0_10_5, act_0_10_6, act_0_10_7, act_0_10_8 : lut_output_t_0;
  signal act_0_10_9, act_0_10_10, act_0_10_11, act_0_11_0, act_0_11_1, act_0_11_2, act_0_11_3, act_0_11_4, act_0_11_5, act_0_11_6, act_0_11_7, act_0_11_8, act_0_11_9, act_0_11_10, act_0_11_11, act_0_12_0 : lut_output_t_0;
  signal act_0_12_1, act_0_12_2, act_0_12_3, act_0_12_4, act_0_12_5, act_0_12_6, act_0_12_7, act_0_12_8, act_0_12_9, act_0_12_10, act_0_12_11, act_0_13_0, act_0_13_1, act_0_13_2, act_0_13_3, act_0_13_4 : lut_output_t_0;
  signal act_0_13_5, act_0_13_6, act_0_13_7, act_0_13_8, act_0_13_9, act_0_13_10, act_0_13_11, act_0_14_0, act_0_14_1, act_0_14_3, act_0_14_4, act_0_14_5, act_0_14_6, act_0_14_7, act_0_14_8, act_0_14_9 : lut_output_t_0;
  signal act_0_14_11, act_0_15_0, act_0_15_1, act_0_15_2, act_0_15_3, act_0_15_4, act_0_15_5, act_0_15_6, act_0_15_7, act_0_15_8, act_0_15_9, act_0_15_10, act_0_15_11, act_0_16_0, act_0_16_1, act_0_16_2 : lut_output_t_0;
  signal act_0_16_3, act_0_16_4, act_0_16_5, act_0_16_6, act_0_16_7, act_0_16_8, act_0_16_9, act_0_16_10, act_0_16_11, act_0_17_0, act_0_17_1, act_0_17_2, act_0_17_3, act_0_17_4, act_0_17_5, act_0_17_6 : lut_output_t_0;
  signal act_0_17_7, act_0_17_8, act_0_17_9, act_0_17_10, act_0_17_11, act_0_18_0, act_0_18_1, act_0_18_2, act_0_18_3, act_0_18_4, act_0_18_5, act_0_18_6, act_0_18_7, act_0_18_8, act_0_18_9, act_0_18_10 : lut_output_t_0;
  signal act_0_18_11, act_0_19_0, act_0_19_1, act_0_19_2, act_0_19_3, act_0_19_4, act_0_19_5, act_0_19_6, act_0_19_7, act_0_19_8, act_0_19_9, act_0_19_10, act_0_19_11, act_0_20_0, act_0_20_1, act_0_20_2 : lut_output_t_0;
  signal act_0_20_3, act_0_20_4, act_0_20_5, act_0_20_6, act_0_20_7, act_0_20_8, act_0_20_9, act_0_20_10, act_0_20_11, act_0_21_0, act_0_21_1, act_0_21_2, act_0_21_3, act_0_21_4, act_0_21_5, act_0_21_6 : lut_output_t_0;
  signal act_0_21_7, act_0_21_8, act_0_21_9, act_0_21_10, act_0_21_11, act_0_22_0, act_0_22_1, act_0_22_2, act_0_22_3, act_0_22_4, act_0_22_5, act_0_22_6, act_0_22_7, act_0_22_8, act_0_22_9, act_0_22_10 : lut_output_t_0;
  signal act_0_22_11, act_0_23_0, act_0_23_1, act_0_23_2, act_0_23_3, act_0_23_4, act_0_23_5, act_0_23_6, act_0_23_7, act_0_23_8, act_0_23_9, act_0_23_10, act_0_23_11 : lut_output_t_0;
  signal out0_0, out0_1, out0_2, out0_3, out0_4, out0_5, out0_6, out0_7, out0_8, out0_9, out0_10, out0_11 : lut_output_t_0;
  signal out0_0_reg, out0_1_reg, out0_2_reg, out0_3_reg, out0_4_reg, out0_5_reg, out0_6_reg, out0_7_reg, out0_8_reg, out0_9_reg, out0_10_reg, out0_11_reg : lut_output_t_0;

-- Layer 1 (12->32)
  signal act_1_0_0, act_1_0_1, act_1_0_2, act_1_0_3, act_1_0_4, act_1_0_5, act_1_0_6, act_1_0_7, act_1_0_8, act_1_0_9, act_1_0_10, act_1_0_11, act_1_0_12, act_1_0_13, act_1_0_14, act_1_0_15 : lut_output_t_1;
  signal act_1_0_16, act_1_0_17, act_1_0_18, act_1_0_19, act_1_0_20, act_1_0_21, act_1_0_22, act_1_0_23, act_1_0_24, act_1_0_25, act_1_0_26, act_1_0_27, act_1_0_28, act_1_0_29, act_1_0_30, act_1_0_31 : lut_output_t_1;
  signal act_1_1_0, act_1_1_1, act_1_1_2, act_1_1_3, act_1_1_4, act_1_1_5, act_1_1_6, act_1_1_7, act_1_1_8, act_1_1_9, act_1_1_10, act_1_1_11, act_1_1_12, act_1_1_13, act_1_1_14, act_1_1_15 : lut_output_t_1;
  signal act_1_1_16, act_1_1_17, act_1_1_18, act_1_1_19, act_1_1_20, act_1_1_21, act_1_1_22, act_1_1_23, act_1_1_24, act_1_1_25, act_1_1_26, act_1_1_27, act_1_1_28, act_1_1_29, act_1_1_30, act_1_1_31 : lut_output_t_1;
  signal act_1_2_0, act_1_2_1, act_1_2_2, act_1_2_3, act_1_2_4, act_1_2_5, act_1_2_6, act_1_2_7, act_1_2_8, act_1_2_9, act_1_2_10, act_1_2_11, act_1_2_12, act_1_2_13, act_1_2_14, act_1_2_15 : lut_output_t_1;
  signal act_1_2_16, act_1_2_17, act_1_2_18, act_1_2_19, act_1_2_20, act_1_2_21, act_1_2_22, act_1_2_23, act_1_2_24, act_1_2_25, act_1_2_26, act_1_2_27, act_1_2_28, act_1_2_29, act_1_2_30, act_1_2_31 : lut_output_t_1;
  signal act_1_3_0, act_1_3_1, act_1_3_2, act_1_3_3, act_1_3_4, act_1_3_5, act_1_3_6, act_1_3_7, act_1_3_8, act_1_3_9, act_1_3_10, act_1_3_11, act_1_3_12, act_1_3_13, act_1_3_14, act_1_3_15 : lut_output_t_1;
  signal act_1_3_16, act_1_3_17, act_1_3_18, act_1_3_19, act_1_3_20, act_1_3_21, act_1_3_22, act_1_3_23, act_1_3_24, act_1_3_25, act_1_3_26, act_1_3_27, act_1_3_28, act_1_3_29, act_1_3_30, act_1_3_31 : lut_output_t_1;
  signal act_1_4_0, act_1_4_1, act_1_4_2, act_1_4_3, act_1_4_4, act_1_4_5, act_1_4_6, act_1_4_7, act_1_4_8, act_1_4_9, act_1_4_10, act_1_4_11, act_1_4_12, act_1_4_13, act_1_4_14, act_1_4_15 : lut_output_t_1;
  signal act_1_4_16, act_1_4_17, act_1_4_18, act_1_4_19, act_1_4_20, act_1_4_21, act_1_4_22, act_1_4_23, act_1_4_24, act_1_4_25, act_1_4_26, act_1_4_27, act_1_4_28, act_1_4_29, act_1_4_30, act_1_4_31 : lut_output_t_1;
  signal act_1_5_0, act_1_5_1, act_1_5_2, act_1_5_3, act_1_5_4, act_1_5_5, act_1_5_6, act_1_5_7, act_1_5_8, act_1_5_9, act_1_5_10, act_1_5_11, act_1_5_12, act_1_5_13, act_1_5_14, act_1_5_15 : lut_output_t_1;
  signal act_1_5_16, act_1_5_17, act_1_5_18, act_1_5_19, act_1_5_20, act_1_5_21, act_1_5_22, act_1_5_23, act_1_5_24, act_1_5_25, act_1_5_26, act_1_5_27, act_1_5_28, act_1_5_29, act_1_5_30, act_1_5_31 : lut_output_t_1;
  signal act_1_6_0, act_1_6_1, act_1_6_2, act_1_6_3, act_1_6_4, act_1_6_5, act_1_6_6, act_1_6_7, act_1_6_8, act_1_6_9, act_1_6_10, act_1_6_11, act_1_6_12, act_1_6_13, act_1_6_14, act_1_6_15 : lut_output_t_1;
  signal act_1_6_16, act_1_6_17, act_1_6_18, act_1_6_19, act_1_6_20, act_1_6_21, act_1_6_22, act_1_6_23, act_1_6_24, act_1_6_25, act_1_6_26, act_1_6_27, act_1_6_28, act_1_6_29, act_1_6_30, act_1_6_31 : lut_output_t_1;
  signal act_1_7_0, act_1_7_1, act_1_7_2, act_1_7_3, act_1_7_4, act_1_7_5, act_1_7_6, act_1_7_7, act_1_7_8, act_1_7_9, act_1_7_10, act_1_7_11, act_1_7_12, act_1_7_13, act_1_7_14, act_1_7_15 : lut_output_t_1;
  signal act_1_7_16, act_1_7_17, act_1_7_18, act_1_7_19, act_1_7_20, act_1_7_21, act_1_7_22, act_1_7_23, act_1_7_24, act_1_7_25, act_1_7_26, act_1_7_27, act_1_7_28, act_1_7_29, act_1_7_30, act_1_7_31 : lut_output_t_1;
  signal act_1_8_0, act_1_8_1, act_1_8_2, act_1_8_3, act_1_8_4, act_1_8_5, act_1_8_6, act_1_8_7, act_1_8_8, act_1_8_9, act_1_8_10, act_1_8_11, act_1_8_12, act_1_8_13, act_1_8_14, act_1_8_15 : lut_output_t_1;
  signal act_1_8_16, act_1_8_17, act_1_8_18, act_1_8_19, act_1_8_20, act_1_8_21, act_1_8_22, act_1_8_23, act_1_8_24, act_1_8_25, act_1_8_26, act_1_8_27, act_1_8_28, act_1_8_29, act_1_8_30, act_1_8_31 : lut_output_t_1;
  signal act_1_9_0, act_1_9_1, act_1_9_2, act_1_9_3, act_1_9_4, act_1_9_5, act_1_9_6, act_1_9_7, act_1_9_8, act_1_9_9, act_1_9_10, act_1_9_11, act_1_9_12, act_1_9_13, act_1_9_14, act_1_9_15 : lut_output_t_1;
  signal act_1_9_16, act_1_9_17, act_1_9_18, act_1_9_19, act_1_9_20, act_1_9_21, act_1_9_22, act_1_9_23, act_1_9_24, act_1_9_25, act_1_9_26, act_1_9_27, act_1_9_28, act_1_9_29, act_1_9_30, act_1_9_31 : lut_output_t_1;
  signal act_1_10_0, act_1_10_1, act_1_10_2, act_1_10_3, act_1_10_4, act_1_10_5, act_1_10_6, act_1_10_7, act_1_10_8, act_1_10_9, act_1_10_10, act_1_10_11, act_1_10_12, act_1_10_13, act_1_10_14, act_1_10_15 : lut_output_t_1;
  signal act_1_10_16, act_1_10_17, act_1_10_18, act_1_10_19, act_1_10_20, act_1_10_21, act_1_10_22, act_1_10_23, act_1_10_24, act_1_10_25, act_1_10_26, act_1_10_27, act_1_10_28, act_1_10_29, act_1_10_30, act_1_10_31 : lut_output_t_1;
  signal act_1_11_0, act_1_11_1, act_1_11_2, act_1_11_3, act_1_11_4, act_1_11_5, act_1_11_6, act_1_11_7, act_1_11_8, act_1_11_9, act_1_11_10, act_1_11_11, act_1_11_12, act_1_11_13, act_1_11_14, act_1_11_15 : lut_output_t_1;
  signal act_1_11_16, act_1_11_17, act_1_11_18, act_1_11_19, act_1_11_20, act_1_11_21, act_1_11_22, act_1_11_23, act_1_11_24, act_1_11_25, act_1_11_26, act_1_11_27, act_1_11_28, act_1_11_29, act_1_11_30, act_1_11_31 : lut_output_t_1;
begin

  -- === auto: layer blocks ===
  -- LAYER 0, ch 0
  gen_l0c0 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_0;
  signal s2_0, s2_1 : sum_t_0_0;
  signal sum_0_0 : sum_t_0_0;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_0.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_0);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_0.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_0);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_0.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_0);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_0.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_0);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_0.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_0);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_0.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_0);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_0.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_0);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_0.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_0);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_0.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_0);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_0.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_0);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_0.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_0);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_0.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_0);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_0.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_0);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_0.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_0);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_0.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_0);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_0.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_0);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_0.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_0);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_0.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_0);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_0.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_0);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_0.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_0);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_0.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_0);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_0.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_0);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_0.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_0);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_0.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_0);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_0, SUM_WIDTH_0_0) + resize(act_0_1_0, SUM_WIDTH_0_0) + resize(act_0_2_0, SUM_WIDTH_0_0) + resize(act_0_3_0, SUM_WIDTH_0_0);
        s1_1 <= resize(act_0_4_0, SUM_WIDTH_0_0) + resize(act_0_5_0, SUM_WIDTH_0_0) + resize(act_0_6_0, SUM_WIDTH_0_0) + resize(act_0_7_0, SUM_WIDTH_0_0);
        s1_2 <= resize(act_0_8_0, SUM_WIDTH_0_0) + resize(act_0_9_0, SUM_WIDTH_0_0) + resize(act_0_10_0, SUM_WIDTH_0_0) + resize(act_0_11_0, SUM_WIDTH_0_0);
        s1_3 <= resize(act_0_12_0, SUM_WIDTH_0_0) + resize(act_0_13_0, SUM_WIDTH_0_0) + resize(act_0_14_0, SUM_WIDTH_0_0) + resize(act_0_15_0, SUM_WIDTH_0_0);
        s1_4 <= resize(act_0_16_0, SUM_WIDTH_0_0) + resize(act_0_17_0, SUM_WIDTH_0_0) + resize(act_0_18_0, SUM_WIDTH_0_0) + resize(act_0_19_0, SUM_WIDTH_0_0);
        s1_5 <= resize(act_0_20_0, SUM_WIDTH_0_0) + resize(act_0_21_0, SUM_WIDTH_0_0) + resize(act_0_22_0, SUM_WIDTH_0_0) + resize(act_0_23_0, SUM_WIDTH_0_0);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_0 <= s2_0 + s2_1;
      end if;
    end process;
    out0_0 <= saturate(sum_0_0, 6);
  end block;

  -- LAYER 0, ch 1
  gen_l0c1 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_1;
  signal s2_0, s2_1 : sum_t_0_1;
  signal sum_0_1 : sum_t_0_1;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_1.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_1);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_1.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_1);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_1.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_1);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_1.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_1);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_1.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_1);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_1.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_1);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_1.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_1);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_1.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_1);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_1.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_1);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_1.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_1);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_1.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_1);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_1.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_1);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_1.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_1);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_1.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_1);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_1.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_1);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_1.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_1);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_1.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_1);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_1.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_1);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_1.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_1);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_1.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_1);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_1.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_1);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_1.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_1);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_1.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_1);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_1.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_1);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_1, SUM_WIDTH_0_1) + resize(act_0_1_1, SUM_WIDTH_0_1) + resize(act_0_2_1, SUM_WIDTH_0_1) + resize(act_0_3_1, SUM_WIDTH_0_1);
        s1_1 <= resize(act_0_4_1, SUM_WIDTH_0_1) + resize(act_0_5_1, SUM_WIDTH_0_1) + resize(act_0_6_1, SUM_WIDTH_0_1) + resize(act_0_7_1, SUM_WIDTH_0_1);
        s1_2 <= resize(act_0_8_1, SUM_WIDTH_0_1) + resize(act_0_9_1, SUM_WIDTH_0_1) + resize(act_0_10_1, SUM_WIDTH_0_1) + resize(act_0_11_1, SUM_WIDTH_0_1);
        s1_3 <= resize(act_0_12_1, SUM_WIDTH_0_1) + resize(act_0_13_1, SUM_WIDTH_0_1) + resize(act_0_14_1, SUM_WIDTH_0_1) + resize(act_0_15_1, SUM_WIDTH_0_1);
        s1_4 <= resize(act_0_16_1, SUM_WIDTH_0_1) + resize(act_0_17_1, SUM_WIDTH_0_1) + resize(act_0_18_1, SUM_WIDTH_0_1) + resize(act_0_19_1, SUM_WIDTH_0_1);
        s1_5 <= resize(act_0_20_1, SUM_WIDTH_0_1) + resize(act_0_21_1, SUM_WIDTH_0_1) + resize(act_0_22_1, SUM_WIDTH_0_1) + resize(act_0_23_1, SUM_WIDTH_0_1);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_1 <= s2_0 + s2_1;
      end if;
    end process;
    out0_1 <= saturate(sum_0_1, 6);
  end block;

  -- LAYER 0, ch 2
  gen_l0c2 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_2;
  signal s2_0, s2_1 : sum_t_0_2;
  signal sum_0_2 : sum_t_0_2;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_2.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_2);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_2.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_2);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_2.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_2);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_2.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_2);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_2.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_2);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_2.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_2);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_2.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_2);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_2.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_2);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_2.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_2);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_2.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_2);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_2.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_2);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_2.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_2);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_2.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_2);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_2.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_2);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_2.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_2);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_2.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_2);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_2.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_2);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_2.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_2);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_2.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_2);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_2.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_2);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_2.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_2);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_2.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_2);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_2.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_2);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_2, SUM_WIDTH_0_2) + resize(act_0_1_2, SUM_WIDTH_0_2) + resize(act_0_2_2, SUM_WIDTH_0_2) + resize(act_0_3_2, SUM_WIDTH_0_2);
        s1_1 <= resize(act_0_4_2, SUM_WIDTH_0_2) + resize(act_0_5_2, SUM_WIDTH_0_2) + resize(act_0_6_2, SUM_WIDTH_0_2) + resize(act_0_7_2, SUM_WIDTH_0_2);
        s1_2 <= resize(act_0_8_2, SUM_WIDTH_0_2) + resize(act_0_9_2, SUM_WIDTH_0_2) + resize(act_0_10_2, SUM_WIDTH_0_2) + resize(act_0_11_2, SUM_WIDTH_0_2);
        s1_3 <= resize(act_0_12_2, SUM_WIDTH_0_2) + resize(act_0_13_2, SUM_WIDTH_0_2) + resize(act_0_15_2, SUM_WIDTH_0_2) + resize(act_0_16_2, SUM_WIDTH_0_2);
        s1_4 <= resize(act_0_17_2, SUM_WIDTH_0_2) + resize(act_0_18_2, SUM_WIDTH_0_2) + resize(act_0_19_2, SUM_WIDTH_0_2) + resize(act_0_20_2, SUM_WIDTH_0_2);
        s1_5 <= resize(act_0_21_2, SUM_WIDTH_0_2) + resize(act_0_22_2, SUM_WIDTH_0_2) + resize(act_0_23_2, SUM_WIDTH_0_2);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_2 <= s2_0 + s2_1;
      end if;
    end process;
    out0_2 <= saturate(sum_0_2, 6);
  end block;

  -- LAYER 0, ch 3
  gen_l0c3 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_3;
  signal s2_0, s2_1 : sum_t_0_3;
  signal sum_0_3 : sum_t_0_3;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_3.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_3);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_3.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_3);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_3.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_3);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_3.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_3);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_3.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_3);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_3.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_3);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_3.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_3);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_3.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_3);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_3.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_3);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_3.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_3);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_3.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_3);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_3.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_3);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_3.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_3);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_3.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_3);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_3.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_3);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_3.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_3);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_3.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_3);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_3.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_3);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_3.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_3);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_3.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_3);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_3.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_3);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_3.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_3);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_3.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_3);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_3.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_3);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_3, SUM_WIDTH_0_3) + resize(act_0_1_3, SUM_WIDTH_0_3) + resize(act_0_2_3, SUM_WIDTH_0_3) + resize(act_0_3_3, SUM_WIDTH_0_3);
        s1_1 <= resize(act_0_4_3, SUM_WIDTH_0_3) + resize(act_0_5_3, SUM_WIDTH_0_3) + resize(act_0_6_3, SUM_WIDTH_0_3) + resize(act_0_7_3, SUM_WIDTH_0_3);
        s1_2 <= resize(act_0_8_3, SUM_WIDTH_0_3) + resize(act_0_9_3, SUM_WIDTH_0_3) + resize(act_0_10_3, SUM_WIDTH_0_3) + resize(act_0_11_3, SUM_WIDTH_0_3);
        s1_3 <= resize(act_0_12_3, SUM_WIDTH_0_3) + resize(act_0_13_3, SUM_WIDTH_0_3) + resize(act_0_14_3, SUM_WIDTH_0_3) + resize(act_0_15_3, SUM_WIDTH_0_3);
        s1_4 <= resize(act_0_16_3, SUM_WIDTH_0_3) + resize(act_0_17_3, SUM_WIDTH_0_3) + resize(act_0_18_3, SUM_WIDTH_0_3) + resize(act_0_19_3, SUM_WIDTH_0_3);
        s1_5 <= resize(act_0_20_3, SUM_WIDTH_0_3) + resize(act_0_21_3, SUM_WIDTH_0_3) + resize(act_0_22_3, SUM_WIDTH_0_3) + resize(act_0_23_3, SUM_WIDTH_0_3);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_3 <= s2_0 + s2_1;
      end if;
    end process;
    out0_3 <= saturate(sum_0_3, 6);
  end block;

  -- LAYER 0, ch 4
  gen_l0c4 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_4;
  signal s2_0, s2_1 : sum_t_0_4;
  signal sum_0_4 : sum_t_0_4;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_4.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_4);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_4.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_4);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_4.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_4);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_4.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_4);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_4.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_4);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_4.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_4);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_4.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_4);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_4.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_4);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_4.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_4);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_4.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_4);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_4.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_4);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_4.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_4);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_4.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_4);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_4.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_4);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_4.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_4);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_4.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_4);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_4.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_4);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_4.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_4);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_4.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_4);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_4.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_4);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_4.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_4);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_4.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_4);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_4.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_4);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_4.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_4);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_4, SUM_WIDTH_0_4) + resize(act_0_1_4, SUM_WIDTH_0_4) + resize(act_0_2_4, SUM_WIDTH_0_4) + resize(act_0_3_4, SUM_WIDTH_0_4);
        s1_1 <= resize(act_0_4_4, SUM_WIDTH_0_4) + resize(act_0_5_4, SUM_WIDTH_0_4) + resize(act_0_6_4, SUM_WIDTH_0_4) + resize(act_0_7_4, SUM_WIDTH_0_4);
        s1_2 <= resize(act_0_8_4, SUM_WIDTH_0_4) + resize(act_0_9_4, SUM_WIDTH_0_4) + resize(act_0_10_4, SUM_WIDTH_0_4) + resize(act_0_11_4, SUM_WIDTH_0_4);
        s1_3 <= resize(act_0_12_4, SUM_WIDTH_0_4) + resize(act_0_13_4, SUM_WIDTH_0_4) + resize(act_0_14_4, SUM_WIDTH_0_4) + resize(act_0_15_4, SUM_WIDTH_0_4);
        s1_4 <= resize(act_0_16_4, SUM_WIDTH_0_4) + resize(act_0_17_4, SUM_WIDTH_0_4) + resize(act_0_18_4, SUM_WIDTH_0_4) + resize(act_0_19_4, SUM_WIDTH_0_4);
        s1_5 <= resize(act_0_20_4, SUM_WIDTH_0_4) + resize(act_0_21_4, SUM_WIDTH_0_4) + resize(act_0_22_4, SUM_WIDTH_0_4) + resize(act_0_23_4, SUM_WIDTH_0_4);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_4 <= s2_0 + s2_1;
      end if;
    end process;
    out0_4 <= saturate(sum_0_4, 6);
  end block;

  -- LAYER 0, ch 5
  gen_l0c5 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_5;
  signal s2_0, s2_1 : sum_t_0_5;
  signal sum_0_5 : sum_t_0_5;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_5.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_5);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_5.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_5);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_5.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_5);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_5.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_5);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_5.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_5);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_5.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_5);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_5.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_5);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_5.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_5);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_5.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_5);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_5.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_5);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_5.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_5);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_5.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_5);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_5.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_5);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_5.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_5);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_5.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_5);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_5.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_5);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_5.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_5);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_5.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_5);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_5.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_5);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_5.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_5);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_5.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_5);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_5.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_5);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_5.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_5);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_5.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_5);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_5, SUM_WIDTH_0_5) + resize(act_0_1_5, SUM_WIDTH_0_5) + resize(act_0_2_5, SUM_WIDTH_0_5) + resize(act_0_3_5, SUM_WIDTH_0_5);
        s1_1 <= resize(act_0_4_5, SUM_WIDTH_0_5) + resize(act_0_5_5, SUM_WIDTH_0_5) + resize(act_0_6_5, SUM_WIDTH_0_5) + resize(act_0_7_5, SUM_WIDTH_0_5);
        s1_2 <= resize(act_0_8_5, SUM_WIDTH_0_5) + resize(act_0_9_5, SUM_WIDTH_0_5) + resize(act_0_10_5, SUM_WIDTH_0_5) + resize(act_0_11_5, SUM_WIDTH_0_5);
        s1_3 <= resize(act_0_12_5, SUM_WIDTH_0_5) + resize(act_0_13_5, SUM_WIDTH_0_5) + resize(act_0_14_5, SUM_WIDTH_0_5) + resize(act_0_15_5, SUM_WIDTH_0_5);
        s1_4 <= resize(act_0_16_5, SUM_WIDTH_0_5) + resize(act_0_17_5, SUM_WIDTH_0_5) + resize(act_0_18_5, SUM_WIDTH_0_5) + resize(act_0_19_5, SUM_WIDTH_0_5);
        s1_5 <= resize(act_0_20_5, SUM_WIDTH_0_5) + resize(act_0_21_5, SUM_WIDTH_0_5) + resize(act_0_22_5, SUM_WIDTH_0_5) + resize(act_0_23_5, SUM_WIDTH_0_5);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_5 <= s2_0 + s2_1;
      end if;
    end process;
    out0_5 <= saturate(sum_0_5, 6);
  end block;

  -- LAYER 0, ch 6
  gen_l0c6 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_6;
  signal s2_0, s2_1 : sum_t_0_6;
  signal sum_0_6 : sum_t_0_6;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_6.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_6);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_6.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_6);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_6.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_6);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_6.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_6);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_6.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_6);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_6.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_6);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_6.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_6);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_6.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_6);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_6.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_6);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_6.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_6);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_6.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_6);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_6.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_6);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_6.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_6);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_6.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_6);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_6.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_6);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_6.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_6);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_6.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_6);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_6.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_6);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_6.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_6);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_6.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_6);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_6.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_6);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_6.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_6);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_6.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_6);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_6.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_6);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_6, SUM_WIDTH_0_6) + resize(act_0_1_6, SUM_WIDTH_0_6) + resize(act_0_2_6, SUM_WIDTH_0_6) + resize(act_0_3_6, SUM_WIDTH_0_6);
        s1_1 <= resize(act_0_4_6, SUM_WIDTH_0_6) + resize(act_0_5_6, SUM_WIDTH_0_6) + resize(act_0_6_6, SUM_WIDTH_0_6) + resize(act_0_7_6, SUM_WIDTH_0_6);
        s1_2 <= resize(act_0_8_6, SUM_WIDTH_0_6) + resize(act_0_9_6, SUM_WIDTH_0_6) + resize(act_0_10_6, SUM_WIDTH_0_6) + resize(act_0_11_6, SUM_WIDTH_0_6);
        s1_3 <= resize(act_0_12_6, SUM_WIDTH_0_6) + resize(act_0_13_6, SUM_WIDTH_0_6) + resize(act_0_14_6, SUM_WIDTH_0_6) + resize(act_0_15_6, SUM_WIDTH_0_6);
        s1_4 <= resize(act_0_16_6, SUM_WIDTH_0_6) + resize(act_0_17_6, SUM_WIDTH_0_6) + resize(act_0_18_6, SUM_WIDTH_0_6) + resize(act_0_19_6, SUM_WIDTH_0_6);
        s1_5 <= resize(act_0_20_6, SUM_WIDTH_0_6) + resize(act_0_21_6, SUM_WIDTH_0_6) + resize(act_0_22_6, SUM_WIDTH_0_6) + resize(act_0_23_6, SUM_WIDTH_0_6);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_6 <= s2_0 + s2_1;
      end if;
    end process;
    out0_6 <= saturate(sum_0_6, 6);
  end block;

  -- LAYER 0, ch 7
  gen_l0c7 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_7;
  signal s2_0, s2_1 : sum_t_0_7;
  signal sum_0_7 : sum_t_0_7;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_7.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_7);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_7.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_7);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_7.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_7);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_7.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_7);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_7.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_7);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_7.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_7);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_7.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_7);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_7.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_7);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_7.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_7);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_7.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_7);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_7.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_7);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_7.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_7);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_7.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_7);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_7.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_7);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_7.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_7);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_7.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_7);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_7.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_7);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_7.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_7);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_7.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_7);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_7.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_7);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_7.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_7);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_7.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_7);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_7.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_7);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_7.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_7);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_7, SUM_WIDTH_0_7) + resize(act_0_1_7, SUM_WIDTH_0_7) + resize(act_0_2_7, SUM_WIDTH_0_7) + resize(act_0_3_7, SUM_WIDTH_0_7);
        s1_1 <= resize(act_0_4_7, SUM_WIDTH_0_7) + resize(act_0_5_7, SUM_WIDTH_0_7) + resize(act_0_6_7, SUM_WIDTH_0_7) + resize(act_0_7_7, SUM_WIDTH_0_7);
        s1_2 <= resize(act_0_8_7, SUM_WIDTH_0_7) + resize(act_0_9_7, SUM_WIDTH_0_7) + resize(act_0_10_7, SUM_WIDTH_0_7) + resize(act_0_11_7, SUM_WIDTH_0_7);
        s1_3 <= resize(act_0_12_7, SUM_WIDTH_0_7) + resize(act_0_13_7, SUM_WIDTH_0_7) + resize(act_0_14_7, SUM_WIDTH_0_7) + resize(act_0_15_7, SUM_WIDTH_0_7);
        s1_4 <= resize(act_0_16_7, SUM_WIDTH_0_7) + resize(act_0_17_7, SUM_WIDTH_0_7) + resize(act_0_18_7, SUM_WIDTH_0_7) + resize(act_0_19_7, SUM_WIDTH_0_7);
        s1_5 <= resize(act_0_20_7, SUM_WIDTH_0_7) + resize(act_0_21_7, SUM_WIDTH_0_7) + resize(act_0_22_7, SUM_WIDTH_0_7) + resize(act_0_23_7, SUM_WIDTH_0_7);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_7 <= s2_0 + s2_1;
      end if;
    end process;
    out0_7 <= saturate(sum_0_7, 6);
  end block;

  -- LAYER 0, ch 8
  gen_l0c8 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_8;
  signal s2_0, s2_1 : sum_t_0_8;
  signal sum_0_8 : sum_t_0_8;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_8.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_8);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_8.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_8);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_8.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_8);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_8.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_8);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_8.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_8);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_8.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_8);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_8.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_8);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_8.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_8);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_8.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_8);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_8.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_8);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_8.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_8);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_8.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_8);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_8.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_8);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_8.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_8);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_8.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_8);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_8.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_8);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_8.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_8);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_8.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_8);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_8.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_8);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_8.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_8);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_8.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_8);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_8.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_8);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_8.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_8);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_8.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_8);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_8, SUM_WIDTH_0_8) + resize(act_0_1_8, SUM_WIDTH_0_8) + resize(act_0_2_8, SUM_WIDTH_0_8) + resize(act_0_3_8, SUM_WIDTH_0_8);
        s1_1 <= resize(act_0_4_8, SUM_WIDTH_0_8) + resize(act_0_5_8, SUM_WIDTH_0_8) + resize(act_0_6_8, SUM_WIDTH_0_8) + resize(act_0_7_8, SUM_WIDTH_0_8);
        s1_2 <= resize(act_0_8_8, SUM_WIDTH_0_8) + resize(act_0_9_8, SUM_WIDTH_0_8) + resize(act_0_10_8, SUM_WIDTH_0_8) + resize(act_0_11_8, SUM_WIDTH_0_8);
        s1_3 <= resize(act_0_12_8, SUM_WIDTH_0_8) + resize(act_0_13_8, SUM_WIDTH_0_8) + resize(act_0_14_8, SUM_WIDTH_0_8) + resize(act_0_15_8, SUM_WIDTH_0_8);
        s1_4 <= resize(act_0_16_8, SUM_WIDTH_0_8) + resize(act_0_17_8, SUM_WIDTH_0_8) + resize(act_0_18_8, SUM_WIDTH_0_8) + resize(act_0_19_8, SUM_WIDTH_0_8);
        s1_5 <= resize(act_0_20_8, SUM_WIDTH_0_8) + resize(act_0_21_8, SUM_WIDTH_0_8) + resize(act_0_22_8, SUM_WIDTH_0_8) + resize(act_0_23_8, SUM_WIDTH_0_8);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_8 <= s2_0 + s2_1;
      end if;
    end process;
    out0_8 <= saturate(sum_0_8, 6);
  end block;

  -- LAYER 0, ch 9
  gen_l0c9 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_9;
  signal s2_0, s2_1 : sum_t_0_9;
  signal sum_0_9 : sum_t_0_9;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_9.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_9);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_9.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_9);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_9.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_9);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_9.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_9);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_9.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_9);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_9.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_9);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_9.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_9);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_9.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_9);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_9.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_9);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_9.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_9);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_9.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_9);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_9.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_9);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_9.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_9);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_9.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_9);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_9.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_9);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_9.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_9);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_9.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_9);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_9.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_9);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_9.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_9);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_9.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_9);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_9.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_9);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_9.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_9);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_9.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_9);
    i23 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_9.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_9);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_9, SUM_WIDTH_0_9) + resize(act_0_1_9, SUM_WIDTH_0_9) + resize(act_0_2_9, SUM_WIDTH_0_9) + resize(act_0_3_9, SUM_WIDTH_0_9);
        s1_1 <= resize(act_0_4_9, SUM_WIDTH_0_9) + resize(act_0_5_9, SUM_WIDTH_0_9) + resize(act_0_6_9, SUM_WIDTH_0_9) + resize(act_0_7_9, SUM_WIDTH_0_9);
        s1_2 <= resize(act_0_8_9, SUM_WIDTH_0_9) + resize(act_0_9_9, SUM_WIDTH_0_9) + resize(act_0_10_9, SUM_WIDTH_0_9) + resize(act_0_11_9, SUM_WIDTH_0_9);
        s1_3 <= resize(act_0_12_9, SUM_WIDTH_0_9) + resize(act_0_13_9, SUM_WIDTH_0_9) + resize(act_0_14_9, SUM_WIDTH_0_9) + resize(act_0_15_9, SUM_WIDTH_0_9);
        s1_4 <= resize(act_0_16_9, SUM_WIDTH_0_9) + resize(act_0_17_9, SUM_WIDTH_0_9) + resize(act_0_18_9, SUM_WIDTH_0_9) + resize(act_0_19_9, SUM_WIDTH_0_9);
        s1_5 <= resize(act_0_20_9, SUM_WIDTH_0_9) + resize(act_0_21_9, SUM_WIDTH_0_9) + resize(act_0_22_9, SUM_WIDTH_0_9) + resize(act_0_23_9, SUM_WIDTH_0_9);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_9 <= s2_0 + s2_1;
      end if;
    end process;
    out0_9 <= saturate(sum_0_9, 6);
  end block;

  -- LAYER 0, ch 10
  gen_l0c10 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_10;
  signal s2_0, s2_1 : sum_t_0_10;
  signal sum_0_10 : sum_t_0_10;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_10.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_10);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_10.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_10);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_10.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_10);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_3_10.mem", READ_LATENCY=>0) port map (clk, input(3), act_0_3_10);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_10.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_10);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_10.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_10);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_10.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_10);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_10.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_10);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_10.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_10);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_10.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_10);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_10.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_10);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_10.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_10);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_10.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_10);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_10.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_10);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_10.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_10);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_10.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_10);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_10.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_10);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_10.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_10);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_10.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_10);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_10.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_10);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_10.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_10);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_10.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_10);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_10.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_10);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_10, SUM_WIDTH_0_10) + resize(act_0_1_10, SUM_WIDTH_0_10) + resize(act_0_2_10, SUM_WIDTH_0_10) + resize(act_0_3_10, SUM_WIDTH_0_10);
        s1_1 <= resize(act_0_4_10, SUM_WIDTH_0_10) + resize(act_0_5_10, SUM_WIDTH_0_10) + resize(act_0_6_10, SUM_WIDTH_0_10) + resize(act_0_7_10, SUM_WIDTH_0_10);
        s1_2 <= resize(act_0_8_10, SUM_WIDTH_0_10) + resize(act_0_9_10, SUM_WIDTH_0_10) + resize(act_0_10_10, SUM_WIDTH_0_10) + resize(act_0_11_10, SUM_WIDTH_0_10);
        s1_3 <= resize(act_0_12_10, SUM_WIDTH_0_10) + resize(act_0_13_10, SUM_WIDTH_0_10) + resize(act_0_15_10, SUM_WIDTH_0_10) + resize(act_0_16_10, SUM_WIDTH_0_10);
        s1_4 <= resize(act_0_17_10, SUM_WIDTH_0_10) + resize(act_0_18_10, SUM_WIDTH_0_10) + resize(act_0_19_10, SUM_WIDTH_0_10) + resize(act_0_20_10, SUM_WIDTH_0_10);
        s1_5 <= resize(act_0_21_10, SUM_WIDTH_0_10) + resize(act_0_22_10, SUM_WIDTH_0_10) + resize(act_0_23_10, SUM_WIDTH_0_10);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_10 <= s2_0 + s2_1;
      end if;
    end process;
    out0_10 <= saturate(sum_0_10, 6);
  end block;

  -- LAYER 0, ch 11
  gen_l0c11 : block
  signal s1_0, s1_1, s1_2, s1_3, s1_4, s1_5 : sum_t_0_11;
  signal s2_0, s2_1 : sum_t_0_11;
  signal sum_0_11 : sum_t_0_11;
  begin
    i00 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_0_11.mem", READ_LATENCY=>0) port map (clk, input(0), act_0_0_11);
    i01 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_1_11.mem", READ_LATENCY=>0) port map (clk, input(1), act_0_1_11);
    i02 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_2_11.mem", READ_LATENCY=>0) port map (clk, input(2), act_0_2_11);
    i03 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_4_11.mem", READ_LATENCY=>0) port map (clk, input(4), act_0_4_11);
    i04 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_5_11.mem", READ_LATENCY=>0) port map (clk, input(5), act_0_5_11);
    i05 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_6_11.mem", READ_LATENCY=>0) port map (clk, input(6), act_0_6_11);
    i06 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_7_11.mem", READ_LATENCY=>0) port map (clk, input(7), act_0_7_11);
    i07 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_8_11.mem", READ_LATENCY=>0) port map (clk, input(8), act_0_8_11);
    i08 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_9_11.mem", READ_LATENCY=>0) port map (clk, input(9), act_0_9_11);
    i09 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_10_11.mem", READ_LATENCY=>0) port map (clk, input(10), act_0_10_11);
    i10 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_11_11.mem", READ_LATENCY=>0) port map (clk, input(11), act_0_11_11);
    i11 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_12_11.mem", READ_LATENCY=>0) port map (clk, input(12), act_0_12_11);
    i12 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_13_11.mem", READ_LATENCY=>0) port map (clk, input(13), act_0_13_11);
    i13 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_14_11.mem", READ_LATENCY=>0) port map (clk, input(14), act_0_14_11);
    i14 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_15_11.mem", READ_LATENCY=>0) port map (clk, input(15), act_0_15_11);
    i15 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_16_11.mem", READ_LATENCY=>0) port map (clk, input(16), act_0_16_11);
    i16 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_17_11.mem", READ_LATENCY=>0) port map (clk, input(17), act_0_17_11);
    i17 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_18_11.mem", READ_LATENCY=>0) port map (clk, input(18), act_0_18_11);
    i18 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_19_11.mem", READ_LATENCY=>0) port map (clk, input(19), act_0_19_11);
    i19 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_20_11.mem", READ_LATENCY=>0) port map (clk, input(20), act_0_20_11);
    i20 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_21_11.mem", READ_LATENCY=>0) port map (clk, input(21), act_0_21_11);
    i21 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_22_11.mem", READ_LATENCY=>0) port map (clk, input(22), act_0_22_11);
    i22 : entity work.LUT_0 generic map (MEMFILE=>"lut_0_23_11.mem", READ_LATENCY=>0) port map (clk, input(23), act_0_23_11);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_0_0_11, SUM_WIDTH_0_11) + resize(act_0_1_11, SUM_WIDTH_0_11) + resize(act_0_2_11, SUM_WIDTH_0_11) + resize(act_0_4_11, SUM_WIDTH_0_11);
        s1_1 <= resize(act_0_5_11, SUM_WIDTH_0_11) + resize(act_0_6_11, SUM_WIDTH_0_11) + resize(act_0_7_11, SUM_WIDTH_0_11) + resize(act_0_8_11, SUM_WIDTH_0_11);
        s1_2 <= resize(act_0_9_11, SUM_WIDTH_0_11) + resize(act_0_10_11, SUM_WIDTH_0_11) + resize(act_0_11_11, SUM_WIDTH_0_11) + resize(act_0_12_11, SUM_WIDTH_0_11);
        s1_3 <= resize(act_0_13_11, SUM_WIDTH_0_11) + resize(act_0_14_11, SUM_WIDTH_0_11) + resize(act_0_15_11, SUM_WIDTH_0_11) + resize(act_0_16_11, SUM_WIDTH_0_11);
        s1_4 <= resize(act_0_17_11, SUM_WIDTH_0_11) + resize(act_0_18_11, SUM_WIDTH_0_11) + resize(act_0_19_11, SUM_WIDTH_0_11) + resize(act_0_20_11, SUM_WIDTH_0_11);
        s1_5 <= resize(act_0_21_11, SUM_WIDTH_0_11) + resize(act_0_22_11, SUM_WIDTH_0_11) + resize(act_0_23_11, SUM_WIDTH_0_11);
        -- Stage 2
        s2_0 <= s1_0 + s1_1 + s1_2 + s1_3;
        s2_1 <= s1_4 + s1_5;
        -- Stage 3
        sum_0_11 <= s2_0 + s2_1;
      end if;
    end process;
    out0_11 <= saturate(sum_0_11, 6);
  end block;

  -- Register block for layer 0
  out_layer0_reg : process(clk)
    begin
      if rising_edge(clk) then
        out0_0_reg <= out0_0;
        out0_1_reg <= out0_1;
        out0_2_reg <= out0_2;
        out0_3_reg <= out0_3;
        out0_4_reg <= out0_4;
        out0_5_reg <= out0_5;
        out0_6_reg <= out0_6;
        out0_7_reg <= out0_7;
        out0_8_reg <= out0_8;
        out0_9_reg <= out0_9;
        out0_10_reg <= out0_10;
        out0_11_reg <= out0_11;
      end if;
  end process;

  -- LAYER 1, ch 0
  gen_l1c0 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_0;
  signal sum_1_0 : sum_t_1_0;
  signal osat_1_0 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_0.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_0);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_0.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_0);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_0.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_0);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_0.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_0);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_0.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_0);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_0.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_0);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_0.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_0);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_0.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_0);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_0.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_0);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_0.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_0);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_0.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_0);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_0.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_0);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_0, SUM_WIDTH_1_0) + resize(act_1_1_0, SUM_WIDTH_1_0) + resize(act_1_2_0, SUM_WIDTH_1_0) + resize(act_1_3_0, SUM_WIDTH_1_0);
        s1_1 <= resize(act_1_4_0, SUM_WIDTH_1_0) + resize(act_1_5_0, SUM_WIDTH_1_0) + resize(act_1_6_0, SUM_WIDTH_1_0) + resize(act_1_7_0, SUM_WIDTH_1_0);
        s1_2 <= resize(act_1_8_0, SUM_WIDTH_1_0) + resize(act_1_9_0, SUM_WIDTH_1_0) + resize(act_1_10_0, SUM_WIDTH_1_0) + resize(act_1_11_0, SUM_WIDTH_1_0);
        -- Stage 2
        osat_1_0 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(0) <= osat_1_0;
  end block;

  -- LAYER 1, ch 1
  gen_l1c1 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_1;
  signal sum_1_1 : sum_t_1_1;
  signal osat_1_1 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_1.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_1);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_1.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_1);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_1.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_1);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_1.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_1);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_1.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_1);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_1.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_1);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_1.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_1);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_1.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_1);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_1.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_1);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_1.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_1);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_1.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_1);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_1.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_1);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_1, SUM_WIDTH_1_1) + resize(act_1_1_1, SUM_WIDTH_1_1) + resize(act_1_2_1, SUM_WIDTH_1_1) + resize(act_1_3_1, SUM_WIDTH_1_1);
        s1_1 <= resize(act_1_4_1, SUM_WIDTH_1_1) + resize(act_1_5_1, SUM_WIDTH_1_1) + resize(act_1_6_1, SUM_WIDTH_1_1) + resize(act_1_7_1, SUM_WIDTH_1_1);
        s1_2 <= resize(act_1_8_1, SUM_WIDTH_1_1) + resize(act_1_9_1, SUM_WIDTH_1_1) + resize(act_1_10_1, SUM_WIDTH_1_1) + resize(act_1_11_1, SUM_WIDTH_1_1);
        -- Stage 2
        osat_1_1 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(1) <= osat_1_1;
  end block;

  -- LAYER 1, ch 2
  gen_l1c2 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_2;
  signal sum_1_2 : sum_t_1_2;
  signal osat_1_2 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_2.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_2);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_2.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_2);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_2.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_2);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_2.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_2);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_2.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_2);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_2.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_2);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_2.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_2);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_2.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_2);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_2.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_2);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_2.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_2);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_2.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_2);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_2.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_2);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_2, SUM_WIDTH_1_2) + resize(act_1_1_2, SUM_WIDTH_1_2) + resize(act_1_2_2, SUM_WIDTH_1_2) + resize(act_1_3_2, SUM_WIDTH_1_2);
        s1_1 <= resize(act_1_4_2, SUM_WIDTH_1_2) + resize(act_1_5_2, SUM_WIDTH_1_2) + resize(act_1_6_2, SUM_WIDTH_1_2) + resize(act_1_7_2, SUM_WIDTH_1_2);
        s1_2 <= resize(act_1_8_2, SUM_WIDTH_1_2) + resize(act_1_9_2, SUM_WIDTH_1_2) + resize(act_1_10_2, SUM_WIDTH_1_2) + resize(act_1_11_2, SUM_WIDTH_1_2);
        -- Stage 2
        osat_1_2 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(2) <= osat_1_2;
  end block;

  -- LAYER 1, ch 3
  gen_l1c3 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_3;
  signal sum_1_3 : sum_t_1_3;
  signal osat_1_3 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_3.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_3);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_3.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_3);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_3.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_3);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_3.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_3);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_3.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_3);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_3.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_3);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_3.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_3);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_3.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_3);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_3.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_3);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_3.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_3);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_3.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_3);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_3.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_3);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_3, SUM_WIDTH_1_3) + resize(act_1_1_3, SUM_WIDTH_1_3) + resize(act_1_2_3, SUM_WIDTH_1_3) + resize(act_1_3_3, SUM_WIDTH_1_3);
        s1_1 <= resize(act_1_4_3, SUM_WIDTH_1_3) + resize(act_1_5_3, SUM_WIDTH_1_3) + resize(act_1_6_3, SUM_WIDTH_1_3) + resize(act_1_7_3, SUM_WIDTH_1_3);
        s1_2 <= resize(act_1_8_3, SUM_WIDTH_1_3) + resize(act_1_9_3, SUM_WIDTH_1_3) + resize(act_1_10_3, SUM_WIDTH_1_3) + resize(act_1_11_3, SUM_WIDTH_1_3);
        -- Stage 2
        osat_1_3 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(3) <= osat_1_3;
  end block;

  -- LAYER 1, ch 4
  gen_l1c4 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_4;
  signal sum_1_4 : sum_t_1_4;
  signal osat_1_4 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_4.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_4);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_4.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_4);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_4.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_4);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_4.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_4);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_4.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_4);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_4.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_4);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_4.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_4);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_4.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_4);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_4.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_4);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_4.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_4);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_4.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_4);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_4.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_4);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_4, SUM_WIDTH_1_4) + resize(act_1_1_4, SUM_WIDTH_1_4) + resize(act_1_2_4, SUM_WIDTH_1_4) + resize(act_1_3_4, SUM_WIDTH_1_4);
        s1_1 <= resize(act_1_4_4, SUM_WIDTH_1_4) + resize(act_1_5_4, SUM_WIDTH_1_4) + resize(act_1_6_4, SUM_WIDTH_1_4) + resize(act_1_7_4, SUM_WIDTH_1_4);
        s1_2 <= resize(act_1_8_4, SUM_WIDTH_1_4) + resize(act_1_9_4, SUM_WIDTH_1_4) + resize(act_1_10_4, SUM_WIDTH_1_4) + resize(act_1_11_4, SUM_WIDTH_1_4);
        -- Stage 2
        osat_1_4 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(4) <= osat_1_4;
  end block;

  -- LAYER 1, ch 5
  gen_l1c5 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_5;
  signal sum_1_5 : sum_t_1_5;
  signal osat_1_5 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_5.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_5);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_5.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_5);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_5.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_5);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_5.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_5);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_5.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_5);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_5.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_5);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_5.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_5);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_5.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_5);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_5.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_5);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_5.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_5);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_5.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_5);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_5.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_5);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_5, SUM_WIDTH_1_5) + resize(act_1_1_5, SUM_WIDTH_1_5) + resize(act_1_2_5, SUM_WIDTH_1_5) + resize(act_1_3_5, SUM_WIDTH_1_5);
        s1_1 <= resize(act_1_4_5, SUM_WIDTH_1_5) + resize(act_1_5_5, SUM_WIDTH_1_5) + resize(act_1_6_5, SUM_WIDTH_1_5) + resize(act_1_7_5, SUM_WIDTH_1_5);
        s1_2 <= resize(act_1_8_5, SUM_WIDTH_1_5) + resize(act_1_9_5, SUM_WIDTH_1_5) + resize(act_1_10_5, SUM_WIDTH_1_5) + resize(act_1_11_5, SUM_WIDTH_1_5);
        -- Stage 2
        osat_1_5 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(5) <= osat_1_5;
  end block;

  -- LAYER 1, ch 6
  gen_l1c6 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_6;
  signal sum_1_6 : sum_t_1_6;
  signal osat_1_6 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_6.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_6);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_6.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_6);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_6.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_6);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_6.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_6);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_6.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_6);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_6.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_6);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_6.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_6);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_6.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_6);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_6.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_6);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_6.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_6);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_6.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_6);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_6.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_6);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_6, SUM_WIDTH_1_6) + resize(act_1_1_6, SUM_WIDTH_1_6) + resize(act_1_2_6, SUM_WIDTH_1_6) + resize(act_1_3_6, SUM_WIDTH_1_6);
        s1_1 <= resize(act_1_4_6, SUM_WIDTH_1_6) + resize(act_1_5_6, SUM_WIDTH_1_6) + resize(act_1_6_6, SUM_WIDTH_1_6) + resize(act_1_7_6, SUM_WIDTH_1_6);
        s1_2 <= resize(act_1_8_6, SUM_WIDTH_1_6) + resize(act_1_9_6, SUM_WIDTH_1_6) + resize(act_1_10_6, SUM_WIDTH_1_6) + resize(act_1_11_6, SUM_WIDTH_1_6);
        -- Stage 2
        osat_1_6 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(6) <= osat_1_6;
  end block;

  -- LAYER 1, ch 7
  gen_l1c7 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_7;
  signal sum_1_7 : sum_t_1_7;
  signal osat_1_7 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_7.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_7);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_7.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_7);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_7.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_7);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_7.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_7);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_7.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_7);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_7.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_7);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_7.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_7);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_7.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_7);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_7.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_7);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_7.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_7);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_7.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_7);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_7.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_7);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_7, SUM_WIDTH_1_7) + resize(act_1_1_7, SUM_WIDTH_1_7) + resize(act_1_2_7, SUM_WIDTH_1_7) + resize(act_1_3_7, SUM_WIDTH_1_7);
        s1_1 <= resize(act_1_4_7, SUM_WIDTH_1_7) + resize(act_1_5_7, SUM_WIDTH_1_7) + resize(act_1_6_7, SUM_WIDTH_1_7) + resize(act_1_7_7, SUM_WIDTH_1_7);
        s1_2 <= resize(act_1_8_7, SUM_WIDTH_1_7) + resize(act_1_9_7, SUM_WIDTH_1_7) + resize(act_1_10_7, SUM_WIDTH_1_7) + resize(act_1_11_7, SUM_WIDTH_1_7);
        -- Stage 2
        osat_1_7 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(7) <= osat_1_7;
  end block;

  -- LAYER 1, ch 8
  gen_l1c8 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_8;
  signal sum_1_8 : sum_t_1_8;
  signal osat_1_8 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_8.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_8);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_8.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_8);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_8.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_8);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_8.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_8);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_8.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_8);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_8.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_8);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_8.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_8);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_8.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_8);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_8.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_8);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_8.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_8);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_8.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_8);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_8.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_8);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_8, SUM_WIDTH_1_8) + resize(act_1_1_8, SUM_WIDTH_1_8) + resize(act_1_2_8, SUM_WIDTH_1_8) + resize(act_1_3_8, SUM_WIDTH_1_8);
        s1_1 <= resize(act_1_4_8, SUM_WIDTH_1_8) + resize(act_1_5_8, SUM_WIDTH_1_8) + resize(act_1_6_8, SUM_WIDTH_1_8) + resize(act_1_7_8, SUM_WIDTH_1_8);
        s1_2 <= resize(act_1_8_8, SUM_WIDTH_1_8) + resize(act_1_9_8, SUM_WIDTH_1_8) + resize(act_1_10_8, SUM_WIDTH_1_8) + resize(act_1_11_8, SUM_WIDTH_1_8);
        -- Stage 2
        osat_1_8 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(8) <= osat_1_8;
  end block;

  -- LAYER 1, ch 9
  gen_l1c9 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_9;
  signal sum_1_9 : sum_t_1_9;
  signal osat_1_9 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_9.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_9);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_9.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_9);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_9.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_9);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_9.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_9);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_9.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_9);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_9.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_9);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_9.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_9);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_9.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_9);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_9.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_9);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_9.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_9);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_9.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_9);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_9.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_9);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_9, SUM_WIDTH_1_9) + resize(act_1_1_9, SUM_WIDTH_1_9) + resize(act_1_2_9, SUM_WIDTH_1_9) + resize(act_1_3_9, SUM_WIDTH_1_9);
        s1_1 <= resize(act_1_4_9, SUM_WIDTH_1_9) + resize(act_1_5_9, SUM_WIDTH_1_9) + resize(act_1_6_9, SUM_WIDTH_1_9) + resize(act_1_7_9, SUM_WIDTH_1_9);
        s1_2 <= resize(act_1_8_9, SUM_WIDTH_1_9) + resize(act_1_9_9, SUM_WIDTH_1_9) + resize(act_1_10_9, SUM_WIDTH_1_9) + resize(act_1_11_9, SUM_WIDTH_1_9);
        -- Stage 2
        osat_1_9 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(9) <= osat_1_9;
  end block;

  -- LAYER 1, ch 10
  gen_l1c10 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_10;
  signal sum_1_10 : sum_t_1_10;
  signal osat_1_10 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_10.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_10);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_10.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_10);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_10.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_10);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_10.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_10);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_10.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_10);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_10.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_10);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_10.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_10);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_10.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_10);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_10.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_10);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_10.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_10);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_10.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_10);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_10.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_10);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_10, SUM_WIDTH_1_10) + resize(act_1_1_10, SUM_WIDTH_1_10) + resize(act_1_2_10, SUM_WIDTH_1_10) + resize(act_1_3_10, SUM_WIDTH_1_10);
        s1_1 <= resize(act_1_4_10, SUM_WIDTH_1_10) + resize(act_1_5_10, SUM_WIDTH_1_10) + resize(act_1_6_10, SUM_WIDTH_1_10) + resize(act_1_7_10, SUM_WIDTH_1_10);
        s1_2 <= resize(act_1_8_10, SUM_WIDTH_1_10) + resize(act_1_9_10, SUM_WIDTH_1_10) + resize(act_1_10_10, SUM_WIDTH_1_10) + resize(act_1_11_10, SUM_WIDTH_1_10);
        -- Stage 2
        osat_1_10 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(10) <= osat_1_10;
  end block;

  -- LAYER 1, ch 11
  gen_l1c11 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_11;
  signal sum_1_11 : sum_t_1_11;
  signal osat_1_11 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_11.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_11);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_11.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_11);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_11.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_11);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_11.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_11);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_11.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_11);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_11.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_11);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_11.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_11);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_11.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_11);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_11.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_11);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_11.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_11);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_11.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_11);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_11.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_11);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_11, SUM_WIDTH_1_11) + resize(act_1_1_11, SUM_WIDTH_1_11) + resize(act_1_2_11, SUM_WIDTH_1_11) + resize(act_1_3_11, SUM_WIDTH_1_11);
        s1_1 <= resize(act_1_4_11, SUM_WIDTH_1_11) + resize(act_1_5_11, SUM_WIDTH_1_11) + resize(act_1_6_11, SUM_WIDTH_1_11) + resize(act_1_7_11, SUM_WIDTH_1_11);
        s1_2 <= resize(act_1_8_11, SUM_WIDTH_1_11) + resize(act_1_9_11, SUM_WIDTH_1_11) + resize(act_1_10_11, SUM_WIDTH_1_11) + resize(act_1_11_11, SUM_WIDTH_1_11);
        -- Stage 2
        osat_1_11 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(11) <= osat_1_11;
  end block;

  -- LAYER 1, ch 12
  gen_l1c12 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_12;
  signal sum_1_12 : sum_t_1_12;
  signal osat_1_12 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_12.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_12);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_12.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_12);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_12.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_12);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_12.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_12);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_12.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_12);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_12.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_12);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_12.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_12);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_12.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_12);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_12.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_12);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_12.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_12);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_12.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_12);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_12.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_12);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_12, SUM_WIDTH_1_12) + resize(act_1_1_12, SUM_WIDTH_1_12) + resize(act_1_2_12, SUM_WIDTH_1_12) + resize(act_1_3_12, SUM_WIDTH_1_12);
        s1_1 <= resize(act_1_4_12, SUM_WIDTH_1_12) + resize(act_1_5_12, SUM_WIDTH_1_12) + resize(act_1_6_12, SUM_WIDTH_1_12) + resize(act_1_7_12, SUM_WIDTH_1_12);
        s1_2 <= resize(act_1_8_12, SUM_WIDTH_1_12) + resize(act_1_9_12, SUM_WIDTH_1_12) + resize(act_1_10_12, SUM_WIDTH_1_12) + resize(act_1_11_12, SUM_WIDTH_1_12);
        -- Stage 2
        osat_1_12 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(12) <= osat_1_12;
  end block;

  -- LAYER 1, ch 13
  gen_l1c13 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_13;
  signal sum_1_13 : sum_t_1_13;
  signal osat_1_13 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_13.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_13);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_13.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_13);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_13.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_13);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_13.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_13);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_13.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_13);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_13.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_13);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_13.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_13);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_13.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_13);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_13.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_13);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_13.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_13);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_13.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_13);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_13.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_13);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_13, SUM_WIDTH_1_13) + resize(act_1_1_13, SUM_WIDTH_1_13) + resize(act_1_2_13, SUM_WIDTH_1_13) + resize(act_1_3_13, SUM_WIDTH_1_13);
        s1_1 <= resize(act_1_4_13, SUM_WIDTH_1_13) + resize(act_1_5_13, SUM_WIDTH_1_13) + resize(act_1_6_13, SUM_WIDTH_1_13) + resize(act_1_7_13, SUM_WIDTH_1_13);
        s1_2 <= resize(act_1_8_13, SUM_WIDTH_1_13) + resize(act_1_9_13, SUM_WIDTH_1_13) + resize(act_1_10_13, SUM_WIDTH_1_13) + resize(act_1_11_13, SUM_WIDTH_1_13);
        -- Stage 2
        osat_1_13 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(13) <= osat_1_13;
  end block;

  -- LAYER 1, ch 14
  gen_l1c14 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_14;
  signal sum_1_14 : sum_t_1_14;
  signal osat_1_14 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_14.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_14);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_14.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_14);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_14.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_14);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_14.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_14);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_14.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_14);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_14.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_14);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_14.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_14);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_14.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_14);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_14.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_14);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_14.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_14);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_14.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_14);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_14.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_14);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_14, SUM_WIDTH_1_14) + resize(act_1_1_14, SUM_WIDTH_1_14) + resize(act_1_2_14, SUM_WIDTH_1_14) + resize(act_1_3_14, SUM_WIDTH_1_14);
        s1_1 <= resize(act_1_4_14, SUM_WIDTH_1_14) + resize(act_1_5_14, SUM_WIDTH_1_14) + resize(act_1_6_14, SUM_WIDTH_1_14) + resize(act_1_7_14, SUM_WIDTH_1_14);
        s1_2 <= resize(act_1_8_14, SUM_WIDTH_1_14) + resize(act_1_9_14, SUM_WIDTH_1_14) + resize(act_1_10_14, SUM_WIDTH_1_14) + resize(act_1_11_14, SUM_WIDTH_1_14);
        -- Stage 2
        osat_1_14 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(14) <= osat_1_14;
  end block;

  -- LAYER 1, ch 15
  gen_l1c15 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_15;
  signal sum_1_15 : sum_t_1_15;
  signal osat_1_15 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_15.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_15);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_15.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_15);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_15.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_15);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_15.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_15);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_15.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_15);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_15.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_15);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_15.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_15);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_15.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_15);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_15.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_15);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_15.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_15);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_15.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_15);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_15.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_15);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_15, SUM_WIDTH_1_15) + resize(act_1_1_15, SUM_WIDTH_1_15) + resize(act_1_2_15, SUM_WIDTH_1_15) + resize(act_1_3_15, SUM_WIDTH_1_15);
        s1_1 <= resize(act_1_4_15, SUM_WIDTH_1_15) + resize(act_1_5_15, SUM_WIDTH_1_15) + resize(act_1_6_15, SUM_WIDTH_1_15) + resize(act_1_7_15, SUM_WIDTH_1_15);
        s1_2 <= resize(act_1_8_15, SUM_WIDTH_1_15) + resize(act_1_9_15, SUM_WIDTH_1_15) + resize(act_1_10_15, SUM_WIDTH_1_15) + resize(act_1_11_15, SUM_WIDTH_1_15);
        -- Stage 2
        osat_1_15 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(15) <= osat_1_15;
  end block;

  -- LAYER 1, ch 16
  gen_l1c16 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_16;
  signal sum_1_16 : sum_t_1_16;
  signal osat_1_16 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_16.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_16);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_16.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_16);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_16.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_16);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_16.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_16);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_16.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_16);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_16.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_16);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_16.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_16);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_16.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_16);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_16.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_16);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_16.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_16);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_16.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_16);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_16.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_16);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_16, SUM_WIDTH_1_16) + resize(act_1_1_16, SUM_WIDTH_1_16) + resize(act_1_2_16, SUM_WIDTH_1_16) + resize(act_1_3_16, SUM_WIDTH_1_16);
        s1_1 <= resize(act_1_4_16, SUM_WIDTH_1_16) + resize(act_1_5_16, SUM_WIDTH_1_16) + resize(act_1_6_16, SUM_WIDTH_1_16) + resize(act_1_7_16, SUM_WIDTH_1_16);
        s1_2 <= resize(act_1_8_16, SUM_WIDTH_1_16) + resize(act_1_9_16, SUM_WIDTH_1_16) + resize(act_1_10_16, SUM_WIDTH_1_16) + resize(act_1_11_16, SUM_WIDTH_1_16);
        -- Stage 2
        osat_1_16 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(16) <= osat_1_16;
  end block;

  -- LAYER 1, ch 17
  gen_l1c17 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_17;
  signal sum_1_17 : sum_t_1_17;
  signal osat_1_17 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_17.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_17);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_17.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_17);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_17.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_17);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_17.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_17);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_17.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_17);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_17.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_17);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_17.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_17);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_17.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_17);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_17.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_17);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_17.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_17);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_17.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_17);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_17.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_17);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_17, SUM_WIDTH_1_17) + resize(act_1_1_17, SUM_WIDTH_1_17) + resize(act_1_2_17, SUM_WIDTH_1_17) + resize(act_1_3_17, SUM_WIDTH_1_17);
        s1_1 <= resize(act_1_4_17, SUM_WIDTH_1_17) + resize(act_1_5_17, SUM_WIDTH_1_17) + resize(act_1_6_17, SUM_WIDTH_1_17) + resize(act_1_7_17, SUM_WIDTH_1_17);
        s1_2 <= resize(act_1_8_17, SUM_WIDTH_1_17) + resize(act_1_9_17, SUM_WIDTH_1_17) + resize(act_1_10_17, SUM_WIDTH_1_17) + resize(act_1_11_17, SUM_WIDTH_1_17);
        -- Stage 2
        osat_1_17 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(17) <= osat_1_17;
  end block;

  -- LAYER 1, ch 18
  gen_l1c18 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_18;
  signal sum_1_18 : sum_t_1_18;
  signal osat_1_18 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_18.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_18);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_18.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_18);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_18.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_18);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_18.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_18);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_18.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_18);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_18.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_18);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_18.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_18);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_18.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_18);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_18.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_18);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_18.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_18);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_18.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_18);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_18.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_18);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_18, SUM_WIDTH_1_18) + resize(act_1_1_18, SUM_WIDTH_1_18) + resize(act_1_2_18, SUM_WIDTH_1_18) + resize(act_1_3_18, SUM_WIDTH_1_18);
        s1_1 <= resize(act_1_4_18, SUM_WIDTH_1_18) + resize(act_1_5_18, SUM_WIDTH_1_18) + resize(act_1_6_18, SUM_WIDTH_1_18) + resize(act_1_7_18, SUM_WIDTH_1_18);
        s1_2 <= resize(act_1_8_18, SUM_WIDTH_1_18) + resize(act_1_9_18, SUM_WIDTH_1_18) + resize(act_1_10_18, SUM_WIDTH_1_18) + resize(act_1_11_18, SUM_WIDTH_1_18);
        -- Stage 2
        osat_1_18 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(18) <= osat_1_18;
  end block;

  -- LAYER 1, ch 19
  gen_l1c19 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_19;
  signal sum_1_19 : sum_t_1_19;
  signal osat_1_19 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_19.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_19);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_19.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_19);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_19.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_19);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_19.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_19);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_19.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_19);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_19.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_19);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_19.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_19);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_19.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_19);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_19.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_19);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_19.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_19);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_19.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_19);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_19.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_19);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_19, SUM_WIDTH_1_19) + resize(act_1_1_19, SUM_WIDTH_1_19) + resize(act_1_2_19, SUM_WIDTH_1_19) + resize(act_1_3_19, SUM_WIDTH_1_19);
        s1_1 <= resize(act_1_4_19, SUM_WIDTH_1_19) + resize(act_1_5_19, SUM_WIDTH_1_19) + resize(act_1_6_19, SUM_WIDTH_1_19) + resize(act_1_7_19, SUM_WIDTH_1_19);
        s1_2 <= resize(act_1_8_19, SUM_WIDTH_1_19) + resize(act_1_9_19, SUM_WIDTH_1_19) + resize(act_1_10_19, SUM_WIDTH_1_19) + resize(act_1_11_19, SUM_WIDTH_1_19);
        -- Stage 2
        osat_1_19 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(19) <= osat_1_19;
  end block;

  -- LAYER 1, ch 20
  gen_l1c20 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_20;
  signal sum_1_20 : sum_t_1_20;
  signal osat_1_20 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_20.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_20);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_20.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_20);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_20.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_20);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_20.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_20);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_20.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_20);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_20.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_20);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_20.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_20);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_20.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_20);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_20.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_20);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_20.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_20);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_20.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_20);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_20.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_20);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_20, SUM_WIDTH_1_20) + resize(act_1_1_20, SUM_WIDTH_1_20) + resize(act_1_2_20, SUM_WIDTH_1_20) + resize(act_1_3_20, SUM_WIDTH_1_20);
        s1_1 <= resize(act_1_4_20, SUM_WIDTH_1_20) + resize(act_1_5_20, SUM_WIDTH_1_20) + resize(act_1_6_20, SUM_WIDTH_1_20) + resize(act_1_7_20, SUM_WIDTH_1_20);
        s1_2 <= resize(act_1_8_20, SUM_WIDTH_1_20) + resize(act_1_9_20, SUM_WIDTH_1_20) + resize(act_1_10_20, SUM_WIDTH_1_20) + resize(act_1_11_20, SUM_WIDTH_1_20);
        -- Stage 2
        osat_1_20 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(20) <= osat_1_20;
  end block;

  -- LAYER 1, ch 21
  gen_l1c21 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_21;
  signal sum_1_21 : sum_t_1_21;
  signal osat_1_21 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_21.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_21);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_21.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_21);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_21.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_21);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_21.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_21);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_21.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_21);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_21.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_21);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_21.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_21);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_21.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_21);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_21.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_21);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_21.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_21);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_21.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_21);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_21.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_21);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_21, SUM_WIDTH_1_21) + resize(act_1_1_21, SUM_WIDTH_1_21) + resize(act_1_2_21, SUM_WIDTH_1_21) + resize(act_1_3_21, SUM_WIDTH_1_21);
        s1_1 <= resize(act_1_4_21, SUM_WIDTH_1_21) + resize(act_1_5_21, SUM_WIDTH_1_21) + resize(act_1_6_21, SUM_WIDTH_1_21) + resize(act_1_7_21, SUM_WIDTH_1_21);
        s1_2 <= resize(act_1_8_21, SUM_WIDTH_1_21) + resize(act_1_9_21, SUM_WIDTH_1_21) + resize(act_1_10_21, SUM_WIDTH_1_21) + resize(act_1_11_21, SUM_WIDTH_1_21);
        -- Stage 2
        osat_1_21 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(21) <= osat_1_21;
  end block;

  -- LAYER 1, ch 22
  gen_l1c22 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_22;
  signal sum_1_22 : sum_t_1_22;
  signal osat_1_22 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_22.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_22);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_22.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_22);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_22.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_22);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_22.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_22);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_22.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_22);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_22.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_22);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_22.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_22);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_22.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_22);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_22.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_22);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_22.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_22);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_22.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_22);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_22.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_22);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_22, SUM_WIDTH_1_22) + resize(act_1_1_22, SUM_WIDTH_1_22) + resize(act_1_2_22, SUM_WIDTH_1_22) + resize(act_1_3_22, SUM_WIDTH_1_22);
        s1_1 <= resize(act_1_4_22, SUM_WIDTH_1_22) + resize(act_1_5_22, SUM_WIDTH_1_22) + resize(act_1_6_22, SUM_WIDTH_1_22) + resize(act_1_7_22, SUM_WIDTH_1_22);
        s1_2 <= resize(act_1_8_22, SUM_WIDTH_1_22) + resize(act_1_9_22, SUM_WIDTH_1_22) + resize(act_1_10_22, SUM_WIDTH_1_22) + resize(act_1_11_22, SUM_WIDTH_1_22);
        -- Stage 2
        osat_1_22 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(22) <= osat_1_22;
  end block;

  -- LAYER 1, ch 23
  gen_l1c23 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_23;
  signal sum_1_23 : sum_t_1_23;
  signal osat_1_23 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_23.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_23);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_23.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_23);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_23.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_23);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_23.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_23);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_23.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_23);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_23.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_23);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_23.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_23);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_23.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_23);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_23.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_23);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_23.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_23);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_23.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_23);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_23.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_23);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_23, SUM_WIDTH_1_23) + resize(act_1_1_23, SUM_WIDTH_1_23) + resize(act_1_2_23, SUM_WIDTH_1_23) + resize(act_1_3_23, SUM_WIDTH_1_23);
        s1_1 <= resize(act_1_4_23, SUM_WIDTH_1_23) + resize(act_1_5_23, SUM_WIDTH_1_23) + resize(act_1_6_23, SUM_WIDTH_1_23) + resize(act_1_7_23, SUM_WIDTH_1_23);
        s1_2 <= resize(act_1_8_23, SUM_WIDTH_1_23) + resize(act_1_9_23, SUM_WIDTH_1_23) + resize(act_1_10_23, SUM_WIDTH_1_23) + resize(act_1_11_23, SUM_WIDTH_1_23);
        -- Stage 2
        osat_1_23 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(23) <= osat_1_23;
  end block;

  -- LAYER 1, ch 24
  gen_l1c24 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_24;
  signal sum_1_24 : sum_t_1_24;
  signal osat_1_24 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_24.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_24);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_24.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_24);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_24.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_24);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_24.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_24);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_24.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_24);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_24.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_24);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_24.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_24);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_24.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_24);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_24.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_24);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_24.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_24);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_24.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_24);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_24.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_24);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_24, SUM_WIDTH_1_24) + resize(act_1_1_24, SUM_WIDTH_1_24) + resize(act_1_2_24, SUM_WIDTH_1_24) + resize(act_1_3_24, SUM_WIDTH_1_24);
        s1_1 <= resize(act_1_4_24, SUM_WIDTH_1_24) + resize(act_1_5_24, SUM_WIDTH_1_24) + resize(act_1_6_24, SUM_WIDTH_1_24) + resize(act_1_7_24, SUM_WIDTH_1_24);
        s1_2 <= resize(act_1_8_24, SUM_WIDTH_1_24) + resize(act_1_9_24, SUM_WIDTH_1_24) + resize(act_1_10_24, SUM_WIDTH_1_24) + resize(act_1_11_24, SUM_WIDTH_1_24);
        -- Stage 2
        osat_1_24 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(24) <= osat_1_24;
  end block;

  -- LAYER 1, ch 25
  gen_l1c25 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_25;
  signal sum_1_25 : sum_t_1_25;
  signal osat_1_25 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_25.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_25);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_25.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_25);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_25.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_25);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_25.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_25);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_25.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_25);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_25.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_25);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_25.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_25);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_25.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_25);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_25.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_25);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_25.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_25);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_25.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_25);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_25.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_25);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_25, SUM_WIDTH_1_25) + resize(act_1_1_25, SUM_WIDTH_1_25) + resize(act_1_2_25, SUM_WIDTH_1_25) + resize(act_1_3_25, SUM_WIDTH_1_25);
        s1_1 <= resize(act_1_4_25, SUM_WIDTH_1_25) + resize(act_1_5_25, SUM_WIDTH_1_25) + resize(act_1_6_25, SUM_WIDTH_1_25) + resize(act_1_7_25, SUM_WIDTH_1_25);
        s1_2 <= resize(act_1_8_25, SUM_WIDTH_1_25) + resize(act_1_9_25, SUM_WIDTH_1_25) + resize(act_1_10_25, SUM_WIDTH_1_25) + resize(act_1_11_25, SUM_WIDTH_1_25);
        -- Stage 2
        osat_1_25 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(25) <= osat_1_25;
  end block;

  -- LAYER 1, ch 26
  gen_l1c26 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_26;
  signal sum_1_26 : sum_t_1_26;
  signal osat_1_26 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_26.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_26);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_26.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_26);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_26.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_26);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_26.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_26);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_26.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_26);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_26.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_26);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_26.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_26);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_26.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_26);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_26.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_26);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_26.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_26);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_26.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_26);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_26.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_26);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_26, SUM_WIDTH_1_26) + resize(act_1_1_26, SUM_WIDTH_1_26) + resize(act_1_2_26, SUM_WIDTH_1_26) + resize(act_1_3_26, SUM_WIDTH_1_26);
        s1_1 <= resize(act_1_4_26, SUM_WIDTH_1_26) + resize(act_1_5_26, SUM_WIDTH_1_26) + resize(act_1_6_26, SUM_WIDTH_1_26) + resize(act_1_7_26, SUM_WIDTH_1_26);
        s1_2 <= resize(act_1_8_26, SUM_WIDTH_1_26) + resize(act_1_9_26, SUM_WIDTH_1_26) + resize(act_1_10_26, SUM_WIDTH_1_26) + resize(act_1_11_26, SUM_WIDTH_1_26);
        -- Stage 2
        osat_1_26 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(26) <= osat_1_26;
  end block;

  -- LAYER 1, ch 27
  gen_l1c27 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_27;
  signal sum_1_27 : sum_t_1_27;
  signal osat_1_27 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_27.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_27);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_27.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_27);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_27.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_27);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_27.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_27);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_27.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_27);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_27.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_27);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_27.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_27);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_27.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_27);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_27.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_27);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_27.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_27);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_27.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_27);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_27.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_27);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_27, SUM_WIDTH_1_27) + resize(act_1_1_27, SUM_WIDTH_1_27) + resize(act_1_2_27, SUM_WIDTH_1_27) + resize(act_1_3_27, SUM_WIDTH_1_27);
        s1_1 <= resize(act_1_4_27, SUM_WIDTH_1_27) + resize(act_1_5_27, SUM_WIDTH_1_27) + resize(act_1_6_27, SUM_WIDTH_1_27) + resize(act_1_7_27, SUM_WIDTH_1_27);
        s1_2 <= resize(act_1_8_27, SUM_WIDTH_1_27) + resize(act_1_9_27, SUM_WIDTH_1_27) + resize(act_1_10_27, SUM_WIDTH_1_27) + resize(act_1_11_27, SUM_WIDTH_1_27);
        -- Stage 2
        osat_1_27 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(27) <= osat_1_27;
  end block;

  -- LAYER 1, ch 28
  gen_l1c28 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_28;
  signal sum_1_28 : sum_t_1_28;
  signal osat_1_28 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_28.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_28);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_28.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_28);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_28.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_28);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_28.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_28);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_28.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_28);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_28.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_28);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_28.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_28);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_28.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_28);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_28.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_28);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_28.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_28);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_28.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_28);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_28.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_28);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_28, SUM_WIDTH_1_28) + resize(act_1_1_28, SUM_WIDTH_1_28) + resize(act_1_2_28, SUM_WIDTH_1_28) + resize(act_1_3_28, SUM_WIDTH_1_28);
        s1_1 <= resize(act_1_4_28, SUM_WIDTH_1_28) + resize(act_1_5_28, SUM_WIDTH_1_28) + resize(act_1_6_28, SUM_WIDTH_1_28) + resize(act_1_7_28, SUM_WIDTH_1_28);
        s1_2 <= resize(act_1_8_28, SUM_WIDTH_1_28) + resize(act_1_9_28, SUM_WIDTH_1_28) + resize(act_1_10_28, SUM_WIDTH_1_28) + resize(act_1_11_28, SUM_WIDTH_1_28);
        -- Stage 2
        osat_1_28 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(28) <= osat_1_28;
  end block;

  -- LAYER 1, ch 29
  gen_l1c29 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_29;
  signal sum_1_29 : sum_t_1_29;
  signal osat_1_29 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_29.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_29);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_29.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_29);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_29.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_29);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_29.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_29);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_29.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_29);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_29.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_29);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_29.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_29);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_29.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_29);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_29.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_29);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_29.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_29);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_29.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_29);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_29.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_29);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_29, SUM_WIDTH_1_29) + resize(act_1_1_29, SUM_WIDTH_1_29) + resize(act_1_2_29, SUM_WIDTH_1_29) + resize(act_1_3_29, SUM_WIDTH_1_29);
        s1_1 <= resize(act_1_4_29, SUM_WIDTH_1_29) + resize(act_1_5_29, SUM_WIDTH_1_29) + resize(act_1_6_29, SUM_WIDTH_1_29) + resize(act_1_7_29, SUM_WIDTH_1_29);
        s1_2 <= resize(act_1_8_29, SUM_WIDTH_1_29) + resize(act_1_9_29, SUM_WIDTH_1_29) + resize(act_1_10_29, SUM_WIDTH_1_29) + resize(act_1_11_29, SUM_WIDTH_1_29);
        -- Stage 2
        osat_1_29 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(29) <= osat_1_29;
  end block;

  -- LAYER 1, ch 30
  gen_l1c30 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_30;
  signal sum_1_30 : sum_t_1_30;
  signal osat_1_30 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_30.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_30);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_30.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_30);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_30.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_30);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_30.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_30);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_30.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_30);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_30.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_30);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_30.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_30);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_30.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_30);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_30.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_30);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_30.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_30);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_30.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_30);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_30.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_30);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_30, SUM_WIDTH_1_30) + resize(act_1_1_30, SUM_WIDTH_1_30) + resize(act_1_2_30, SUM_WIDTH_1_30) + resize(act_1_3_30, SUM_WIDTH_1_30);
        s1_1 <= resize(act_1_4_30, SUM_WIDTH_1_30) + resize(act_1_5_30, SUM_WIDTH_1_30) + resize(act_1_6_30, SUM_WIDTH_1_30) + resize(act_1_7_30, SUM_WIDTH_1_30);
        s1_2 <= resize(act_1_8_30, SUM_WIDTH_1_30) + resize(act_1_9_30, SUM_WIDTH_1_30) + resize(act_1_10_30, SUM_WIDTH_1_30) + resize(act_1_11_30, SUM_WIDTH_1_30);
        -- Stage 2
        osat_1_30 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(30) <= osat_1_30;
  end block;

  -- LAYER 1, ch 31
  gen_l1c31 : block
  signal s1_0, s1_1, s1_2 : sum_t_1_31;
  signal sum_1_31 : sum_t_1_31;
  signal osat_1_31 : output_t;
  begin
    i00 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_0_31.mem", READ_LATENCY=>0) port map (clk, out0_0_reg, act_1_0_31);
    i01 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_1_31.mem", READ_LATENCY=>0) port map (clk, out0_1_reg, act_1_1_31);
    i02 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_2_31.mem", READ_LATENCY=>0) port map (clk, out0_2_reg, act_1_2_31);
    i03 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_3_31.mem", READ_LATENCY=>0) port map (clk, out0_3_reg, act_1_3_31);
    i04 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_4_31.mem", READ_LATENCY=>0) port map (clk, out0_4_reg, act_1_4_31);
    i05 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_5_31.mem", READ_LATENCY=>0) port map (clk, out0_5_reg, act_1_5_31);
    i06 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_6_31.mem", READ_LATENCY=>0) port map (clk, out0_6_reg, act_1_6_31);
    i07 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_7_31.mem", READ_LATENCY=>0) port map (clk, out0_7_reg, act_1_7_31);
    i08 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_8_31.mem", READ_LATENCY=>0) port map (clk, out0_8_reg, act_1_8_31);
    i09 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_9_31.mem", READ_LATENCY=>0) port map (clk, out0_9_reg, act_1_9_31);
    i10 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_10_31.mem", READ_LATENCY=>0) port map (clk, out0_10_reg, act_1_10_31);
    i11 : entity work.LUT_1 generic map (MEMFILE=>"lut_1_11_31.mem", READ_LATENCY=>0) port map (clk, out0_11_reg, act_1_11_31);
    adder_tree : process(clk)
    begin
      if rising_edge(clk) then
        -- Stage 1
        s1_0 <= resize(act_1_0_31, SUM_WIDTH_1_31) + resize(act_1_1_31, SUM_WIDTH_1_31) + resize(act_1_2_31, SUM_WIDTH_1_31) + resize(act_1_3_31, SUM_WIDTH_1_31);
        s1_1 <= resize(act_1_4_31, SUM_WIDTH_1_31) + resize(act_1_5_31, SUM_WIDTH_1_31) + resize(act_1_6_31, SUM_WIDTH_1_31) + resize(act_1_7_31, SUM_WIDTH_1_31);
        s1_2 <= resize(act_1_8_31, SUM_WIDTH_1_31) + resize(act_1_9_31, SUM_WIDTH_1_31) + resize(act_1_10_31, SUM_WIDTH_1_31) + resize(act_1_11_31, SUM_WIDTH_1_31);
        -- Stage 2
        osat_1_31 <= saturate(s1_0 + s1_1 + s1_2, 6);
      end if;
    end process;
    output(31) <= osat_1_31;
  end block;

end architecture;