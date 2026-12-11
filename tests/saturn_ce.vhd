library ieee;
use ieee.std_logic_1164.all;
use std.env.all;
entity saturn_ce is end;
architecture test of saturn_ce is
    type freqs is array (0 to 3) of integer;
    constant rates : freqs := (53748200,57272800,53375000,56875000);
    signal clk,rst,scsp,smpc,cd,cdd : std_logic := '0';
    signal hz : integer := rates(0);
begin
    clk <= not clk after 5 ns;
    s : entity work.CEGen port map(clk,rst,hz,'1',45158400,scsp);
    p : entity work.CEGen port map(clk,rst,45158400,scsp,4000000,smpc);
    c : entity work.CEGen port map(clk,rst,45158400,scsp,40000000,cd);
    d : entity work.CEGen port map(clk,rst,45158400,scsp,176400,cdd);
    process
        variable a,b,cnt,disk : integer;
        variable n : integer;
    begin
        for index in rates'range loop
            rst <= '0'; hz <= rates(index);
            wait until falling_edge(clk);
            a:=0; b:=0; cnt:=0; disk:=0;
            rst <= '1';
            for i in 1 to 100000 loop
                wait until falling_edge(clk);
                if scsp='1' then a:=a+1; end if;
                if smpc='1' then b:=b+1; end if;
                if cd='1' then cnt:=cnt+1; end if;
                if cdd='1' then disk:=disk+1; end if;
            end loop;
            n := integer(real(99999)*45158400.0/real(hz)-0.5);
            assert a=integer(100000.0*45158400.0/real(hz)-0.5) severity failure;
            assert b=integer(real(n)*4000000.0/45158400.0-0.5) severity failure;
            assert cnt=integer(real(n)*40000000.0/45158400.0-0.5) severity failure;
            assert disk=integer(real(n)*176400.0/45158400.0-0.5) severity failure;
            report "PASS " & integer'image(hz) & " SCSP/SMPC/CD/CDD " & integer'image(a)
                & "/" & integer'image(b) & "/" & integer'image(cnt) & "/" & integer'image(disk);
        end loop;
        stop;
    end process;
end;
