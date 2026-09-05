import random
import zlib

import pytest
from amaranth import Elaboratable, Module, ResetSignal, Signal
from amaranth.sim import Simulator
from fpga.accel import Accelerator


class Harness(Elaboratable):
    def __init__(self):
        self.dut = Accelerator()
        self.reset = Signal()

    def elaborate(self, platform):
        m = Module()
        m.submodules.dut = self.dut
        m.d.comb += ResetSignal().eq(self.reset)
        return m


async def transact(ctx, d, addr, data=None, strobe=15, stall=0):
    ctx.set(d.rsp_ready, 0)
    ctx.set(d.req_addr, addr)
    ctx.set(d.req_write, data is not None)
    ctx.set(d.req_wdata, 0 if data is None else data)
    ctx.set(d.req_wstrb, strobe)
    ctx.set(d.req_valid, 1)
    for _ in range(10):
        if ctx.get(d.req_ready):
            break
        await ctx.tick()
    else:
        raise AssertionError('request timed out')
    await ctx.tick()
    ctx.set(d.req_valid, 0)
    assert ctx.get(d.rsp_valid)
    value = ctx.get(d.rsp_rdata)
    for _ in range(stall):
        # A stalled response must survive changing request inputs.
        ctx.set(d.req_addr, 0xffff)
        ctx.set(d.req_wdata, 0xdeadbeef)
        await ctx.tick()
        assert not ctx.get(d.req_ready)
        assert ctx.get(d.rsp_valid)
        assert ctx.get(d.rsp_rdata) == value
    ctx.set(d.rsp_ready, 1)
    await ctx.tick()
    assert not ctx.get(d.rsp_valid)
    ctx.set(d.rsp_ready, 0)
    return value


async def load(ctx, d, data):
    for i in range(0, len(data), 4):
        chunk = data[i:i + 4]
        await transact(ctx, d, 0x1000 + i, int.from_bytes(chunk, 'little'),
                       (1 << len(chunk)) - 1)


async def wait_done(ctx, d):
    for _ in range(5000):
        status = await transact(ctx, d, 0x10)
        if status & 2:
            assert status == 2
            return
        assert status == 1
    raise AssertionError('CRC operation timed out')


def run(body):
    h = Harness()
    sim = Simulator(h)
    sim.add_clock(1e-8)

    async def bench(ctx):
        ctx.set(h.reset, 1)
        await ctx.tick()
        assert not ctx.get(h.dut.req_ready)
        ctx.set(h.reset, 0)
        await ctx.tick()
        await body(ctx, h)

    sim.add_testbench(bench)
    sim.run()


@pytest.mark.parametrize('length', [0, 1, 2, 3, 4, 5, 9, 63, 64, 65, 255, 1023, 1024, 4095, 4096])
def test_crc_against_zlib(length):
    rng = random.Random(6100 + length)
    data = bytes(rng.randrange(256) for _ in range(length))
    if length == 9:
        data = b'123456789'

    async def body(ctx, h):
        d = h.dut
        await load(ctx, d, data)
        await transact(ctx, d, 0x14, length)
        await transact(ctx, d, 0x0c, 1)
        await wait_done(ctx, d)
        assert await transact(ctx, d, 0x18) == zlib.crc32(data)
        assert await transact(ctx, d, 0x1c) == 2 * length
        for _ in range(3):
            await ctx.tick()
        assert await transact(ctx, d, 0x10) == 2
    run(body)


def test_register_masks_ram_boundaries_and_backpressure():
    async def body(ctx, h):
        d = h.dut
        assert await transact(ctx, d, 0) == 0x58363141
        assert await transact(ctx, d, 4) == 1
        await transact(ctx, d, 8, 0x11223344)
        await transact(ctx, d, 8, 0xaabbccdd, 0b0101)
        assert await transact(ctx, d, 8, stall=7) == 0x11bb33dd
        await transact(ctx, d, 8, 0, 0)
        assert await transact(ctx, d, 8) == 0x11bb33dd
        await transact(ctx, d, 0x1000, 0x01234567)
        await transact(ctx, d, 0x1ffc, 0x89abcdef)
        await transact(ctx, d, 0x1ffc, 0x11223344, 0b1010)
        assert await transact(ctx, d, 0x1000, stall=4) == 0x01234567
        assert await transact(ctx, d, 0x1ffc) == 0x11ab33ef
        for addr in (1, 9, 0xffc, 0x1001, 0x1ffd, 0x2000, 0xffff):
            await transact(ctx, d, addr, 0xffffffff)
            assert await transact(ctx, d, addr) == 0
        assert await transact(ctx, d, 8) == 0x11bb33dd
        assert await transact(ctx, d, 0x1000) == 0x01234567
    run(body)


@pytest.mark.parametrize('length', [4097, 65536, 0xffffffff])
def test_invalid_length_and_recovery(length):
    async def body(ctx, h):
        d = h.dut
        await transact(ctx, d, 0x14, length)
        await transact(ctx, d, 0xc, 1)
        assert await transact(ctx, d, 0x10) == 4
        assert await transact(ctx, d, 0x1c) == 0
        await transact(ctx, d, 0x14, 0)
        await transact(ctx, d, 0xc, 1)
        assert await transact(ctx, d, 0x10) == 2
        assert await transact(ctx, d, 0x18) == 0
    run(body)


def test_busy_writes_clear_priority_and_restart():
    data = bytes(range(128))

    async def body(ctx, h):
        d = h.dut
        await load(ctx, d, data)
        await transact(ctx, d, 0x14, len(data))
        await transact(ctx, d, 0xc, 1, 0)  # byte-enable gates commands
        assert await transact(ctx, d, 0x10) == 0
        await transact(ctx, d, 0xc, 1)
        await transact(ctx, d, 0x14, 0)
        await transact(ctx, d, 0x1000, 0xffffffff)
        await transact(ctx, d, 0xc, 1)  # ignored while busy
        assert await transact(ctx, d, 0x14) == len(data)
        assert await transact(ctx, d, 0x1000) == int.from_bytes(data[:4], 'little')
        await wait_done(ctx, d)
        assert await transact(ctx, d, 0x18) == zlib.crc32(data)
        await transact(ctx, d, 0xc, 1)
        await transact(ctx, d, 0xc, 3)  # CLEAR wins over START
        assert await transact(ctx, d, 0x10) == 0
        assert await transact(ctx, d, 0x18) == 0
        assert await transact(ctx, d, 0x1c) == 0
        await transact(ctx, d, 0xc, 1)
        await wait_done(ctx, d)
        assert await transact(ctx, d, 0x18) == zlib.crc32(data)
    run(body)


def test_reset_cancels_operation_and_pending_response_preserves_ram():
    async def body(ctx, h):
        d = h.dut
        await load(ctx, d, b'abcdefghi')
        await transact(ctx, d, 8, 0xffffffff)
        await transact(ctx, d, 0x14, 9)
        await transact(ctx, d, 0xc, 1)
        ctx.set(d.req_valid, 1)
        ctx.set(d.req_write, 0)
        ctx.set(d.req_addr, 8)
        await ctx.tick()
        assert ctx.get(d.rsp_valid)
        ctx.set(h.reset, 1)
        ctx.set(d.req_addr, 0x1000)
        ctx.set(d.req_write, 1)
        ctx.set(d.req_wdata, 0xffffffff)
        await ctx.tick()
        assert not ctx.get(d.rsp_valid)
        ctx.set(d.req_valid, 0)
        ctx.set(h.reset, 0)
        await ctx.tick()
        for addr in (8, 0x10, 0x14, 0x18, 0x1c):
            assert await transact(ctx, d, addr) == 0
        assert await transact(ctx, d, 0x1000) == int.from_bytes(b'abcd', 'little')
        await transact(ctx, d, 0x14, 9)
        await transact(ctx, d, 0xc, 1)
        await wait_done(ctx, d)
        assert await transact(ctx, d, 0x18) == zlib.crc32(b'abcdefghi')
    run(body)
