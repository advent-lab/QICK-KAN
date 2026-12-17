-- Auto-generated: flat-port wrapper around the KANELE KAN entity,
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
