-- Testbench for streaming latency and throughput of the KANELE KAN core.
-- Driven vectors from vectors_in.txt, checked against vectors_out.txt.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

library work;
use work.PkgKAN.all;

entity tb_kan_stream is
  generic (LATENCY : natural := 16);
end entity;

architecture sim of tb_kan_stream is
  signal clk  : std_logic := '0';
  constant TCLK : time := 10 ns;
  signal din  : input_vec_t := (others => (others => '0'));
  signal dout : output_vec_t;
begin
  clk <= not clk after TCLK/2;

  UUT : entity work.KAN port map (clk => clk, en => '1', input => din, output => dout);

  stim : process
    file fin  : text open read_mode is "vectors_in.txt";
    file fout : text open read_mode is "vectors_out.txt";
    variable l_in, l_out : line;
    variable val : integer;
    variable expv : output_vec_t;
    variable prev : output_vec_t := (others => (others => '0'));
    variable n_drv, n_chk, errs, same_as_prev : integer := 0;
    variable c : integer := 0;
    variable done_drv : boolean := false;
  begin
    for k in 0 to 3 loop wait until rising_edge(clk); end loop;
    loop
      wait until rising_edge(clk);
      wait for 1 ns;
      -- check the vector driven LATENCY edges ago
      if c >= LATENCY and n_chk < n_drv then
        readline(fout, l_out);
        for i in expv'range loop
          read(l_out, val);
          expv(i) := to_signed(val, expv(i)'length);
        end loop;
        if n_chk > 0 and expv = prev then
          same_as_prev := same_as_prev + 1;
        end if;
        prev := expv;
        for i in dout'range loop
          if dout(i) /= expv(i) then
            errs := errs + 1;
            if errs <= 5 then
              report "Mismatch vec=" & integer'image(n_chk) & " out[" & integer'image(i)
                & "] got=" & integer'image(to_integer(dout(i)))
                & " exp=" & integer'image(to_integer(expv(i))) severity warning;
            end if;
          end if;
        end loop;
        n_chk := n_chk + 1;
      end if;
      -- drive the next vector (one per cycle)
      if not endfile(fin) then
        readline(fin, l_in);
        for i in din'range loop
          read(l_in, val);
          din(i) <= to_unsigned(val, din(i)'length);
        end loop;
        n_drv := n_drv + 1;
      else
        done_drv := true;
      end if;
      c := c + 1;
      exit when done_drv and n_chk = n_drv;
    end loop;
    report "stream: " & integer'image(n_chk) & " vectors at 1/cycle, LATENCY="
      & integer'image(LATENCY) & ", consecutive identical expected outputs="
      & integer'image(same_as_prev) severity note;
    if errs = 0 then
      report "STREAM TEST PASSED (exact latency " & integer'image(LATENCY) & ")" severity note;
    else
      report "STREAM TEST FAILED: " & integer'image(errs) & " output mismatches" severity failure;
    end if;
    wait;
  end process;
end architecture;
