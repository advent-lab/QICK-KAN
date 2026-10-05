-- Minimal xpm.vcomponents package stub (component declaration only) so that
-- LUT.vhd's "library xpm; use xpm.vcomponents.all;" resolves under GHDL.
library ieee;
use ieee.std_logic_1164.all;

package vcomponents is
  component xpm_memory_sprom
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
  end component;
end package;
