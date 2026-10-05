-- Behavioral stub of Xilinx XPM xpm_memory_sprom for GHDL simulation of the
-- KANELE KAN core (which reads its LUT truth tables through this macro).
-- Implements only what LUT.vhd uses: MEMORY_INIT_FILE hex init (one hex word
-- per line, (width+3)/4 nibbles, as written by KAN_LUT.write_mem_files) and
-- READ_LATENCY_A = 1 (registered read port) or 0 (combinational read; valid
-- for MEMORY_PRIMITIVE = "distributed", the edge-ROM read-latency option of
-- rtl/templates.set_kan_rom_latency).
-- Compile into a library named "xpm" together with the vcomponents package
-- below, so LUT.vhd's component instantiation default-binds to it.

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity xpm_memory_sprom is
  generic (
    ADDR_WIDTH_A        : integer := 6;
    AUTO_SLEEP_TIME     : integer := 0;
    CASCADE_HEIGHT      : integer := 0;
    ECC_MODE            : string  := "no_ecc";
    MEMORY_INIT_FILE    : string  := "none";
    MEMORY_INIT_PARAM   : string  := "";
    MEMORY_OPTIMIZATION : string  := "true";
    MEMORY_PRIMITIVE    : string  := "auto";
    MEMORY_SIZE         : integer := 2048;
    MESSAGE_CONTROL     : integer := 0;
    READ_DATA_WIDTH_A   : integer := 32;
    READ_LATENCY_A      : integer := 2;
    READ_RESET_VALUE_A  : string  := "0";
    RST_MODE_A          : string  := "SYNC";
    SIM_ASSERT_CHK      : integer := 0;
    USE_MEM_INIT        : integer := 1;
    USE_MEM_INIT_MMI    : integer := 0;
    WAKEUP_TIME         : string  := "disable_sleep"
  );
  port (
    addra          : in  std_logic_vector(ADDR_WIDTH_A-1 downto 0);
    clka           : in  std_logic;
    ena            : in  std_logic := '1';
    regcea         : in  std_logic := '1';
    rsta           : in  std_logic := '0';
    sleep          : in  std_logic := '0';
    injectdbiterra : in  std_logic := '0';
    injectsbiterra : in  std_logic := '0';
    dbiterra       : out std_logic;
    sbiterra       : out std_logic;
    douta          : out std_logic_vector(READ_DATA_WIDTH_A-1 downto 0)
  );
end entity;

architecture behavioral of xpm_memory_sprom is
  constant DEPTH   : integer := MEMORY_SIZE / READ_DATA_WIDTH_A;
  constant NIBBLES : integer := (READ_DATA_WIDTH_A + 3) / 4;
  type rom_t is array (0 to DEPTH-1) of
    std_logic_vector(READ_DATA_WIDTH_A-1 downto 0);

  impure function init_rom return rom_t is
    file     f    : text;
    variable l    : line;
    variable wide : std_logic_vector(NIBBLES*4-1 downto 0);
    variable rom  : rom_t := (others => (others => '0'));
    variable i    : integer := 0;
    variable ok   : boolean;
  begin
    assert READ_LATENCY_A = 1 or READ_LATENCY_A = 0
      report "xpm_memory_sprom stub supports READ_LATENCY_A in {0, 1} only"
      severity failure;
    assert READ_LATENCY_A = 1 or MEMORY_PRIMITIVE = "distributed"
      report "READ_LATENCY_A = 0 is only valid for distributed memory"
      severity failure;
    if MEMORY_INIT_FILE /= "none" and MEMORY_INIT_FILE /= "" then
      file_open(f, MEMORY_INIT_FILE, read_mode);
      while not endfile(f) and i < DEPTH loop
        readline(f, l);
        if l'length > 0 then
          hread(l, wide, ok);
          assert ok report "bad hex line in " & MEMORY_INIT_FILE
            severity failure;
          rom(i) := wide(READ_DATA_WIDTH_A-1 downto 0);
          i := i + 1;
        end if;
      end loop;
      file_close(f);
    end if;
    return rom;
  end function;

  constant ROM : rom_t := init_rom;
  signal q_reg : std_logic_vector(READ_DATA_WIDTH_A-1 downto 0)
               := (others => '0');
begin
  dbiterra <= '0';
  sbiterra <= '0';

  process (clka)
  begin
    if rising_edge(clka) then
      if ena = '1' then
        q_reg <= ROM(to_integer(unsigned(addra)));
      end if;
    end if;
  end process;

  douta <= q_reg when READ_LATENCY_A = 1 else ROM(to_integer(unsigned(addra)));
end architecture;
