import os
from pathlib import Path
import random

import cocotb
from cocotb.triggers import Timer
import numpy as np
from mister_gamma.component import Geometry, read_lut


@cocotb.test()
async def transactions(d):
    rnd = random.Random(0x5a77)
    trace = [list(map(int,row.split())) for row in Path(os.environ['TRACE']).read_text().splitlines()]
    table = read_lut(os.environ['PROFILE_MCL'])
    d.clk.value=d.sel.value=d.strobe.value=d.din.value=d.vs.value=0
    d.pal.value=d.dotsel.value=d.CLK_50M.value=d.cfg_waitrequest.value=0
    d.cd_in.value=d.rgb.value=0
    d.bios.value=d.game.value=0
    d.rst.value=d.cfg_reset.value=1
    hz=57272800
    live=False
    writes=0
    expected_cd=0

    async def tick():
        nonlocal writes
        half=round(5e11/hz)
        await Timer(half,unit='ps')
        if d.wr.value==1:
            assert not live and d.selected.value==0
            i=int(d.r.value)*289+int(d.g.value)*17+int(d.b.value)
            assert i==writes and i<4913
            y,pb,pr=map(int,table[i])
            assert int(d.value.value)==y*2**24+pb*4096+pr
            writes+=1
        d.clk.value=1
        await Timer(half,unit='ps')
        d.clk.value=0
        if live:
            assert d.selected.value==1

    async def mode(i):
        nonlocal hz
        d.pal.value=i//2
        d.dotsel.value=i%2
        # Leave clk stopped while the real controller runs on its independent input.
        seen=[]
        for cycle in range(24):
            d.cfg_waitrequest.value=int(cycle in (4,8))
            await Timer(10,unit='ns')
            d.CLK_50M.value=1
            await Timer(10,unit='ns')
            d.CLK_50M.value=0
            if d.cfg_write.value==1:
                seen.append((int(d.cfg_address.value),int(d.cfg_data.value)))
        assert [a for a,w in seen]==[0,4,7,2],seen
        m=seen[1][1]
        assert m==(0x20504 if i%2 else 0x404)
        f=50e6*((m&255)+((m>>8)&255)+seen[2][1]/2**32)/8
        hz=(53748200,57272800,53375000,56875000)[i]
        assert abs(f-hz)<1.1
        d._log.info("PAL=%d DOTSEL=%d PLL=%.6f Hz delay=%.6f ns",i//2,i%2,f,4e9/f)
        d.cfg_reset.value=0

    async def word(w,cd=False):
        d.sel.value=1
        d.strobe.value=1
        d.din.value=w
        await tick()
        assert d.cd_owner.value==int(cd)
        if not cd:
            assert int(d.cd_out.value)==expected_cd
        else:
            assert d.upload.reply.value==0
        return int(d.response.value)

    async def end():
        d.sel.value=d.strobe.value=0
        await tick()
        assert d.cd_owner.value==0 and d.response.value==0

    async def field():
        for _ in range(8):
            await tick()
        d.vs.value=1
        await tick()
        d.vs.value=0
        for _ in range(16):
            await tick()

    req=0
    async def disc():
        nonlocal expected_cd
        before=writes
        assert await word(0x34,True)==req
        for n in range(6):
            assert await word(0,True)==(int(d.cd_in.value)>>(16*n))&65535
        await end()
        payload=[0x70,0x71,0x72,0x6f,0x6d,rnd.randrange(65536)]
        await word(0x35,True)
        for w in payload:
            await word(w,True)
        await end()
        expected_cd=((expected_cd^(1<<96))&(1<<96))|sum(x<<(16*n) for n,x in enumerate(payload))
        assert int(d.cd_out.value)==expected_cd and writes==before

    await mode(0)
    for _ in range(5):
        await tick()
    d.rst.value=0
    await field()
    await disc()
    # Unsolicited DATA, bad framing, a transaction beyond the saturating counter.
    for n in (98,1,3,2077):
        await word(0x70)
        for j in range(n-1):
            assert await word(0x34+j%2)==0
        assert int(d.cd_count.value)==min(1023,n)
        await end()
    assert d.enabled.value==0 and writes==0
    await disc()
    await mode(1)
    chunks=0
    for cmd,size,response,*payload in trace:
        assert len(payload)==size
        if cmd==0x70:
            await disc()
            chunks+=1
        answer=await word(cmd)
        if cmd==0x6d:
            assert answer==0xc301
        if cmd==0x6e:
            assert answer>>8==0xc3 and answer&31==response
        for j,w in enumerate(payload):
            if j==5 and cmd==0x70:
                req+=1
                d.cd_in.value=((req&1)<<96)|rnd.getrandbits(96)
            if j==10 and chunks in (3,52,100,143):
                await mode({3:3,52:2,100:0,143:1}[chunks])
            if rnd.randrange(9)==0:
                d.strobe.value=0
                await tick()
            assert await word(w)==0
        await end()
        if cmd==0x71:
            assert d.enabled.value==0 and writes==4913
            await mode(3)
            await field()
            assert d.enabled.value==1
            live=True
        elif cmd==0x72:
            await field()
    assert chunks==154 and live
    await disc()
    # A console-only reset or BIOS load blanks the producer but must not
    # invalidate the FPGA table. Exercise the stock reset extension too.
    for action in [d.bios,d.game]:
        action.value=1
        for _ in range(18):
            await tick()
        assert d.console_reset.value==1 and int(d.dac.value)==0x800080
        action.value=0
        for _ in range(250):
            await tick()
        assert d.console_reset.value==1
        for _ in range(20):
            await tick()
        assert d.console_reset.value==0
        assert await word(0x6e)==0xc3e9
        await end()
    # Compare consecutive output pixels even when the shared clock pauses.
    pixels=np.random.default_rng(229).integers(0,256,(1030,3))
    codes=Geometry.from_rgb(pixels).interpolate(table)>>4
    for k,(r,g,b) in enumerate(pixels):
        if k in (41,290,511,730):
            await mode({41:2,290:0,511:1,730:3}[k])
        d.rgb.value=int(r*65536+g*256+b)
        await tick()
        if k>=6:
            y,pb,pr=map(int,codes[k-6])
            assert int(d.dac.value)==(pr<<16|y<<8|pb)
    live=False
    d.rst.value=1
    await Timer(80,unit='ns')
    assert d.enabled.value==0 and d.selected.value==0 and int(d.dac.value)==0x800080
    d.rst.value=0
    await field()
    assert (await word(0x6e))&63==2
    await end()
    await disc()
    d._log.info('PASS 154 DATA, 4913 writes, 154 disc requests, stalled PLL, 1024 pixels, BIOS/game and stopped reset')
